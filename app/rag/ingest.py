"""
收錄年報：掃描 REPORT_DIR 裡的 PDF。檔名一律「年度在前、代號在後」：
  - MOPS 原始檔名直接用：2024_2330_20250603F04.pdf（只收 F04 中文版股東會年報）
  - 自行命名：2024_2330.pdf，年度也可寫民國（113_2330.pdf 視為 2024 年度）
"""
import hashlib
import re
from pathlib import Path

import numpy as np

from app.config import EMBED_MODEL, REPORT_DIR
from app.db import get_conn
from app.rag.chunker import chunk_pages
from app.rag.companies import ensure_company
from app.rag.ollama_client import embed
from app.rag.pdf_parser import parse_pdf, looks_scanned

# MOPS原始檔名：2024_2330_20250603F04.pdf（會計年度_代號_股東會日期F04），F04 = 中文版股東會年報
# F04後面允許下載時加上的字尾，例如 _20261206_081104 或 (1)
MOPS_RE = re.compile(r'^(\d{4})_(\d{4,6}[A-Z]?)_\d{8}F04(?:[_\s(-].*)?$', re.I)
# 自行命名：跟MOPS同順序，年度在前、代號在後，例如 2024_2330.pdf 或 113_2330.pdf
FILE_RE = re.compile(r'^(\d{3,4})_(\d{4,6}[A-Z]?)$', re.I)


def _parse_name(stem: str) -> tuple[str, int] | None:
    """回傳 (公司代號, 西元會計年度)；無法辨識回傳 None"""
    m = MOPS_RE.match(stem) or FILE_RE.match(stem)
    if not m:
        return None
    year = int(m.group(1))
    year = year + 1911 if year < 1911 else year
    if not 1990 <= year <= 2100: # 擋掉寫反的檔名，例如 2330_2024 會變成「2330 年」
        return None
    return m.group(2).upper(), year
DOC_TYPE = 'annual_report'
EMBED_BATCH = 16


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _embed_all(texts: list[str]) -> list[np.ndarray]:
    vectors = []
    for i in range(0, len(texts), EMBED_BATCH):
        vectors += [np.array(v, dtype=np.float32) for v in embed(texts[i:i + EMBED_BATCH])]
    return vectors


def ingest_file(conn, path: Path) -> str:
    parsed = _parse_name(path.stem)
    if not parsed:
        return ('skipped: 檔名無法辨識，需為 MOPS 中文版股東會年報（如 2024_2330_20250603F04.pdf）'
                '或「年度_代號.pdf」（如 2024_2330.pdf）')
    code, year = parsed

    file_hash = _sha256(path)
    old = conn.execute("""
        SELECT id, file_hash FROM documents
        WHERE company_code = %s AND doc_type = %s AND fiscal_year = %s
    """, (code, DOC_TYPE, year)).fetchone()
    if old and old[1] == file_hash:
        return 'skipped: 已收錄'

    pages, page_count = parse_pdf(str(path))
    if looks_scanned(pages, page_count):
        return 'failed: 多數頁面抽不到文字，可能是掃描檔，需要先 OCR'

    ensure_company(conn, code)
    short_name = conn.execute("SELECT short_name FROM companies WHERE code = %s", (code,)).fetchone()[0]
    chunks = chunk_pages(pages)

    # 每段前面加上公司、年度、章節，單獨被檢索到時也看得出出處
    texts = [f"{short_name}（{code}）{year} 年度年報｜{c['section'] or '其他'}\n{c['content']}"
             for c in chunks]
    vectors = _embed_all(texts)          # 先做完 embedding 再寫入，失敗時不留半份資料

    if old:                              # 換了新版檔案：刪掉舊的（切片會連帶刪除）
        conn.execute("DELETE FROM documents WHERE id = %s", (old[0],))

    doc_id = conn.execute("""
        INSERT INTO documents (company_code, doc_type, fiscal_year, file_name, file_hash, page_count)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """, (code, DOC_TYPE, year, path.name, file_hash, page_count)).fetchone()[0]

    with conn.cursor() as cur:
        cur.executemany("""
            INSERT INTO document_chunks
                (document_id, chunk_index, section, page_start, page_end, content, embedding, embedding_model)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, [(doc_id, i, c['section'], c['page_start'], c['page_end'], t, v, EMBED_MODEL)
              for i, (c, t, v) in enumerate(zip(chunks, texts, vectors))])
    return f'new: {len(chunks)} 段'


def ingest_reports(folder: str = REPORT_DIR) -> dict:
    results = {}
    with get_conn() as conn:
        for path in sorted(Path(folder).glob('*.pdf')):
            try:
                results[path.name] = ingest_file(conn, path)
                conn.commit()
            except Exception as e:
                conn.rollback()
                results[path.name] = f'failed: {e}'
            print(f'[ingest] {path.name} → {results[path.name]}')
    return results


if __name__ == '__main__':
    ingest_reports()

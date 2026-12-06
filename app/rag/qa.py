import re
import time

from app.config import LLM_MODEL
from app.db import get_conn
from app.rag.companies import companies_with_documents
from app.rag.ollama_client import chat
from app.rag.retriever import search

CODE_RE = re.compile(r'(?<![\d.])(\d{4}[A-Z]?)(?![\d.]|\s*年)') # 排除「2025年」這種年份名稱
YEAR_RE = re.compile(r'(?<!\d)(20\d{2}|1[01]\d)\s*年') # 2025年、114年
NOT_FOUND = '目前收錄的年報中找不到相關資訊。'

SYSTEM_PROMPT = """你是「金融秘書」，協助使用者閱讀台灣上市櫃公司的股東會年報。
規則：
1. 只根據「參考資料」回答，不要用自己的知識補充數字或事件。
2. 每個重點後面用 [編號] 標出處，例如：先進製程營收占比提高 [2]。
3. 明確寫出資料屬於哪家公司、哪個年度；比較多家公司時，分公司整理。
4. 參考資料不足以回答時，直接說「目前收錄的年報中找不到相關資訊。」，或說明缺少哪部分。
5. 不提供買賣建議或目標價，只整理年報內容。
6. 使用繁體中文，精簡、條列為主。"""


def _parse_question(conn, question: str) -> tuple[list[str] | None, list[int] | None]:
    known = companies_with_documents(conn)
    known_codes = {c for c, _ in known}

    codes = [c for c in CODE_RE.findall(question) if c in known_codes]
    # 名稱長的先比對，避免「XXXX」被較短的名稱搶先命中
    for code, name in sorted(known, key=lambda x: -len(x[1])):
        if name and name != code and name in question and code not in codes:
            codes.append(code)

    years = sorted({int(y) + 1911 if int(y) < 1911 else int(y) for y in YEAR_RE.findall(question)})
    return codes or None, years or None


def ask(question: str) -> dict:
    t0 = time.perf_counter()
    with get_conn() as conn:
        codes, years = _parse_question(conn, question)

    hits = search(question, codes=codes, years=years)

    if hits:
        context = '\n\n'.join(
            f"[{i}] {h['short_name']}（{h['code']}）{h['fiscal_year']} 年度年報｜"
            f"{h['section'] or '其他'}｜第 {h['page_start']}"
            + (f"-{h['page_end']}" if h['page_end'] != h['page_start'] else '') + " 頁\n"
            + h['content'].split('\n', 1)[-1] # 去掉embedding用的標頭
            for i, h in enumerate(hits, 1))
        answer = chat([
            {'role': 'system', 'content': SYSTEM_PROMPT},
            {'role': 'user', 'content': f"參考資料：\n{context}\n\n問題：{question}"},
        ])
    else:
        answer = NOT_FOUND

    latency_ms = int((time.perf_counter() - t0) * 1000)
    with get_conn() as conn:
        log_id = conn.execute("""
            INSERT INTO qa_logs (question, answer, chunk_ids, llm_model, latency_ms)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
        """, (question, answer, [h['chunk_id'] for h in hits], LLM_MODEL, latency_ms)).fetchone()[0]

    return {
        'id': log_id,
        'answer': answer,
        'filters': {'codes': codes, 'years': years},
        'sources': [{'no': i, 'company': f"{h['short_name']}（{h['code']}）", 'fiscal_year': h['fiscal_year'],
                     'section': h['section'], 'pages': [h['page_start'], h['page_end']],
                     'file_name': h['file_name'], 'distance': h['distance']}
                    for i, h in enumerate(hits, 1)],
        'latency_ms': latency_ms,
    }

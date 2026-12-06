import numpy as np

from app.db import get_conn
from app.rag.ollama_client import embed

# 沒指定年度時，每家公司只搜「最新一份」年報
SEARCH_SQL = """
    SELECT c.id, c.content, c.section, c.page_start, c.page_end,
           d.company_code, co.short_name, d.fiscal_year, d.file_name,
           c.embedding <=> %(q)s AS distance
    FROM document_chunks c
    JOIN documents d  ON d.id = c.document_id
    JOIN companies co ON co.code = d.company_code
    WHERE (%(code)s::text IS NULL OR d.company_code = %(code)s::text)
      AND CASE WHEN %(years)s::int[] IS NULL
               THEN d.fiscal_year = (SELECT max(d2.fiscal_year) FROM documents d2
                                     WHERE d2.company_code = d.company_code AND d2.doc_type = d.doc_type)
               ELSE d.fiscal_year = ANY(%(years)s::int[])
          END
    ORDER BY c.embedding <=> %(q)s
    LIMIT %(fetch)s
"""

COLUMNS = ('chunk_id', 'content', 'section', 'page_start', 'page_end',
           'code', 'short_name', 'fiscal_year', 'file_name', 'distance')


def search(question: str, codes: list[str] | None = None, years: list[int] | None = None,
           k: int = 8, max_distance: float = 0.6) -> list[dict]:
    qvec = np.array(embed([question])[0], dtype=np.float32)

    # 比較多家公司時，每家各搜一次，避免結果全被同一家佔走
    targets = codes or [None]
    per_target = max(3, k // len(targets))

    hits = []
    with get_conn() as conn:
        conn.execute("SET hnsw.iterative_scan = relaxed_order")  # 有過濾條件時繼續往下找(pgvector 0.8+）
        for code in targets:
            rows = conn.execute(SEARCH_SQL, {'q': qvec, 'code': code, 'years': years,
                                             'fetch': per_target * 3}).fetchall()
            rows = [dict(zip(COLUMNS, r)) for r in sorted(rows, key=lambda r: r[-1])]
            hits += [r for r in rows if r['distance'] <= max_distance][:per_target]

    for h in hits:
        h['distance'] = round(float(h['distance']), 4)
    return hits

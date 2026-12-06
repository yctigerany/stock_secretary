import requests

from app.db import get_conn

TWSE_COMPANIES_URL = 'https://openapi.twse.com.tw/v1/opendata/t187ap03_L' # 上市公司基本資料（政府開放資料）


def sync_companies() -> dict:
    r = requests.get(TWSE_COMPANIES_URL, timeout=30)
    r.raise_for_status()
    rows = [(c['公司代號'].strip(), c['公司名稱'].strip(), c['公司簡稱'].strip(),
             '上市', c.get('產業別'), c.get('網址'))
            for c in r.json() if c.get('公司代號')]

    with get_conn() as conn, conn.cursor() as cur:
        cur.executemany("""
            INSERT INTO companies (code, name, short_name, market, industry, website)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name, short_name = EXCLUDED.short_name, market = EXCLUDED.market,
                industry = EXCLUDED.industry, website = EXCLUDED.website, updated_at = now()
        """, rows)
    return {'synced': len(rows)}


def ensure_company(conn, code: str):
    """上櫃或尚未同步的公司先放一筆佔位資料，名稱之後可以手動補"""
    conn.execute("""
        INSERT INTO companies (code, name, short_name) VALUES (%s, %s, %s)
        ON CONFLICT (code) DO NOTHING
    """, (code, code, code))


def companies_with_documents(conn) -> list[tuple[str, str]]:
    """只比對已有年報的公司，減少把問題裡的普通詞誤認成公司名稱"""
    return conn.execute("""
        SELECT DISTINCT c.code, c.short_name
        FROM companies c JOIN documents d ON d.company_code = c.code
    """).fetchall()

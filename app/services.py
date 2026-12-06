import datetime
import json

from app.scrapers import dividend_policy, recent_performance, institutional_trading, broker8buy, broker8sell  
from app.utils.helpers import roc_to_ce
from app.rag.companies import sync_companies
from app.rag.ingest import ingest_reports
from app.rag.qa import ask

### 物件有encode()就轉成dict，其他(例如datetime)轉成字串
def _dumps(data) -> str:
    return json.dumps(data, default=lambda o: o.encode() if hasattr(o, 'encode') else str(o),
                      indent=4, ensure_ascii=False)

### 股利政策
def get_formatted_dividend_policy():
    dplist = dividend_policy()
    arr = []
    for dp in dplist:
        date = roc_to_ce(dp['Date'])
        arr.append({
            'Date': datetime.datetime(int(date[0:4]), int(date[4:6]), int(date[6:8])),
            'Code': dp['Code'],
            "Name": dp['Name'],
            "Exdividend": dp['Exdividend'], 
            "StockDividendRatio": dp['StockDividendRatio'],
            "CashDividend": dp['CashDividend']
        })

    arr.sort(key=lambda k: k.get('Date'), reverse=False)
    for i in arr:
        i['Date'] = i['Date'].strftime('%Y-%m-%d')
    return json.dumps(arr, default=lambda o: o.encode(), indent=4, ensure_ascii=False)

### 個股近期表現
def get_recent_performance(code: str):
    return json.dumps(recent_performance(code), indent=4, ensure_ascii=False)

### 三大法人買賣超
def get_institutional_trading():
    return json.dumps(institutional_trading(), indent=4, ensure_ascii=False)

### 八大官股銀行合計買超排名
def get_broker8buy():
    return json.dumps(broker8buy(), default=lambda o: o.encode(), indent=4, ensure_ascii=False)

### 八大官股銀行合計賣超排名
def get_broker8sell():
    return json.dumps(broker8sell(), default=lambda o: o.encode(), indent=4, ensure_ascii=False)

### RAG：同步上市公司名單
def rag_sync_companies():
    return _dumps(sync_companies())

### RAG：收錄data/annual_reports裡的年報
def rag_ingest():
    return _dumps(ingest_reports())

### RAG：年報問答
def rag_ask(question: str):
    return _dumps(ask(question))
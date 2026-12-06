from flask import Blueprint, json, request

from app import services
import requests
import psycopg

main_bp = Blueprint('main', __name__)

JSON_HEADERS = {'Content-Type': 'application/json; charset=utf-8'}

def _ok(body: str):
    return body, 200, JSON_HEADERS


def _error(message: str, status: int):
    return json.dumps({'error': message}, ensure_ascii=False), status, JSON_HEADERS

# 外部網站或Ollama連不上 → 502； 資料庫連不上 → 503。 避免整個服務500
@main_bp.errorhandler(requests.RequestException)
def handle_upstream_error(e):
    return _error(f'外部服務連線失敗(網站或Ollama): {e}', 502)


@main_bp.errorhandler(psycopg.OperationalError)
def handle_db_error(e):
    return _error(f'資料庫連線失敗：{e}', 503)

### 同時支援JSON body和表單/網址參數
def _param(name: str) -> str:
    data = request.get_json(silent=True) or {}
    return str(data.get(name) or request.values.get(name) or '').strip()

### 股利政策
@main_bp.route('/dividend_policy', methods=['GET'])
def dividend_policy():
    return services.get_formatted_dividend_policy()

### 個股近期表現
@main_bp.route('/recent_performance', methods=['POST'])
def recent_performance():
    code = json.loads(request.data)['code'] if request.is_json else request.values.get('code')
    if not code:
        return json.dumps({"error": "Missing 'code' parameter"}), 400
    result = services.get_recent_performance(code)
    return result

### 三大法人買賣超
@main_bp.route('/institutional_trading', methods=['GET'])
def institutional_trading():
    return services.get_institutional_trading()


### 八大官股銀行合計買超排名
@main_bp.route('/broker8buy', methods=['GET'])
def broker8buy():
    return services.get_broker8buy()

### 八大官股銀行合計賣超排名
@main_bp.route('/broker8sell', methods=['GET'])
def broker8sell():
    return services.get_broker8sell()

### RAG: 同步上市公司名單
@main_bp.route('/rag/companies/sync', methods=['POST'])
def rag_sync_companies():
    return _ok(services.rag_sync_companies())

### RAG: 收錄年報(一份要跑幾分鐘，平常用python -m app.rag.ingest)執行
@main_bp.route('/rag/ingest', methods=['POST'])
def rag_ingest():
    return _ok(services.rag_ingest())

### RAG: 年報問答
@main_bp.route('/rag/ask', methods=['POST'])
def rag_ask():
    question = _param('question')
    if not question:
        return _error("Missing 'question' parameter", 400)
    return _ok(services.rag_ask(question))
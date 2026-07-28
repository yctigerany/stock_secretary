from flask import Blueprint, json, request

from app import services

main_bp = Blueprint('main', __name__)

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
    return services.institutional_trading()


### 八大官股銀行合計買超排名
@main_bp.route('/broker8buy', methods=['GET'])
def broker8buy():
    return services.get_broker8buy()

### 八大官股銀行合計賣超排名
@main_bp.route('/broker8sell', methods=['GET'])
def broker8sell():
    return services.get_broker8sell()
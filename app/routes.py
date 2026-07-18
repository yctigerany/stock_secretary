from flask import Blueprint

from app import services

main_bp = Blueprint('main', __name__)

@main_bp.route('/dividend_policy', methods=['GET'])
def dividend_policy():
    return services.get_formatted_dividend_policy()
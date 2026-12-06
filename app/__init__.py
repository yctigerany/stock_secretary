from flask import Flask

def create_app():
    app = Flask(__name__)

    from app.routes import main_bp
    app.json.ensure_ascii = False # 中文直接顯示
    app.json.sort_keys = False    # 所有非英文字元轉成\uXXXX跳脫碼

    app.register_blueprint(main_bp)

    return app
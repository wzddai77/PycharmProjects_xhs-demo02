import os
from flask import Flask
from .db import init_db

def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET", "change-this-to-a-random-secret")

    # 注册蓝图
    from .auth import bp as auth_bp
    from .main import bp as main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    # 启动时确保建表
    with app.app_context():
        init_db()

    return app

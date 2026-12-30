"""开发启动入口：python run.py（生产环境请使用 waitress / gunicorn 等 WSGI 服务器）。"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.getenv("APP_HOST", "127.0.0.1"),
        port=int(os.getenv("APP_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG") == "1",
    )

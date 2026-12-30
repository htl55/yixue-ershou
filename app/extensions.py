from flask import jsonify, request
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()


def wants_json() -> bool:
    """接口路径或显式 Accept: application/json 时返回 JSON 错误。"""
    if request.path.startswith("/api/"):
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "application/json" and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]


def json_error(status: int, code: str, message: str):
    return jsonify({"code": status, "error": code, "message": message}), status

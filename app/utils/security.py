"""CSRF 令牌与多角色权限校验（买家 / 卖家 / 管理员）。"""
import secrets
from functools import wraps

from flask import flash, redirect, request, session, url_for
from flask_login import current_user

from .errors import AppError

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}


def get_csrf_token() -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """所有写请求必须携带与会话一致的 csrf_token（表单字段或 X-CSRFToken 头）。"""
    if request.method in _SAFE_METHODS:
        return
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
    real = session.get("_csrf_token", "")
    if not real or not sent or not secrets.compare_digest(str(real), str(sent)):
        raise AppError("表单校验失败，请刷新页面后重试", 400, "CSRF_FAILED")


def safe_next_url(target) -> bool:
    """仅允许站内相对路径，防止登录后被重定向到外部站点。"""
    if not target:
        return False
    return target.startswith("/") and not target.startswith("//") and "\\" not in target


def roles_required(*roles):
    """多角色权限装饰器：未登录跳登录页；角色不符抛 403。"""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                flash("请先登录后再继续操作", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if current_user.role not in roles:
                names = " / ".join({"buyer": "买家", "seller": "卖家", "admin": "管理员"}.get(r, r) for r in roles)
                raise AppError(f"权限不足：该功能仅限 {names} 使用，当前账号是{current_user.role_name}", 403, "FORBIDDEN")
            return view(*args, **kwargs)

        return wrapper

    return decorator


def admin_required(view):
    return roles_required("admin")(view)

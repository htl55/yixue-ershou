"""应用工厂：装配配置、扩展、蓝图、CSRF、统一异常与模板工具。"""
import secrets

from flask import Flask, render_template, request
from flask_login import current_user
from sqlalchemy import select
from werkzeug.exceptions import HTTPException

from .config import Config
from .extensions import db, json_error, login_manager, wants_json
from .utils.credit import level_of
from .utils.errors import AppError
from .utils.pricing import to_money
from .utils.security import get_csrf_token, validate_csrf

HTTP_MESSAGES = {
    400: "请求参数有误，请返回重试",
    403: "你没有权限访问该页面或资源",
    404: "你访问的页面不存在或已被移除",
    405: "该地址不支持当前的请求方式",
    409: "操作发生冲突，请刷新后重试",
    500: "服务器开小差了，请稍后重试",
}

ORDER_CLASS = {"待发货": "pending", "已交付": "delivering", "已完成": "done", "已取消": "cancelled"}
PRODUCT_CLASS = {"待审核": "auditing", "在售": "onsale", "已下架": "offline", "已售出": "sold", "已驳回": "rejected"}
WANT_CLASS = {"征集中": "pending", "已成交": "done", "已关闭": "cancelled"}


def create_app(config_object=Config, overrides: dict | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object)
    if overrides:
        app.config.update(overrides)

    # 覆盖 MYSQL_DB 等配置后重新拼装连接串（测试库依赖此行为）
    if not app.config.get("DATABASE_URL"):
        from urllib.parse import quote_plus
        app.config["SQLALCHEMY_DATABASE_URI"] = (
            f"mysql+pymysql://{quote_plus(app.config['MYSQL_USER'])}:"
            f"{quote_plus(app.config['MYSQL_PASSWORD'])}"
            f"@{app.config['MYSQL_HOST']}:{app.config['MYSQL_PORT']}/{app.config['MYSQL_DB']}?charset=utf8mb4"
        )

    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = secrets.token_hex(32)
        app.logger.warning("未设置环境变量 SECRET_KEY，已为本次进程生成临时随机密钥；部署前请显式配置。")

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再继续操作"
    login_manager.login_message_category = "warning"

    from .blueprints.admin import bp as admin_bp
    from .blueprints.auth import bp as auth_bp
    from .blueprints.sell import bp as sell_bp
    from .blueprints.shop import bp as shop_bp
    from .blueprints.trade import bp as trade_bp
    from .blueprints.wants import bp as wants_bp
    from .blueprints.me import bp as me_bp

    for bp in (auth_bp, shop_bp, wants_bp, trade_bp, sell_bp, admin_bp, me_bp):
        app.register_blueprint(bp)

    @app.before_request
    def _csrf_guard():
        validate_csrf()

    @app.context_processor
    def _inject_globals():
        credit_name = credit_cls = ""
        if current_user.is_authenticated:
            credit_name, credit_cls = level_of(current_user.credit_score)
        return {
            "csrf_token": get_csrf_token,
            "order_class": ORDER_CLASS,
            "product_class": PRODUCT_CLASS,
            "want_class": WANT_CLASS,
            "credit_name": credit_name,
            "credit_cls": credit_cls,
        }

    @app.template_filter("money")
    def money_filter(value):
        return f"{to_money(value):,.2f}"

    # 模板全局：信用等级（admin/users.html、profile.html 等使用）
    app.jinja_env.globals["level_of"] = level_of

    @app.template_filter("dt")
    def dt_filter(value, fmt="%Y-%m-%d %H:%M"):
        return value.strftime(fmt) if value else "—"

    @app.route("/healthz")
    def healthz():
        db.session.execute(select(1))
        return {"status": "ok"}

    def _render_error(status: int, message: str, code: str = ""):
        if wants_json():
            return json_error(status, code or f"HTTP_{status}", message)
        title = {
            400: "请求有误",
            403: "无权访问",
            404: "页面不存在",
            405: "请求方式不支持",
            409: "操作冲突",
            500: "服务器内部错误",
        }.get(status, "操作未能完成")
        return render_template("error.html", status=status, title=title, message=message, code=code), status

    def _handle_http(error: HTTPException):
        status = error.code or 500
        if status == 500:
            app.logger.exception("HTTP 500: %s", error)
            db.session.rollback()
        return _render_error(status, HTTP_MESSAGES.get(status, "请求未能完成"))

    @app.errorhandler(AppError)
    def _on_app_error(error: AppError):
        return _render_error(error.status, error.message, error.code)

    @app.errorhandler(HTTPException)
    def _on_http_error(error: HTTPException):
        return _handle_http(error)

    @app.errorhandler(Exception)
    def _on_unhandled(error: Exception):
        if isinstance(error, HTTPException):
            return _handle_http(error)
        app.logger.exception("未捕获异常: %s", error)
        db.session.rollback()
        return _render_error(500, HTTP_MESSAGES[500], "INTERNAL_ERROR")

    return app

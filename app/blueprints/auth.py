"""认证模块：注册（选择买家/卖家身份）、登录、退出（密码 PBKDF2 哈希存储）。"""
import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import select

from ..extensions import db
from ..models import User
from ..utils.security import safe_next_url

bp = Blueprint("auth", __name__, url_prefix="/auth")

USERNAME_RE = re.compile(r"^[A-Za-z0-9_\u4e00-\u9fa5]{3,20}$")
ROLES = ("buyer", "seller")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("shop.index"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        nickname = (request.form.get("nickname") or "").strip()
        role = request.form.get("role") or "buyer"
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm") or ""

        if not USERNAME_RE.match(username):
            flash("用户名需为 3~20 位中文、字母、数字或下划线", "error")
        elif role not in ROLES:
            flash("请选择买家或卖家身份", "error")
        elif len(password) < 6 or len(password) > 32 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            flash("密码需为 6~32 位，且同时包含字母和数字", "error")
        elif password != confirm:
            flash("两次输入的密码不一致", "error")
        elif nickname and len(nickname) > 20:
            flash("昵称不能超过 20 个字符", "error")
        elif db.session.scalar(select(User).where(User.username == username)) is not None:
            flash("该用户名已被注册，请换一个试试", "error")
        else:
            user = User(username=username, nickname=nickname or username, role=role, credit_score=100)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash("注册成功，请使用新账号登录", "success")
            return redirect(url_for("auth.login"))

    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("shop.index"))

    next_url = request.values.get("next", "")
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = db.session.scalar(select(User).where(User.username == username))
        if user is None or not user.check_password(password):
            # 统一提示，不区分“用户不存在/密码错误”，避免账号枚举
            flash("用户名或密码错误，请重新输入", "error")
        else:
            login_user(user, remember=bool(request.form.get("remember")))
            flash(f"欢迎回来，{user.nickname}（{user.role_name}）", "success")
            if safe_next_url(next_url):
                return redirect(next_url)
            return redirect(url_for("shop.index"))

    return render_template("login.html", next_url=next_url if safe_next_url(next_url) else "")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("已安全退出登录", "success")
    return redirect(url_for("shop.index"))

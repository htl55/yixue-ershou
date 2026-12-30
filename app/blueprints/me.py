"""个人中心：信用分与等级、信用变更记录、我的商品 / 订单 / 求购统计。"""
from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func, select

from ..extensions import db
from ..models import CreditLog, Order, Product, WantPost
from ..utils.credit import level_of

bp = Blueprint("me", __name__, url_prefix="/me")


@bp.route("/")
@login_required
def profile():
    logs = list(
        db.session.scalars(
            select(CreditLog)
            .where(CreditLog.user_id == current_user.id)
            .order_by(CreditLog.created_at.desc(), CreditLog.id.desc())
            .limit(10)
        ).all()
    )
    bought = db.session.scalar(select(func.count(Order.id)).where(Order.buyer_id == current_user.id)) or 0
    sold = db.session.scalar(select(func.count(Order.id)).where(Order.seller_id == current_user.id)) or 0
    my_products = db.session.scalar(select(func.count(Product.id)).where(Product.seller_id == current_user.id)) or 0
    my_wants = db.session.scalar(select(func.count(WantPost.id)).where(WantPost.user_id == current_user.id)) or 0
    level_name, level_cls = level_of(current_user.credit_score)
    return render_template(
        "profile.html",
        logs=logs,
        bought=bought,
        sold=sold,
        my_products=my_products,
        my_wants=my_wants,
        level_name=level_name,
        level_cls=level_cls,
    )

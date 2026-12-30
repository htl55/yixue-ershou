"""交易：买家下单（单件商品直购）、订单列表/详情、取消、确认完成（信用 +2）。"""
import re
import secrets
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import select

from ..extensions import db
from ..models import Order, Product
from ..utils.credit import TRADE_BONUS, award
from ..utils.errors import AppError
from ..utils.security import roles_required

bp = Blueprint("trade", __name__, url_prefix="/orders")

CONTACT_RE = re.compile(r"^[\w\-＋+]{5,50}$")  # 手机号 / 微信号 / QQ 号（含字母数字下划线短横线）


def _get_order(order_id: int) -> Order:
    order = db.session.scalar(select(Order).where(Order.id == order_id))
    if order is None:
        raise AppError("订单不存在", 404, "ORDER_NOT_FOUND")
    if current_user.id not in (order.buyer_id, order.seller_id) and not current_user.is_admin:
        raise AppError("无权访问他人的订单", 403, "ORDER_FORBIDDEN")
    return order


@bp.route("/place/<int:pid>", methods=["POST"])
@roles_required("buyer")
def place(pid: int):
    product = db.session.get(Product, pid)
    if product is None or product.status != "在售":
        raise AppError("商品不存在或已下架", 404, "PRODUCT_NOT_AVAILABLE")
    if product.seller_id == current_user.id:
        raise AppError("不能购买自己发布的商品", 400, "SELF_PURCHASE")

    # 二手单件商品：存在进行中的交易时禁止重复下单
    active = db.session.scalar(
        select(Order).where(
            Order.product_id == pid,
            Order.status.in_(("待发货", "已交付")),
        )
    )
    if active is not None:
        raise AppError("该商品已有待完成的交易，请稍后再试或看看其他好物", 409, "ORDER_CONFLICT")

    contact = (request.form.get("contact") or "").strip()
    remark = (request.form.get("remark") or "").strip()
    if not CONTACT_RE.match(contact):
        flash("请填写正确的联系方式（手机号 / 微信号 / QQ 号，5~50 位）", "error")
        return redirect(url_for("shop.product_detail", pid=pid))
    if len(remark) > 120:
        flash("订单备注不能超过 120 个字", "error")
        return redirect(url_for("shop.product_detail", pid=pid))

    now = datetime.now()
    order_no = "YX" + now.strftime("%Y%m%d%H%M%S") + f"{secrets.randbelow(1000):03d}"
    order = Order(
        order_no=order_no,
        product_id=product.id,
        buyer_id=current_user.id,
        seller_id=product.seller_id,
        price=product.price,
        status="待发货",
        contact=contact,
        remark=remark,
        created_at=now,
    )
    db.session.add(order)
    db.session.commit()
    flash("下单成功，请等待卖家确认并约定面交时间", "success")
    return redirect(url_for("trade.detail", oid=order.id))


@bp.route("/")
@login_required
def list_orders():
    status = request.args.get("status", "")
    if status not in ("待发货", "已交付", "已完成", "已取消"):
        status = ""
    page = max(request.args.get("page", 1, type=int) or 1, 1)

    role = "seller" if current_user.is_seller else ("admin" if current_user.is_admin else "buyer")
    stmt = select(Order)
    if role == "buyer":
        stmt = stmt.where(Order.buyer_id == current_user.id)
    elif role == "seller":
        stmt = stmt.where(Order.seller_id == current_user.id)
    counts_all = stmt
    if status:
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=6, error_out=False)

    from sqlalchemy import func

    base = select(Order.status, func.count(Order.id))
    if role == "buyer":
        base = base.where(Order.buyer_id == current_user.id)
    elif role == "seller":
        base = base.where(Order.seller_id == current_user.id)
    counts = dict(db.session.execute(base.group_by(Order.status)).all())

    return render_template(
        "orders.html",
        pagination=pagination,
        orders=pagination.items,
        status=status,
        statuses=("待发货", "已交付", "已完成", "已取消"),
        counts=counts,
        role=role,
    )


@bp.route("/<int:oid>")
@login_required
def detail(oid: int):
    order = _get_order(oid)
    return render_template("order_detail.html", order=order)


@bp.route("/<int:oid>/cancel", methods=["POST"])
@login_required
def cancel(oid: int):
    order = _get_order(oid)
    if order.buyer_id != current_user.id:
        raise AppError("只有买家可以取消自己的订单", 403, "ORDER_FORBIDDEN")
    if order.status != "待发货":
        raise AppError(f"当前订单状态为「{order.status}」，无法取消", 409, "ORDER_STATUS_INVALID")
    order.status = "已取消"
    order.cancelled_at = datetime.now()
    order.cancel_reason = "买家主动取消"
    db.session.commit()
    flash("订单已取消，商品重新回到在售状态", "success")
    return redirect(url_for("trade.detail", oid=order.id))


@bp.route("/<int:oid>/confirm", methods=["POST"])
@login_required
def confirm(oid: int):
    order = _get_order(oid)
    if order.buyer_id != current_user.id:
        raise AppError("只有买家可以确认完成交易", 403, "ORDER_FORBIDDEN")
    if order.status != "已交付":
        raise AppError(f"当前订单状态为「{order.status}」，暂不能确认完成", 409, "ORDER_STATUS_INVALID")

    from decimal import Decimal

    order.status = "已完成"
    order.completed_at = datetime.now()
    product = db.session.get(Product, order.product_id)
    product.status = "已售出"
    order.buyer.deals += 1
    order.seller.deals += 1
    award(order.buyer_id, TRADE_BONUS, "完成二手交易 +2", order.id)
    award(order.seller_id, TRADE_BONUS, "完成二手交易 +2", order.id)
    db.session.commit()
    flash(f"交易完成！双方信用分各 +{TRADE_BONUS}，商品已标记为已售出", "success")
    return redirect(url_for("trade.detail", oid=order.id))

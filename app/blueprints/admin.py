"""管理后台：数据看板、商品审核（通过/驳回）、订单监管（强制取消）、用户与信用管理。"""
from datetime import datetime

from flask_login import current_user
from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, CreditLog, Message, Order, Product, User, WantPost
from ..utils.errors import AppError
from ..utils.security import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")

ORDER_STATUSES = ("待发货", "已交付", "已完成", "已取消")


@bp.route("/")
@admin_required
def dashboard():
    done_filter = Order.status == "已完成"
    revenue = db.session.scalar(select(func.coalesce(func.sum(Order.price), 0)).where(done_filter)) or 0
    order_count = db.session.scalar(select(func.count(Order.id))) or 0
    user_rows = db.session.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
    user_counts = {role: 0 for role in ("buyer", "seller", "admin")}
    user_counts.update({role: count for role, count in user_rows})
    product_counts = {s: 0 for s in ("待审核", "在售", "已下架", "已售出", "已驳回")}
    product_counts.update(
        {s: c for s, c in db.session.execute(select(Product.status, func.count(Product.id)).group_by(Product.status)).all()}
    )
    order_counts = {s: 0 for s in ORDER_STATUSES}
    order_counts.update(
        {s: c for s, c in db.session.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all()}
    )
    pending = list(
        db.session.scalars(
            select(Product).options(joinedload(Product.seller), joinedload(Product.category))
            .where(Product.status == "待审核")
            .order_by(Product.created_at, Product.id)
        ).unique().all()
    )
    cat_sales = db.session.execute(
        select(Category.name, func.coalesce(func.sum(Order.price), 0))
        .select_from(Category)
        .join(Product, Product.category_id == Category.id)
        .join(Order, Order.product_id == Product.id)
        .where(done_filter)
        .group_by(Category.id)
        .order_by(func.sum(Order.price).desc())
    ).all()
    max_cat = max((amount for _n, amount in cat_sales), default=0) or 1
    recent_orders = list(
        db.session.scalars(
            select(Order).order_by(Order.created_at.desc(), Order.id.desc()).limit(6)
        ).unique().all()
    )
    return render_template(
        "admin/dashboard.html",
        revenue=revenue,
        order_count=order_count,
        user_counts=user_counts,
        product_counts=product_counts,
        order_counts=order_counts,
        pending=pending,
        cat_sales=cat_sales,
        max_cat=max_cat,
        recent_orders=recent_orders,
    )


@bp.route("/audit")
@admin_required
def audit():
    state = request.args.get("state", "pending")
    if state not in ("pending", "rejected", "all"):
        state = "pending"
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    stmt = select(Product).options(joinedload(Product.seller), joinedload(Product.category))
    if state == "pending":
        stmt = stmt.where(Product.status == "待审核")
    elif state == "rejected":
        stmt = stmt.where(Product.status == "已驳回")
    stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=8, error_out=False)
    pending_count = db.session.scalar(select(func.count(Product.id)).where(Product.status == "待审核")) or 0
    return render_template(
        "admin/audit.html",
        pagination=pagination,
        products=pagination.items,
        state=state,
        pending_count=pending_count,
    )


@bp.route("/products/<int:pid>/approve", methods=["POST"])
@admin_required
def approve(pid: int):
    product = db.session.get(Product, pid)
    if product is None:
        raise AppError("商品不存在", 404, "PRODUCT_NOT_FOUND")
    if product.status != "待审核":
        raise AppError(f"商品当前状态为「{product.status}」，无需审核", 409, "PRODUCT_STATUS_INVALID")
    product.status = "在售"
    product.reject_reason = ""
    db.session.commit()
    flash(f"商品「{product.title}」已审核通过并上架", "success")
    return redirect(request.form.get("next") or url_for("admin.audit"))


@bp.route("/products/<int:pid>/reject", methods=["POST"])
@admin_required
def reject(pid: int):
    product = db.session.get(Product, pid)
    if product is None:
        raise AppError("商品不存在", 404, "PRODUCT_NOT_FOUND")
    if product.status != "待审核":
        raise AppError(f"商品当前状态为「{product.status}」，无需审核", 409, "PRODUCT_STATUS_INVALID")
    reason = (request.form.get("reason") or "").strip()
    if not 2 <= len(reason) <= 120:
        flash("请填写 2~120 个字的驳回原因，便于卖家修改后重新提交", "error")
        return redirect(url_for("admin.audit"))
    product.status = "已驳回"
    product.reject_reason = reason
    db.session.commit()
    flash(f"商品「{product.title}」已驳回", "warning")
    return redirect(url_for("admin.audit"))


@bp.route("/orders")
@admin_required
def orders():
    status = request.args.get("status", "")
    if status not in ORDER_STATUSES:
        status = ""
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    stmt = select(Order)
    if status:
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=8, error_out=False)
    counts = dict(db.session.execute(select(Order.status, func.count(Order.id)).group_by(Order.status)).all())
    return render_template(
        "admin/orders.html",
        pagination=pagination,
        orders=pagination.items,
        status=status,
        counts=counts,
        statuses=ORDER_STATUSES,
    )


@bp.route("/orders/<int:oid>/force-cancel", methods=["POST"])
@admin_required
def force_cancel(oid: int):
    order = db.session.get(Order, oid)
    if order is None:
        raise AppError("订单不存在", 404, "ORDER_NOT_FOUND")
    if order.status not in ("待发货", "已交付"):
        raise AppError(f"订单当前状态为「{order.status}」，无需处理", 409, "ORDER_STATUS_INVALID")
    order.status = "已取消"
    order.cancelled_at = datetime.now()
    order.cancel_reason = "管理员处理交易纠纷，强制取消"
    db.session.commit()
    flash(f"订单 {order.order_no} 已强制取消", "warning")
    return redirect(request.form.get("next") or url_for("admin.orders"))


@bp.route("/users")
@admin_required
def users():
    rows = list(
        db.session.scalars(
            select(User).order_by(User.id)
        ).unique().all()
    )
    order_counts = dict(
        db.session.execute(
            select(Order.buyer_id, func.count(Order.id)).group_by(Order.buyer_id)
        ).all()
    )
    return render_template("admin/users.html", rows=rows, order_counts=order_counts)

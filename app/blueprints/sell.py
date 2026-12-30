"""卖家工作台：商品发布（提交审核）、编辑、上下架、订单确认发货 / 拒绝。"""
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, Order, Product
from ..utils.errors import AppError
from ..utils.security import roles_required

bp = Blueprint("sell", __name__, url_prefix="/sell")

QUALITIES = ("十成新", "九五成新", "九成新", "八成新", "七成新及以下")
IMAGE_RE = re.compile(r"^[A-Za-z0-9_\-]{1,60}\.svg$")


@bp.route("/")
@roles_required("seller")
def dashboard():
    products = list(
        db.session.scalars(
            select(Product)
            .where(Product.seller_id == current_user.id)
            .order_by(Product.created_at.desc(), Product.id.desc())
        ).unique().all()
    )
    orders = list(
        db.session.scalars(
            select(Order)
            .where(Order.seller_id == current_user.id)
            .order_by(Order.created_at.desc(), Order.id.desc())
            .limit(10)
        ).unique().all()
    )
    counts = dict(
        db.session.execute(
            select(Product.status, func.count(Product.id))
            .where(Product.seller_id == current_user.id)
            .group_by(Product.status)
        ).all()
    )
    return render_template(
        "sell/dashboard.html",
        products=products,
        orders=orders,
        counts=counts,
        qualities=QUALITIES,
    )


def _read_product_form(product: Product, creating: bool) -> list[str]:
    errors: list[str] = []
    title = (request.form.get("title") or "").strip()
    subtitle = (request.form.get("subtitle") or "").strip()
    description = (request.form.get("description") or "").strip()
    category_id = request.form.get("category_id", type=int)
    quality = (request.form.get("quality") or "九成新").strip()
    image = (request.form.get("image") or "default.svg").strip()

    if not 2 <= len(title) <= 80:
        errors.append("商品标题需为 2~80 个字符")
    if len(subtitle) > 120:
        errors.append("副标题不能超过 120 个字符")
    if len(description) > 2000:
        errors.append("商品描述不能超过 2000 个字符")
    if category_id is None or db.session.get(Category, category_id) is None:
        errors.append("请选择有效的商品分类")
    if quality not in QUALITIES:
        errors.append("请选择有效的成色")
    if not IMAGE_RE.match(image):
        errors.append("商品图片名需为字母、数字、下划线或短横线组成的 .svg 文件名")

    try:
        price = Decimal((request.form.get("price") or "").strip())
        original_price = Decimal((request.form.get("original_price") or "").strip())
        if price <= 0 or original_price <= 0 or price > Decimal("9999") or original_price > Decimal("9999"):
            errors.append("价格需大于 0 且不超过 9999")
        elif original_price < price:
            errors.append("原价不能低于二手售价")
    except (InvalidOperation, ValueError):
        errors.append("价格格式不正确，请输入最多两位小数的金额")
        price = original_price = Decimal("0.00")

    if errors:
        return errors

    product.title = title
    product.subtitle = subtitle
    product.description = description
    product.category_id = category_id
    product.quality = quality
    product.image = image
    product.price = price.quantize(Decimal("0.01"))
    product.original_price = original_price.quantize(Decimal("0.01"))
    return []


@bp.route("/products/new", methods=["GET", "POST"])
@roles_required("seller")
def product_new():
    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    values = {
        "title": "", "subtitle": "", "description": "", "category_id": None,
        "price": "", "original_price": "", "quality": "九成新", "image": "default.svg",
    }
    if request.method == "POST":
        product = Product(seller_id=current_user.id, status="待审核")
        errors = _read_product_form(product, creating=True)
        if errors:
            db.session.rollback()
            for msg in errors:
                flash(msg, "error")
            values.update({k: request.form.get(k, values.get(k, "")) for k in values})
            values["category_id"] = request.form.get("category_id", type=int)
            return render_template("sell/product_form.html", categories=categories, values=values, product=None, qualities=QUALITIES)
        db.session.add(product)
        db.session.commit()
        flash("商品已提交审核，管理员通过后将自动上架", "success")
        return redirect(url_for("sell.dashboard"))
    return render_template("sell/product_form.html", categories=categories, values=values, product=None, qualities=QUALITIES)


@bp.route("/products/<int:pid>/edit", methods=["GET", "POST"])
@roles_required("seller")
def product_edit(pid: int):
    product = db.session.get(Product, pid)
    if product is None:
        raise AppError("商品不存在", 404, "PRODUCT_NOT_FOUND")
    if product.seller_id != current_user.id:
        raise AppError("只能编辑自己发布的商品", 403, "PRODUCT_FORBIDDEN")
    if product.status not in ("待审核", "在售", "已下架"):
        raise AppError(f"商品当前状态为「{product.status}」，不能编辑", 409, "PRODUCT_STATUS_INVALID")

    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    if request.method == "POST":
        old_status = product.status
        errors = _read_product_form(product, creating=False)
        if errors:
            db.session.rollback()
            for msg in errors:
                flash(msg, "error")
        else:
            if old_status == "已驳回":
                product.status = "待审核"
                product.reject_reason = ""
                flash("商品已修改并重新提交审核", "success")
            else:
                flash(f"商品「{product.title}」已更新", "success")
            db.session.commit()
            return redirect(url_for("sell.dashboard"))

    values = {
        "title": product.title,
        "subtitle": product.subtitle,
        "description": product.description,
        "category_id": product.category_id,
        "price": f"{product.price:.2f}",
        "original_price": f"{product.original_price:.2f}",
        "quality": product.quality,
        "image": product.image,
    }
    return render_template("sell/product_form.html", categories=categories, values=values, product=product, qualities=QUALITIES)


@bp.route("/products/<int:pid>/toggle", methods=["POST"])
@roles_required("seller")
def product_toggle(pid: int):
    product = db.session.get(Product, pid)
    if product is None:
        raise AppError("商品不存在", 404, "PRODUCT_NOT_FOUND")
    if product.seller_id != current_user.id:
        raise AppError("只能操作自己发布的商品", 403, "PRODUCT_FORBIDDEN")
    if product.status == "在售":
        product.status = "已下架"
        flash(f"商品「{product.title}」已下架", "success")
    elif product.status == "已下架":
        product.status = "在售"
        flash(f"商品「{product.title}」已重新上架", "success")
    else:
        raise AppError(f"商品当前状态为「{product.status}」，不能上下架", 409, "PRODUCT_STATUS_INVALID")
    db.session.commit()
    return redirect(url_for("sell.dashboard"))


@bp.route("/orders")
@roles_required("seller")
def orders():
    status = request.args.get("status", "")
    if status not in ("待发货", "已交付", "已完成", "已取消"):
        status = ""
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    stmt = select(Order).where(Order.seller_id == current_user.id)
    if status:
        stmt = stmt.where(Order.status == status)
    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=8, error_out=False)
    counts = dict(
        db.session.execute(
            select(Order.status, func.count(Order.id))
            .where(Order.seller_id == current_user.id)
            .group_by(Order.status)
        ).all()
    )
    return render_template(
        "sell/orders.html",
        pagination=pagination,
        orders=pagination.items,
        status=status,
        counts=counts,
        statuses=("待发货", "已交付", "已完成", "已取消"),
    )


@bp.route("/orders/<int:oid>/ship", methods=["POST"])
@roles_required("seller")
def ship(oid: int):
    order = db.session.get(Order, oid)
    if order is None:
        raise AppError("订单不存在", 404, "ORDER_NOT_FOUND")
    if order.seller_id != current_user.id:
        raise AppError("只能处理自己店铺的订单", 403, "ORDER_FORBIDDEN")
    if order.status != "待发货":
        raise AppError(f"订单当前状态为「{order.status}」，不能确认发货", 409, "ORDER_STATUS_INVALID")
    order.status = "已交付"
    order.shipped_at = datetime.now()
    db.session.commit()
    flash(f"订单 {order.order_no} 已确认面交交付，等待买家确认完成", "success")
    return redirect(request.form.get("next") or url_for("sell.orders"))


@bp.route("/orders/<int:oid>/reject", methods=["POST"])
@roles_required("seller")
def reject(oid: int):
    order = db.session.get(Order, oid)
    if order is None:
        raise AppError("订单不存在", 404, "ORDER_NOT_FOUND")
    if order.seller_id != current_user.id:
        raise AppError("只能处理自己店铺的订单", 403, "ORDER_FORBIDDEN")
    if order.status != "待发货":
        raise AppError(f"订单当前状态为「{order.status}」，无法拒绝", 409, "ORDER_STATUS_INVALID")
    order.status = "已取消"
    order.cancelled_at = datetime.now()
    order.cancel_reason = "卖家无法交易，已取消订单"
    db.session.commit()
    flash("订单已取消，商品保持在线可继续出售", "warning")
    return redirect(url_for("sell.orders"))

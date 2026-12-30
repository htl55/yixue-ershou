"""商城首页、商品列表/检索、商品详情与商品留言（站内留言）。"""
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, Message, Product, User, WantPost
from ..utils.credit import level_of
from ..utils.errors import AppError

bp = Blueprint("shop", __name__)

SORT_OPTIONS = {
    "new": ("最新发布", (Product.created_at.desc(), Product.id.desc())),
    "price_asc": ("价格从低到高", (Product.price.asc(), Product.id.asc())),
    "price_desc": ("价格从高到低", (Product.price.desc(), Product.id.desc())),
    "hot": ("人气优先", (Product.views.desc(), Product.id.desc())),
}


def _escape_like(keyword: str) -> str:
    """转义 LIKE 通配符，避免用户输入 % 或 _ 改变查询语义。"""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@bp.route("/")
def index():
    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    wants = list(
        db.session.scalars(
            select(WantPost)
            .options(joinedload(WantPost.user), joinedload(WantPost.category))
            .where(WantPost.status == "征集中")
            .order_by(WantPost.created_at.desc(), WantPost.id.desc())
            .limit(3)
        ).unique().all()
    )
    goods = list(
        db.session.scalars(
            select(Product)
            .where(Product.status == "在售")
            .order_by(Product.created_at.desc(), Product.id.desc())
            .limit(8)
        ).unique().all()
    )
    stats = {
        "onsale": db.session.scalar(select(func.count(Product.id)).where(Product.status == "在售")) or 0,
        "wants": db.session.scalar(select(func.count(WantPost.id)).where(WantPost.status == "征集中")) or 0,
        "deals": db.session.scalar(select(func.count(Product.id)).where(Product.status == "已售出")) or 0,
        "users": db.session.scalar(select(func.count(User.id))) or 0,
    }
    return render_template("index.html", categories=categories, wants=wants, goods=goods, stats=stats)


@bp.route("/products")
def product_list():
    keyword = (request.args.get("q") or "").strip()[:40]
    category_id = request.args.get("category", type=int)
    sort = request.args.get("sort", "new")
    if sort not in SORT_OPTIONS:
        sort = "new"
    page = max(request.args.get("page", 1, type=int) or 1, 1)

    stmt = select(Product).where(Product.status == "在售")
    if keyword:
        like = f"%{_escape_like(keyword)}%"
        stmt = stmt.where(
            or_(
                Product.title.like(like, escape="\\"),
                Product.subtitle.like(like, escape="\\"),
                Product.description.like(like, escape="\\"),
            )
        )
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    stmt = stmt.order_by(*SORT_OPTIONS[sort][1])

    pagination = db.paginate(stmt, page=page, per_page=8, error_out=False)
    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    counts = dict(
        db.session.execute(
            select(Product.category_id, func.count(Product.id))
            .where(Product.status == "在售")
            .group_by(Product.category_id)
        ).all()
    )
    return render_template(
        "products.html",
        pagination=pagination,
        products=pagination.items,
        categories=categories,
        counts=counts,
        keyword=keyword,
        category_id=category_id,
        sort=sort,
        sort_options=SORT_OPTIONS,
    )


@bp.route("/products/<int:pid>")
def product_detail(pid: int):
    product = db.session.scalar(
        select(Product).options(joinedload(Product.seller), joinedload(Product.category)).where(Product.id == pid)
    )
    if product is None:
        raise AppError("商品不存在", 404, "PRODUCT_NOT_FOUND")
    is_owner = current_user.is_authenticated and current_user.id == product.seller_id
    if product.status != "在售" and not (current_user.is_authenticated and (is_owner or current_user.is_admin)):
        raise AppError("商品已下架或正在审核中", 404, "PRODUCT_NOT_AVAILABLE")

    if product.status == "在售":
        product.views += 1
        db.session.commit()

    level_name, level_cls = level_of(product.seller.credit_score)
    messages = list(
        db.session.scalars(
            select(Message)
            .options(joinedload(Message.sender))
            .where(Message.target_type == "product", Message.target_id == product.id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(20)
        ).unique().all()
    )
    can_message = current_user.is_authenticated and not is_owner
    return render_template(
        "product_detail.html",
        product=product,
        seller_level=(level_name, level_cls),
        messages=messages,
        can_message=can_message,
        is_owner=is_owner,
    )


@bp.route("/products/<int:pid>/messages", methods=["POST"])
@login_required
def add_message(pid: int):
    product = db.session.get(Product, pid)
    if product is None or product.status != "在售":
        raise AppError("商品不存在或已下架", 404, "PRODUCT_NOT_AVAILABLE")
    if current_user.id == product.seller_id:
        flash("不能在自己发布的商品下留言，买家留言后可在此回复", "warning")
        return redirect(url_for("shop.product_detail", pid=pid) + "#messages")

    content = (request.form.get("content") or "").strip()
    if not 2 <= len(content) <= 200:
        flash("留言内容需在 2~200 字之间", "error")
        return redirect(url_for("shop.product_detail", pid=pid) + "#messages")

    db.session.add(Message(target_type="product", target_id=pid, sender_id=current_user.id, content=content))
    db.session.commit()
    flash("留言已发布，卖家会尽快回复", "success")
    return redirect(url_for("shop.product_detail", pid=pid) + "#messages")

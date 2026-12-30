"""求购墙：买家发布求购、关闭求购，所有人浏览，登录用户可留言应求。"""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models import Category, Message, WantPost
from ..utils.errors import AppError
from ..utils.security import roles_required

bp = Blueprint("wants", __name__, url_prefix="/wants")


@bp.route("/")
def wall():
    status = request.args.get("status", "")
    if status not in ("征集中", "已成交", "已关闭"):
        status = ""
    page = max(request.args.get("page", 1, type=int) or 1, 1)

    category_id = request.args.get("category", type=int)
    stmt = select(WantPost).options(joinedload(WantPost.user), joinedload(WantPost.category))
    if status:
        stmt = stmt.where(WantPost.status == status)
    if category_id:
        stmt = stmt.where(WantPost.category_id == category_id)
    stmt = stmt.order_by(WantPost.created_at.desc(), WantPost.id.desc())
    pagination = db.paginate(stmt, page=page, per_page=8, error_out=False)

    reply_counts = dict(
        db.session.execute(
            select(Message.target_id, func.count(Message.id))
            .where(Message.target_type == "want")
            .group_by(Message.target_id)
        ).all()
    )
    counts = dict(
        db.session.execute(select(WantPost.status, func.count(WantPost.id)).group_by(WantPost.status)).all()
    )
    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    want_ids = [w.id for w in pagination.items]
    replies_map = {}
    if want_ids:
        rows = db.session.scalars(
            select(Message)
            .options(joinedload(Message.sender))
            .where(Message.target_type == "want", Message.target_id.in_(want_ids))
            .order_by(Message.created_at.desc(), Message.id.desc())
        ).unique().all()
        for m in rows:
            replies_map.setdefault(m.target_id, []).append(m)
    return render_template(
        "wants.html",
        pagination=pagination,
        wants=pagination.items,
        reply_counts=reply_counts,
        replies_map=replies_map,
        counts=counts,
        status=status,
        category_id=category_id,
        categories=categories,
    )


@bp.route("/new", methods=["GET", "POST"])
@roles_required("buyer")
def new():
    categories = db.session.scalars(select(Category).order_by(Category.sort, Category.id)).all()
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        budget_raw = (request.form.get("budget") or "").strip()
        description = (request.form.get("description") or "").strip()
        category_id = request.form.get("category_id", type=int)

        from decimal import Decimal, InvalidOperation

        if not 2 <= len(title) <= 60:
            flash("求购标题需为 2~60 个字", "error")
        elif category_id is None or db.session.get(Category, category_id) is None:
            flash("请选择有效的求购分类", "error")
        else:
            try:
                budget = Decimal(budget_raw)
                if budget <= 0 or budget > 9999:
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                flash("心理预算需为 0~9999 之间的金额", "error")
            else:
                if len(description) > 300:
                    flash("求购描述不能超过 300 个字", "error")
                else:
                    db.session.add(
                        WantPost(
                            user_id=current_user.id,
                            category_id=category_id,
                            title=title,
                            budget=budget.quantize(Decimal("0.01")),
                            description=description,
                        )
                    )
                    db.session.commit()
                    flash("求购已发布到求购墙，卖家看到后会与你联系", "success")
                    return redirect(url_for("wants.wall"))

    return render_template("want_new.html", categories=categories, values={
        "title": request.form.get("title", ""),
        "budget": request.form.get("budget", ""),
        "description": request.form.get("description", ""),
        "category_id": request.form.get("category_id", type=int),
    })


@bp.route("/<int:wid>/close", methods=["POST"])
@login_required
def close(wid: int):
    want = db.session.get(WantPost, wid)
    if want is None:
        raise AppError("求购不存在", 404, "WANT_NOT_FOUND")
    if want.user_id != current_user.id:
        raise AppError("只能关闭自己发布的求购", 403, "WANT_FORBIDDEN")
    if want.status != "征集中":
        raise AppError(f"当前求购状态为「{want.status}」，无需关闭", 409, "WANT_STATUS_INVALID")
    want.status = "已关闭"
    db.session.commit()
    flash("求购已关闭", "success")
    return redirect(url_for("wants.wall"))


@bp.route("/<int:wid>/messages", methods=["POST"])
@login_required
def add_message(wid: int):
    want = db.session.get(WantPost, wid)
    if want is None:
        raise AppError("求购不存在", 404, "WANT_NOT_FOUND")
    if want.status == "已关闭":
        raise AppError("该求购已关闭，无法再留言应求", 409, "WANT_STATUS_INVALID")
    if current_user.id == want.user_id:
        flash("不能在自己的求购下留言", "warning")
        return redirect(url_for("wants.wall") + f"#want-{wid}")

    content = (request.form.get("content") or "").strip()
    if not 2 <= len(content) <= 200:
        flash("留言内容需在 2~200 字之间", "error")
        return redirect(url_for("wants.wall") + f"#want-{wid}")

    db.session.add(Message(target_type="want", target_id=wid, sender_id=current_user.id, content=content))
    db.session.commit()
    flash("应求留言已发布", "success")
    return redirect(url_for("wants.wall") + f"#want-{wid}")

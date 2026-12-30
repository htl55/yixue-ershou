"""交易：下单校验、重复下单、订单权限与状态流转、信用加分。"""
from app.extensions import db
from app.models import CreditLog, Order, Product

from tests.conftest import (
    O_DELIVERED, O_DONE1, O_PENDING1, O_PENDING2, P_IPAD, P_LAMP, P_PYBOOK, P_RACKET,
    get_csrf, login, post,
)


def test_place_requires_login(client):
    r = post(client, f"/orders/place/{P_IPAD}", {"contact": "xiaoman123"})
    assert r.status_code == 302 and "/auth/login" in (r.headers.get("Location") or "")


def test_place_blocked_for_seller_role(client):
    login(client, "xiaobei", "demo1234")  # seller 不能下单
    r = post(client, f"/orders/place/{P_IPAD}", {"contact": "xiaobei123"})
    assert r.status_code == 403


def test_place_own_product_rejected(client):
    login(client, "xiaoman", "demo1234")  # 收纳箱是 xiaoman 发布的（买家角色）
    r = post(client, "/orders/place/8", {"contact": "man123456"})
    assert r.status_code == 400 and "自己" in r.get_data(as_text=True)


def test_place_non_onsale_rejected(client):
    login(client, "xiaoman", "demo1234")
    for pid in (6, 10):  # 待审核 / 已下架
        r = post(client, f"/orders/place/{pid}", {"contact": "man123456"})
        assert r.status_code == 404, pid


def test_place_contact_invalid(client):
    login(client, "xiaoman", "demo1234")
    for bad in ("12", "hello world!", "联系我", "a" * 51):
        r = post(client, f"/orders/place/{P_RACKET}", {"contact": bad}, follow_redirects=True)
        assert "联系方式" in r.get_data(as_text=True), bad


def test_place_remark_too_long(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_RACKET}", {"contact": "man123456", "remark": "备注" * 61},
             follow_redirects=True)
    assert "备注" in r.get_data(as_text=True)


def test_place_success_and_detail(app, client):
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_RACKET}", {"contact": "man123456", "remark": "周六下午面交"})
    assert r.status_code == 302 and "/orders/" in (r.headers.get("Location") or "")
    oid = int(r.headers["Location"].rstrip("/").split("/")[-1])
    r = client.get(f"/orders/{oid}")
    text = r.get_data(as_text=True)
    assert "待发货" in text and "120.00" in text and "周六下午面交" in text
    with app.app_context():
        order = db.session.get(Order, oid)
        assert order.status == "待发货" and order.product_id == P_RACKET
        assert order.order_no.startswith("YX2026")


def test_place_duplicate_active_conflict(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_LAMP}", {"contact": "man123456"})  # 7 号已有 xiaolan 的待发货单
    assert r.status_code == 409 and "待完成" in r.get_data(as_text=True)


def test_order_detail_forbidden_to_stranger(client):
    login(client, "xiaoman", "demo1234")  # 订单1 买家是 xiaolan
    r = client.get("/orders/1")
    assert r.status_code == 403 and "无权" in r.get_data(as_text=True)


def test_order_detail_visible_to_seller_and_admin(client):
    login(client, "xiaochen", "demo1234")  # 订单1 卖家
    assert client.get("/orders/1").status_code == 200
    login(client, "admin", "admin1234")
    assert client.get("/orders/1").status_code == 200


def test_order_list_role_scope_and_tabs(client):
    login(client, "xiaolan", "demo1234")
    text = client.get("/orders/").get_data(as_text=True)
    assert "YX20261228153003303" in text and "YX20261227110502302" not in text  # 只看自己的
    text = client.get("/orders/?status=待发货").get_data(as_text=True)
    assert "YX20261228153003303" in text
    r = client.get("/orders/?page=2")
    assert r.status_code == 200


def test_cancel_only_buyer_and_pending(client):
    login(client, "xiaochen", "demo1234")  # 卖家不能取消
    r = post(client, f"/orders/{O_PENDING1}/cancel")
    assert r.status_code == 403
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/{O_DELIVERED}/cancel")  # 已交付不能取消
    assert r.status_code == 409


def test_cancel_pending_success(app, client):
    login(client, "xiaolan", "demo1234")
    r = post(client, f"/orders/{O_PENDING1}/cancel", {"reason": "临时有事"}, follow_redirects=True)
    assert "已取消" in r.get_data(as_text=True)
    with app.app_context():
        order = db.session.get(Order, O_PENDING1)
        assert order.status == "已取消" and order.cancel_reason == "买家主动取消"
    # 取消后商品可再次下单
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_LAMP}", {"contact": "man123456"})
    assert r.status_code == 302


def test_confirm_only_buyer_and_delivered(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, f"/orders/{O_DELIVERED}/confirm")
    assert r.status_code == 403
    login(client, "xiaoman", "demo1234")  # 卖家不能替买家确认
    r = post(client, f"/orders/{O_PENDING2}/confirm")
    assert r.status_code == 403
    login(client, "xiaolan", "demo1234")
    r = post(client, f"/orders/{O_PENDING2}/confirm")  # 待发货还不能确认完成
    assert r.status_code == 409


def test_confirm_marks_sold_and_awards_credit(app, client):
    login(client, "xiaoman", "demo1234")
    from sqlalchemy import select
    from app.models import User
    from tests.conftest import U_BEI, U_MAN
    with app.app_context():
        buyer_before = db.session.scalar(select(User.credit_score).where(User.id == U_MAN))
        seller_before = db.session.scalar(select(User.credit_score).where(User.id == U_BEI))
        deals_before = db.session.scalar(select(User.deals).where(User.id == U_MAN))
    r = post(client, f"/orders/{O_DELIVERED}/confirm", follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "交易完成" in text and "+2" in text
    with app.app_context():
        order = db.session.get(Order, O_DELIVERED)
        assert order.status == "已完成" and order.completed_at is not None
        assert db.session.get(Product, O_DELIVERED and order.product_id).status == "已售出"
        buyer = db.session.get(User, U_MAN)
        seller = db.session.get(User, U_BEI)
        assert buyer.credit_score == buyer_before + 2 and seller.credit_score == seller_before + 2
        assert buyer.deals == deals_before + 1 and seller.deals == 10
        logs = db.session.scalars(select(CreditLog).where(CreditLog.order_id == O_DELIVERED)).all()
        assert len(logs) == 2


def test_completed_product_not_purchasable(app, client):
    with app.app_context():
        db.session.get(Product, P_PYBOOK).status = "已售出"
        db.session.commit()
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_PYBOOK}", {"contact": "man123456"})
    assert r.status_code == 404


def test_order_no_format(app, client):
    import re
    login(client, "xiaoman", "demo1234")
    r = post(client, f"/orders/place/{P_IPAD}", {"contact": "man123456"})
    oid = int(r.headers["Location"].rstrip("/").split("/")[-1])
    with app.app_context():
        no = db.session.get(Order, oid).order_no
    assert re.fullmatch(r"YX\d{14}\d{3}", no), no

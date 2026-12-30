"""卖家工作台：发布审核、编辑、上下架、发货与拒绝。"""
from app.extensions import db
from app.models import Product

from tests.conftest import O_PENDING1, P_BOOK1, P_IPAD, get_csrf, login, post

NEW_PRODUCT = {
    "title": "考研政治复习全书", "subtitle": "肖秀荣 2026 版",
    "description": "刷过一遍，重点页有便签。",
    "category_id": "1", "price": "15", "original_price": "58",
    "quality": "九成新", "image": "python_book.svg",
}


def test_dashboard_requires_seller(client):
    login(client, "xiaolan", "demo1234")
    assert client.get("/sell/").status_code == 403


def test_dashboard_counts(client):
    login(client, "xiaochen", "demo1234")
    r = client.get("/sell/")
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    for kw in ("在售", "待审核", "高等数学教材", "iPad"):
        assert kw in text, kw


def test_publish_validates_price(client):
    login(client, "xiaochen", "demo1234")
    bad_cases = [
        {"price": "0", "original_price": "58"},
        {"price": "-10", "original_price": "58"},
        {"price": "abc", "original_price": "58"},
        {"price": "50", "original_price": "0"},
        {"price": "50", "original_price": "30"},  # 原价低于售价
    ]
    for i, extra in enumerate(bad_cases):
        data = dict(NEW_PRODUCT)
        data.update(extra)
        data["title"] = f"价格测试{i}"
        r = post(client, "/sell/products/new", data, follow_redirects=True)
        assert "价格" in r.get_data(as_text=True), extra


def test_publish_validates_image_name(client):
    login(client, "xiaochen", "demo1234")
    data = dict(NEW_PRODUCT)
    data["image"] = "../evil.svg"
    r = post(client, "/sell/products/new", data, follow_redirects=True)
    assert "图片" in r.get_data(as_text=True)


def test_publish_validates_title_length(client):
    login(client, "xiaochen", "demo1234")
    data = dict(NEW_PRODUCT)
    data["title"] = "标" * 81
    r = post(client, "/sell/products/new", data, follow_redirects=True)
    assert "标题" in r.get_data(as_text=True)


def test_publish_goes_to_audit(app, client):
    login(client, "xiaochen", "demo1234")
    r = post(client, "/sell/products/new", NEW_PRODUCT, follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "待审核" in text and "考研政治复习全书" in text
    with app.app_context():
        p = db.session.scalar(
            __import__("sqlalchemy").select(Product).where(Product.title == "考研政治复习全书")
        )
        assert p.status == "待审核" and p.seller_id == 2 and float(p.price) == 15.0


def test_edit_own_product(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, "/sell/products/1/edit", {
        "title": "高等数学教材（第七版）上册", "subtitle": "笔记齐全可小刀",
        "description": "重点章节有铅笔笔记，附赠期末复习提纲。",
        "category_id": "1", "price": "10", "original_price": "45",
        "quality": "八成新", "image": "math_book.svg",
    }, follow_redirects=True)
    assert "已更新" in r.get_data(as_text=True)


def test_edit_others_product_403(client):
    login(client, "xiaobei", "demo1234")
    r = post(client, "/sell/products/1/edit", dict(NEW_PRODUCT))
    assert r.status_code == 403


def test_toggle_offline_and_online(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, "/sell/products/1/toggle", follow_redirects=True)
    assert "已下架" in r.get_data(as_text=True)
    r = post(client, "/sell/products/1/toggle", follow_redirects=True)
    assert "重新上架" in r.get_data(as_text=True)


def test_toggle_others_403_and_audit_state(client):
    login(client, "xiaobei", "demo1234")
    assert post(client, "/sell/products/1/toggle").status_code == 403
    login(client, "xiaoman", "demo1234")  # 待审核商品不能上下架
    assert post(client, "/sell/products/6/toggle").status_code == 403


def test_ship_own_pending_order(app, client):
    login(client, "xiaobei", "demo1234")
    r = post(client, f"/sell/orders/{O_PENDING1}/ship", follow_redirects=True)
    assert "已确认面交交付" in r.get_data(as_text=True)
    with app.app_context():
        from app.models import Order
        order = db.session.get(Order, O_PENDING1)
        assert order.status == "已交付" and order.shipped_at is not None


def test_ship_others_or_wrong_status(client):
    login(client, "xiaochen", "demo1234")
    assert post(client, f"/sell/orders/{O_PENDING1}/ship").status_code == 403  # 别人的订单
    login(client, "xiaochen", "demo1234")
    assert post(client, "/sell/orders/1/ship").status_code == 409  # 已完成不能再发


def test_reject_pending_order(app, client):
    login(client, "xiaobei", "demo1234")
    r = post(client, "/sell/orders/3/reject", follow_redirects=True)
    assert "已取消" in r.get_data(as_text=True) or "无法交易" in r.get_data(as_text=True)
    with app.app_context():
        from app.models import Order
        order = db.session.get(Order, 3)
        assert order.status == "已取消" and order.cancel_reason


def test_seller_orders_page(client):
    login(client, "xiaobei", "demo1234")
    text = client.get("/sell/orders").get_data(as_text=True)
    assert "YX20261228153003303" in text  # 自己店铺的订单号


def test_audit_state_not_purchasable_and_hidden(app, client):
    with app.app_context():
        db.session.get(Product, P_IPAD).status = "待审核"
        db.session.commit()
    assert client.get("/products/4").status_code == 404
    text = client.get("/products").get_data(as_text=True)
    assert "iPad" not in text

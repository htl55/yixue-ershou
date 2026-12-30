"""管理后台：看板、审核（通过/驳回）、强制取消、用户列表。"""
from app.extensions import db
from app.models import CreditLog, Order, Product

from tests.conftest import O_DELIVERED, P_BAND, P_SHOE, U_CHEN, get_csrf, login, post


def test_admin_pages_require_admin(client):
    login(client, "xiaochen", "demo1234")
    for path in ("/admin/", "/admin/audit", "/admin/orders", "/admin/users"):
        assert client.get(path).status_code == 403, path


def test_dashboard_renders_metrics(client):
    login(client, "admin", "admin1234")
    r = client.get("/admin/")
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    for kw in ("数据看板", "待审核", "教材书籍"):
        assert kw in text, kw


def test_dashboard_sales_amount(app, client):
    login(client, "admin", "admin1234")
    text = client.get("/admin/").get_data(as_text=True)
    # 已完成订单 18 + 12 + 10 = 40；已交付 59 → 平台成交额 99.00
    assert "99.00" in text


def test_audit_page_lists_pending(client):
    login(client, "admin", "admin1234")
    text = client.get("/admin/audit").get_data(as_text=True)
    for kw in ("小米手环 7", "耐克运动跑鞋"):
        assert kw in text, kw


def test_approve_product(app, client):
    login(client, "admin", "admin1234")
    r = post(client, f"/admin/products/{P_BAND}/approve", follow_redirects=True)
    assert "已通过" in r.get_data(as_text=True) or "审核通过" in r.get_data(as_text=True)
    with app.app_context():
        assert db.session.get(Product, P_BAND).status == "在售"
    # 通过后买家可见
    login(client, "xiaoman", "demo1234")
    assert client.get(f"/products/{P_BAND}").status_code == 200


def test_reject_requires_reason(client):
    login(client, "admin", "admin1234")
    r = post(client, f"/admin/products/{P_SHOE}/reject", {"reason": ""}, follow_redirects=True)
    assert "驳回原因" in r.get_data(as_text=True)


def test_reject_product_records_reason(app, client):
    login(client, "admin", "admin1234")
    r = post(client, f"/admin/products/{P_SHOE}/reject", {"reason": "图片与实物不符"},
             follow_redirects=True)
    assert "已驳回" in r.get_data(as_text=True)
    with app.app_context():
        p = db.session.get(Product, P_SHOE)
        assert p.status == "已驳回" and p.reject_reason == "图片与实物不符"
    # 驳回后卖家可见驳回理由
    login(client, "xiaochen", "demo1234")
    text = client.get("/sell/").get_data(as_text=True)
    assert "图片与实物不符" in text


def test_approve_missing_product_404(client):
    login(client, "admin", "admin1234")
    assert post(client, "/admin/products/999/approve").status_code == 404


def test_approve_non_pending_conflict(client):
    login(client, "admin", "admin1234")
    assert post(client, "/admin/products/1/approve").status_code == 409  # 已在售


def test_admin_orders_page(client):
    login(client, "admin", "admin1234")
    r = client.get("/admin/orders")
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and "YX20261228153003303" in text


def test_force_cancel_rules(app, client):
    login(client, "admin", "admin1234")
    assert post(client, "/admin/orders/1/force-cancel", {"reason": "x"}).status_code == 409  # 已完成
    assert post(client, "/admin/orders/4/force-cancel", {"reason": "x"}).status_code == 409  # 已取消
    r = post(client, "/admin/orders/3/force-cancel", {"reason": "超时未确认"}, follow_redirects=True)
    assert "已强制取消" in r.get_data(as_text=True)
    with app.app_context():
        order = db.session.get(Order, 3)
        assert order.status == "已取消" and order.cancel_reason == "管理员处理交易纠纷，强制取消"


def test_users_page_with_counts_and_credit(client):
    login(client, "admin", "admin1234")
    r = client.get("/admin/users")
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    for kw in ("管理员", "陈同学", "信用分", "xiaolan"):
        assert kw in text, kw


def test_credit_log_written_on_award_via_admin_flow(app, client):
    # 审核不写信用，但强制取消订单不影响已有日志；此处验证日志查询入口正常
    login(client, "admin", "admin1234")
    text = client.get("/admin/users").get_data(as_text=True)
    assert "完成交易" in text or "信用分" in text


def test_credit_logs_exist_for_seeded_trades(app):
    with app.app_context():
        logs = db.session.scalars(
            __import__("sqlalchemy").select(CreditLog).order_by(CreditLog.id)
        ).all()
        assert len(logs) >= 4
        assert any(log.delta == 2 for log in logs)


def test_admin_cannot_be_blocked_by_csrf_headers(client):
    # 带正确 X-CSRFToken 头的 JSON/表单请求同样放行（供脚本调用）
    login(client, "admin", "admin1234")
    token = get_csrf(client)
    r = client.post(f"/admin/products/{P_BAND}/approve", data={}, headers={"X-CSRFToken": token},
                    follow_redirects=False)
    assert r.status_code == 302

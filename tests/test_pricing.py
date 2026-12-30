"""计价 / 信用 / 展示工具的单元测试。"""
from decimal import Decimal

from sqlalchemy import select

from app.models import CreditLog, Order, User
from tests.conftest import U_LAN, U_MAN
from app.utils.credit import TRADE_BONUS, award, level_of
from app.utils.pricing import to_money


def test_to_money_normal():
    assert to_money(Decimal("12.5")) == Decimal("12.50")
    assert to_money("1650") == Decimal("1650.00")
    assert to_money(99) == Decimal("99.00")


def test_to_money_invalid_fallback():
    assert to_money(None) == Decimal("0.00")
    assert to_money("abc") == Decimal("0.00")
    assert to_money(Decimal("-3")) == Decimal("-3.00")  # 负数是合法金额
    assert to_money("") == Decimal("0.00")


def test_money_filter_format(client):
    r = client.get("/")
    assert "1,650.00" in r.get_data(as_text=True)


def test_level_boundaries():
    assert level_of(120) == ("信誉极佳", "excellent")
    assert level_of(110) == ("信誉极佳", "excellent")
    assert level_of(109) == ("信用良好", "good")
    assert level_of(100) == ("信用良好", "good")
    assert level_of(99) == ("信用一般", "normal")
    assert level_of(80) == ("信用一般", "normal")
    assert level_of(79) == ("需改进", "low")
    assert level_of(0) == ("需改进", "low")


def test_award_adds_score_and_log(app):
    from app.extensions import db
    with app.app_context():
        user = db.session.get(User, U_LAN)
        before = user.credit_score
        award(U_LAN, TRADE_BONUS, "测试加分", order_id=1)
        db.session.commit()
        user = db.session.get(User, U_LAN)
        assert user.credit_score == before + TRADE_BONUS
        log = db.session.scalars(select(CreditLog).order_by(CreditLog.id.desc())).first()
        assert log is not None and log.delta == TRADE_BONUS and log.reason == "测试加分"


def test_award_floor_at_zero(app):
    from app.extensions import db
    from sqlalchemy import select
    with app.app_context():
        award(U_MAN, -500, "扣到下限")
        db.session.commit()
        user = db.session.get(User, U_MAN)
        assert user.credit_score == 0


def test_award_missing_user_noop(app):
    from app.extensions import db
    with app.app_context():
        award(9999, 2, "不存在")
        db.session.commit()


def test_order_status_step_and_active():
    o = Order(status="待发货")
    assert o.status_step == 1 and o.active
    o = Order(status="已交付")
    assert o.status_step == 2 and o.active
    o = Order(status="已完成")
    assert o.status_step == 3 and not o.active
    o = Order(status="已取消")
    assert o.status_step == 0 and not o.active


def test_user_role_flags():
    assert User(role="admin").is_admin
    assert User(role="seller").is_seller
    assert User(role="buyer").is_buyer
    assert User(role="buyer").role_name == "买家"


def test_user_password_hash_roundtrip():
    u = User(username="pwtest", nickname="密码测试")
    u.set_password("demo1234")
    assert u.check_password("demo1234")
    assert not u.check_password("demo12345")
    assert u.password_hash != "demo1234"

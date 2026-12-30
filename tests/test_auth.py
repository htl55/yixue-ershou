"""注册 / 登录 / 退出 / 访问保护的页面测试。"""
from tests.conftest import get_csrf, login, post


def test_register_page_renders(client):
    r = client.get("/auth/register")
    assert r.status_code == 200
    text = r.get_data(as_text=True)
    assert "注册" in text and "买家" in text and "卖家" in text


def test_login_page_renders(client):
    r = client.get("/auth/login")
    assert r.status_code == 200
    assert "登录" in r.get_data(as_text=True)


def test_register_success_redirects_to_login(client):
    r = post(client, "/auth/register", {
        "username": "newuser1", "nickname": "新同学", "password": "pass1234",
        "confirm": "pass1234", "role": "buyer",
    })
    assert r.status_code == 302 and "/auth/login" in (r.headers.get("Location") or "")
    login(client, "newuser1", "pass1234")
    r = client.get("/me/")
    assert r.status_code == 200 and "新同学" in r.get_data(as_text=True)


def test_register_duplicate_username(client):
    r = post(client, "/auth/register", {
        "username": "xiaolan", "nickname": "重复名", "password": "pass1234",
        "confirm": "pass1234", "role": "buyer",
    }, follow_redirects=True)
    assert "已被注册" in r.get_data(as_text=True)


def test_register_password_too_short(client):
    r = post(client, "/auth/register", {
        "username": "shortpw", "nickname": "短密码", "password": "123",
        "confirm": "123", "role": "buyer",
    }, follow_redirects=True)
    assert "密码" in r.get_data(as_text=True)


def test_register_password_mismatch(client):
    r = post(client, "/auth/register", {
        "username": "mismatch1", "nickname": "不一致", "password": "pass1234",
        "confirm": "pass9999", "role": "buyer",
    }, follow_redirects=True)
    assert "两次输入的密码不一致" in r.get_data(as_text=True)


def test_register_seller_role(client):
    r = post(client, "/auth/register", {
        "username": "newseller", "nickname": "新卖家", "password": "pass1234",
        "confirm": "pass1234", "role": "seller",
    })
    assert r.status_code == 302
    login(client, "newseller", "pass1234")
    r = client.get("/sell/")
    assert r.status_code == 200 and "卖家工作台" in r.get_data(as_text=True)


def test_login_wrong_password(client):
    r = login(client, "xiaolan", "wrong-password")
    assert r.status_code == 200
    assert "密码" in r.get_data(as_text=True) or "账号" in r.get_data(as_text=True)


def test_login_unknown_user(client):
    r = login(client, "ghost", "demo1234")
    assert r.status_code == 200 and "登录" in r.get_data(as_text=True)


def test_login_success(client):
    r = login(client, "xiaolan", "demo1234")
    assert r.status_code == 302 and (r.headers.get("Location") or "").endswith("/")
    assert client.get("/me/").status_code == 200


def test_logout(client):
    login(client, "xiaolan", "demo1234")
    r = post(client, "/auth/logout")
    assert r.status_code == 302
    assert client.get("/me/").status_code == 302


def test_protected_pages_redirect_guest(client):
    for path in ("/orders/", "/me/", "/sell/", "/admin/", "/wants/new"):
        r = client.get(path)
        assert r.status_code == 302, path
        assert "/auth/login" in (r.headers.get("Location") or "")


def test_write_action_requires_csrf(client):
    login(client, "xiaolan", "demo1234")
    r = client.post("/products/4/messages", data={"content": "无令牌"})
    assert r.status_code == 400 and "CSRF" in r.get_data(as_text=True)


def test_role_gate_returns_403_page(client):
    login(client, "xiaolan", "demo1234")  # buyer
    r = client.get("/admin/")
    assert r.status_code == 403 and "管理员" in r.get_data(as_text=True)
    r = client.get("/sell/")
    assert r.status_code == 403


def test_safe_next_only_internal(client):
    # 登录页 next 指向外部地址时，登录成功也不应跳到外站
    client.get("/auth/login?next=https://evil.example.com/x")
    r = client.post("/auth/login", data={
        "username": "xiaolan", "password": "demo1234", "csrf_token": get_csrf(client),
    }, follow_redirects=False)
    assert (r.headers.get("Location") or "").endswith("/")

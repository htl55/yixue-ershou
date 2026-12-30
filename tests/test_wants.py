"""求购墙：发布、校验、应求留言、状态筛选与关闭。"""
from tests.conftest import W_ACTIVE1, get_csrf, login, post


def test_wall_renders(client):
    r = client.get("/wants/")
    text = r.get_data(as_text=True)
    assert r.status_code == 200
    for kw in ("求购二手平板", "收考研数学复习全书", "求购二手山地车", "征集中"):
        assert kw in text, kw


def test_wall_status_tab(client):
    text = client.get("/wants/?status=已成交").get_data(as_text=True)
    assert "收考研数学" in text and "求购二手山地车" not in text


def test_wall_category_filter(client):
    text = client.get("/wants/?category=4").get_data(as_text=True)
    assert "山地车" in text and "求购二手平板" not in text


def test_new_want_requires_login(client):
    r = client.get("/wants/new")
    assert r.status_code == 302 and "/auth/login" in (r.headers.get("Location") or "")


def test_new_want_page_renders(client):
    login(client, "xiaoman", "demo1234")
    r = client.get("/wants/new")
    assert r.status_code == 200 and "发布求购" in r.get_data(as_text=True)


def test_new_want_success(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/wants/new", {
        "category_id": 3, "title": "求购二手加湿器", "budget": "45.5",
        "description": "宿舍用，噪声小优先。",
    }, follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "求购二手加湿器" in text and "45.50" in text


def test_new_want_title_too_long(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/wants/new", {
        "category_id": 1, "title": "标" * 61, "budget": "30", "description": "",
    }, follow_redirects=True)
    assert "标题" in r.get_data(as_text=True)


def test_new_want_budget_invalid(client):
    login(client, "xiaoman", "demo1234")
    for bad in ("-5", "0", "abc", "999999"):
        r = post(client, "/wants/new", {
            "category_id": 1, "title": "预算测试", "budget": bad, "description": "",
        }, follow_redirects=True)
        assert "预算" in r.get_data(as_text=True), bad


def test_new_want_description_too_long(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/wants/new", {
        "category_id": 1, "title": "描述过长", "budget": "30", "description": "描" * 301,
    }, follow_redirects=True)
    assert "描述" in r.get_data(as_text=True)


def test_reply_requires_login(client):
    r = post(client, "/wants/1/messages", {"content": "游客应求"})
    assert r.status_code == 302 and "/auth/login" in (r.headers.get("Location") or "")


def test_reply_and_display(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, f"/wants/{W_ACTIVE1}/messages", {"content": "我这里有台 iPad 2021，1650 可小刀。"},
             follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "iPad 2021" in text and "陈同学" in text


def test_reply_empty_rejected(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, f"/wants/{W_ACTIVE1}/messages", {"content": ""}, follow_redirects=True)
    assert "留言内容" in r.get_data(as_text=True)


def test_reply_to_missing_want_404(client):
    login(client, "xiaochen", "demo1234")
    r = post(client, "/wants/999/messages", {"content": "hello"})
    assert r.status_code == 404


def test_close_want_by_owner_only(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/wants/3/close", follow_redirects=False)
    assert r.status_code == 403  # 求购 3 属于 xiaobei


def test_close_want_success(client):
    login(client, "xiaobei", "demo1234")
    r = post(client, "/wants/3/close", follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "已关闭" in text
    assert client.get("/wants/").status_code == 200


def test_reply_count_visible(client):
    login(client, "xiaochen", "demo1234")
    post(client, f"/wants/{W_ACTIVE1}/messages", {"content": "第一条应求"}, follow_redirects=True)
    post(client, f"/wants/{W_ACTIVE1}/messages", {"content": "第二条应求"}, follow_redirects=True)
    text = client.get("/wants/").get_data(as_text=True)
    assert "2" in text and "应求" in text

"""商城浏览：首页、列表筛选排序分页、详情、留言。"""
from tests.conftest import get_csrf, login, post


def test_index_renders_sections(client):
    r = client.get("/")
    assert r.status_code == 200
    text = r.get_data(as_text=True)
    for kw in ("新上好物", "求购墙", "信用评分", "iPad", "求购二手平板"):
        assert kw in text, kw


def test_index_goods_only_onsale(client):
    text = client.get("/").get_data(as_text=True)
    assert "小米手环 7" not in text  # 待审核商品不上首页
    assert "斯伯丁篮球" not in text  # 已下架不上首页


def test_product_list_default(client):
    r = client.get("/products")
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and "Python编程" in text


def test_filter_by_category(client):
    text = client.get("/products?category=2").get_data(as_text=True)
    assert "iPad" in text and "罗技" in text and "高等数学教材" not in text
    assert "小米手环" not in text  # 待审核被过滤


def test_search_keyword(client):
    text = client.get("/products?q=羽毛球").get_data(as_text=True)
    assert "羽毛球拍" in text and "iPad" not in text


def test_search_no_result(client):
    text = client.get("/products?q=不存在的宝贝xyz").get_data(as_text=True)
    assert "没有找到" in text or "empty" in text


def test_search_escapes_like_wildcards(client):
    r = client.get("/products?q=%25上册%27")
    assert r.status_code == 200  # 通配符/引号被转义，不报错


def test_sort_price_asc_and_desc(client):
    import re
    text = client.get("/products?sort=price_asc").get_data(as_text=True)
    ids = [int(m) for m in re.findall(r"/products/(\d+)", text)]
    assert ids and ids[0] == 3  # 最低价 10 元线性代数排第一（iPad 1650 在第二页）
    text = client.get("/products?sort=price_desc").get_data(as_text=True)
    ids = [int(m) for m in re.findall(r"/products/(\d+)", text)]
    assert ids and ids[0] == 4  # 最高价 iPad 排第一
    assert "第三页" not in text


def test_sort_newest_and_views(client):
    assert client.get("/products?sort=new").status_code == 200
    text = client.get("/products?sort=hot").get_data(as_text=True)
    assert "iPad" in text  # 浏览量最高


def test_pagination_second_page(client):
    r = client.get("/products?page=2")
    assert r.status_code == 200 and "页" in r.get_data(as_text=True)


def test_pagination_out_of_range_returns_last(client):
    r = client.get("/products?page=999")
    assert r.status_code == 200


def test_detail_renders_and_counts_view(app, client):
    from app.extensions import db
    from app.models import Product
    r = client.get("/products/4")
    text = r.get_data(as_text=True)
    assert "iPad" in text and "留言" in text and "信用" in text
    with app.app_context():
        assert db.session.get(Product, 4).views == 513


def test_detail_404_and_status_filter(client):
    assert client.get("/products/999").status_code == 404
    assert client.get("/products/6").status_code == 404   # 待审核不公开
    assert client.get("/products/10").status_code == 404  # 已下架


def test_guest_message_redirects_to_login(client):
    r = post(client, "/products/4/messages", {"content": "游客留言"})
    assert r.status_code == 302 and "/auth/login" in (r.headers.get("Location") or "")


def test_message_add_and_display(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/products/4/messages", {"content": "电池健康截图能再发一次吗？"}, follow_redirects=True)
    text = r.get_data(as_text=True)
    assert "电池健康截图" in text and "漫同学" in text


def test_message_empty_rejected(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/products/4/messages", {"content": "   "}, follow_redirects=True)
    assert "留言内容" in r.get_data(as_text=True)


def test_message_too_long_rejected(client):
    login(client, "xiaoman", "demo1234")
    r = post(client, "/products/4/messages", {"content": "超" * 201}, follow_redirects=True)
    assert "200" in r.get_data(as_text=True)


def test_message_shows_on_detail(client):
    login(client, "xiaoman", "demo1234")
    post(client, "/products/1/messages", {"content": "笔记是铅笔还是水笔？"}, follow_redirects=True)
    text = client.get("/products/1").get_data(as_text=True)
    assert "铅笔还是水笔" in text and "站内留言" in text

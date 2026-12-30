"""生成 sql/init.sql：建库建表 + 演示数据（可重复执行）。"""
from datetime import datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

# 演示账号密码：admin/admin1234，其余 demo1234（均为虚构测试数据，仅本地演示用）
_USERS = ("admin", "xiaochen", "xiaobei", "xiaolan", "xiaoman")
HASHES = {
    u: generate_password_hash("admin1234" if u == "admin" else "demo1234",
                              method="pbkdf2:sha256", salt_length=16)
    for u in _USERS
}
OUT = Path(__file__).resolve().parent.parent / "sql" / "init.sql"
OUT.parent.mkdir(exist_ok=True)

BASE = datetime(2026, 12, 29)
def dt(days=0, hours=8, minutes=0):
    return (BASE + timedelta(days=days, hours=hours - 8, minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")

def q(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "''")

SCHEMA = """-- 易学二手 · 校园二手交易平台：建库建表 + 演示数据（可重复执行）
SET NAMES utf8mb4;
DROP DATABASE IF EXISTS yixue_ershou;
CREATE DATABASE yixue_ershou DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE yixue_ershou;

CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(32) NOT NULL UNIQUE,
  nickname VARCHAR(32) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(16) NOT NULL DEFAULT 'buyer' COMMENT 'buyer/seller/admin',
  credit_score INT NOT NULL DEFAULT 100,
  deals INT NOT NULL DEFAULT 0,
  bio VARCHAR(120) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL
) ENGINE=InnoDB;

CREATE TABLE categories (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(32) NOT NULL UNIQUE,
  sort INT NOT NULL DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE products (
  id INT AUTO_INCREMENT PRIMARY KEY,
  seller_id INT NOT NULL,
  category_id INT NOT NULL,
  title VARCHAR(80) NOT NULL,
  subtitle VARCHAR(120) NOT NULL DEFAULT '',
  description TEXT NOT NULL,
  price DECIMAL(8,2) NOT NULL,
  original_price DECIMAL(8,2) NOT NULL,
  quality VARCHAR(20) NOT NULL DEFAULT '九成新',
  image VARCHAR(120) NOT NULL DEFAULT 'default.svg',
  status VARCHAR(16) NOT NULL DEFAULT '待审核' COMMENT '待审核/在售/已下架/已售出/已驳回',
  reject_reason VARCHAR(120) NOT NULL DEFAULT '',
  views INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL,
  CONSTRAINT fk_product_seller FOREIGN KEY (seller_id) REFERENCES users(id),
  CONSTRAINT fk_product_category FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB;

CREATE TABLE orders (
  id INT AUTO_INCREMENT PRIMARY KEY,
  order_no VARCHAR(24) NOT NULL UNIQUE,
  product_id INT NOT NULL,
  buyer_id INT NOT NULL,
  seller_id INT NOT NULL,
  price DECIMAL(8,2) NOT NULL,
  status VARCHAR(16) NOT NULL DEFAULT '待发货' COMMENT '待发货/已交付/已完成/已取消',
  contact VARCHAR(60) NOT NULL DEFAULT '',
  remark VARCHAR(120) NOT NULL DEFAULT '',
  cancel_reason VARCHAR(120) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL,
  shipped_at DATETIME NULL,
  completed_at DATETIME NULL,
  cancelled_at DATETIME NULL,
  CONSTRAINT fk_order_product FOREIGN KEY (product_id) REFERENCES products(id),
  CONSTRAINT fk_order_buyer FOREIGN KEY (buyer_id) REFERENCES users(id),
  CONSTRAINT fk_order_seller FOREIGN KEY (seller_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  target_type VARCHAR(8) NOT NULL COMMENT 'product/want',
  target_id INT NOT NULL,
  sender_id INT NOT NULL,
  content VARCHAR(300) NOT NULL,
  created_at DATETIME NOT NULL,
  CONSTRAINT fk_message_sender FOREIGN KEY (sender_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE want_posts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  category_id INT NOT NULL,
  title VARCHAR(60) NOT NULL,
  budget DECIMAL(8,2) NOT NULL,
  description VARCHAR(300) NOT NULL DEFAULT '',
  status VARCHAR(16) NOT NULL DEFAULT '征集中' COMMENT '征集中/已成交/已关闭',
  created_at DATETIME NOT NULL,
  CONSTRAINT fk_want_user FOREIGN KEY (user_id) REFERENCES users(id),
  CONSTRAINT fk_want_category FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB;

CREATE TABLE credit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  delta INT NOT NULL,
  reason VARCHAR(80) NOT NULL,
  order_id INT NULL,
  created_at DATETIME NOT NULL,
  CONSTRAINT fk_credit_user FOREIGN KEY (user_id) REFERENCES users(id)
) ENGINE=InnoDB;
"""

users = [
    # username, nickname, role, credit, deals, bio, created
    ("admin", "平台管理员", "admin", 100, 0, "易学二手平台运营与内容审核", dt(0, 9)),
    ("xiaochen", "陈同学", "seller", 108, 6, "毕业甩卖，物美价廉，可小刀", dt(0, 10)),
    ("xiaobei", "北苑学长", "seller", 115, 9, "北苑 5 栋，线下交易可选图书馆门口", dt(0, 10)),
    ("xiaolan", "小岚", "buyer", 104, 5, "大二学生，爱好数码与运动", dt(0, 11)),
    ("xiaoman", "漫同学", "buyer", 98, 3, "新生找实惠好物", dt(0, 11)),
]
user_sql = "INSERT INTO users (id, username, nickname, password_hash, role, credit_score, deals, bio, created_at) VALUES\n"
rows = []
for i, (u, n, r, c, d, b, t) in enumerate(users, 1):
    rows.append(f"  ({i}, '{u}', '{q(n)}', '{HASHES[u]}', '{r}', {c}, {d}, '{q(b)}', '{t}')")
user_sql += ",\n".join(rows) + ";\n"

cats = [("教材书籍", 1), ("数码电子", 2), ("生活用品", 3), ("运动户外", 4), ("服饰鞋包", 5)]
cat_sql = "INSERT INTO categories (id, name, sort) VALUES\n" + ",\n".join(
    f"  ({i}, '{n}', {s})" for i, (n, s) in enumerate(cats, 1)) + ";\n"

products = [
    # id, seller, cat, title, subtitle, desc, price, orig, quality, image, status, reject, views, created
    (1, "xiaochen", 1, "高等数学教材（第七版）上册", "同济版，笔记齐全", "大一带过的教材，重点章节有铅笔笔记，附赠期末复习提纲。仅限校内面交。", 12.00, 45.00, "八成新", "math_book.svg", "在售", "", 156, dt(0, 12)),
    (2, "xiaochen", 1, "Python编程：从入门到实践", "附赠配套源码U盘", "刷完前半本，后半本全新。附赠我自己整理的课后习题答案打印版。", 18.00, 69.00, "九成新", "python_book.svg", "在售", "", 203, dt(0, 12, 10)),
    (3, "xiaobei", 1, "线性代数教材+习题解析", "考研党速来", "教材和习题解析一起出，无缺页无划线，适合考研二轮复习。", 10.00, 38.00, "九成新", "linear_book.svg", "在售", "", 88, dt(0, 12, 20)),
    (4, "xiaochen", 2, "iPad 2021 第九代 64G", "网课神器，带类纸膜", "自用一年，电池健康 92%，屏幕无划痕。含保护壳、类纸膜、充电器。已退出 Apple ID。", 1650.00, 2499.00, "九成新", "ipad.svg", "在售", "", 512, dt(0, 13)),
    (5, "xiaobei", 2, "罗技 G102 游戏鼠标", "RGB 光效，附原包装", "买了半年，换了无线款所以出。按键清脆，滚轮无双击。", 59.00, 129.00, "九成新", "mouse.svg", "在售", "", 167, dt(0, 13, 15)),
    (6, "xiaoman", 2, "小米手环 7", "新入手不合适", "抽奖中的，戴了两天不习惯，配件齐全基本全新。", 99.00, 239.00, "九成新", "band.svg", "待审核", "", 12, dt(0, 15)),
    (7, "xiaobei", 3, "宜家宿舍台灯", "三档色温，宿舍神器", "毕业清仓。灯泡完好，三档触摸调光正常，送全新备用灯泡一个。", 25.00, 79.00, "八成新", "lamp.svg", "在售", "", 96, dt(0, 14)),
    (8, "xiaoman", 3, "收纳箱三件套", "搬宿舍必备", "买了只用了一学期，三个尺寸都有，带滑轮那个是中号。", 20.00, 59.00, "九成新", "boxes.svg", "在售", "", 61, dt(0, 14, 25)),
    (9, "xiaochen", 4, "尤尼克斯羽毛球拍", "双拍+球桶一起出", "社团退坑。两支拍都拉过线（24 磅），送半桶球和两个手胶。", 120.00, 329.00, "九成新", "racket.svg", "在售", "", 134, dt(0, 16)),
    (10, "xiaobei", 4, "斯伯丁篮球 764", "室内外通用", "毕业了没场地打。气嘴完好，皮面磨损轻微。", 88.00, 199.00, "八成新", "basketball.svg", "已下架", "", 77, dt(0, 16, 20)),
    (11, "xiaoman", 5, "北面双肩书包", "通勤书包九成新", "女孩子自用，无破损无污渍，内衬干净。尺寸 24L。", 95.00, 399.00, "九成新", "backpack.svg", "在售", "", 145, dt(0, 17)),
    (12, "xiaochen", 5, "耐克运动跑鞋 42 码", "买小了低价出", "官网购入穿了一次不合适，鞋盒吊牌都在。", 149.00, 599.00, "九成新", "shoes.svg", "待审核", "", 23, dt(0, 17, 30)),
]
prod_sql = (
    "INSERT INTO products (id, seller_id, category_id, title, subtitle, description, price, original_price, "
    "quality, image, status, reject_reason, views, created_at) VALUES\n"
)
rows = []
sid = {u: i for i, (u, *_r) in enumerate(users, 1)}
for pid, seller, cat, title, sub, desc, price, orig, quality, img, status, reject, views, t in products:
    rows.append(
        f"  ({pid}, {sid[seller]}, {cat}, '{q(title)}', '{q(sub)}', '{q(desc)}', {price:.2f}, {orig:.2f}, "
        f"'{quality}', '{img}', '{status}', '{q(reject)}', {views}, '{t}')"
    )
prod_sql += ",\n".join(rows) + ";\n"

orders = [
    # id, no, product, buyer, price, status, contact, remark, cancel, created, shipped, completed, cancelled
    (1, "YX20261226100001201", 2, "xiaolan", 18.00, "已完成", "小岚 138****0002", "图书馆门口面交", "", dt(-3, 10), dt(-3, 11), dt(-3, 11, 5), None),
    (2, "YX20261227110502302", 5, "xiaoman", 59.00, "已交付", "漫同学 159****0521", "北苑快递柜旁", "", dt(-2, 11), dt(-2, 12), None, None),
    (3, "YX20261228153003303", 7, "xiaolan", 25.00, "待发货", "小岚 138****0002", "晚上 7 点后方便", "", dt(-1, 15), None, None, None),
    (4, "YX20261227190004404", 9, "xiaoman", 120.00, "已取消", "漫同学 159****0521", "想砍到 100 被拒", "价格没谈拢，抱歉", dt(-2, 19), None, None, dt(-2, 20)),
    (5, "YX20261228200005505", 11, "xiaolan", 95.00, "待发货", "小岚 138****0002", "", "", dt(-1, 20), None, None, None),
    (6, "YX20261225093006606", 1, "xiaoman", 12.00, "已完成", "漫同学 159****0521", "高数救急，感谢学长", "", dt(-4, 9), dt(-4, 10), dt(-4, 10, 10), None),
    (7, "YX20261226161507707", 3, "xiaolan", 10.00, "已完成", "小岚 138****0002", "", "", dt(-3, 16), dt(-3, 17), dt(-3, 17, 3), None),
]
order_sql = (
    "INSERT INTO orders (id, order_no, product_id, buyer_id, seller_id, price, status, contact, remark, "
    "cancel_reason, created_at, shipped_at, completed_at, cancelled_at) VALUES\n"
)
rows = []
for oid, no, pid, buyer, price, status, contact, remark, cancel, t, ts, tc, tx in orders:
    seller = next(p[1] for p in products if p[0] == pid)
    rows.append(
        f"  ({oid}, '{no}', {pid}, {sid[buyer]}, {sid[seller]}, {price:.2f}, '{status}', '{q(contact)}', "
        f"'{q(remark)}', '{q(cancel)}', '{t}', {f"'{ts}'" if ts else 'NULL'}, {f"'{tc}'" if tc else 'NULL'}, {f"'{tx}'" if tx else 'NULL'})"
    )
order_sql += ",\n".join(rows) + ";\n"

messages = [
    (1, "product", 4, "xiaolan", "同学你好，电池健康还能发张截图吗？", dt(0, 14, 10)),
    (2, "product", 4, "xiaochen", "可以，截图已发，92% 是设置里查的。", dt(0, 14, 15)),
    (3, "product", 2, "xiaoman", "源码 U 盘是课后习题答案那份吗？", dt(0, 15, 5)),
    (4, "product", 9, "xiaobei", "拍的线是原装还是后来拉的？", dt(0, 16, 8)),
    (5, "want", 1, "xiaobei", "我有一台 iPad 2021 在售，你可以看看 4 号商品。", dt(0, 15, 20)),
    (6, "want", 2, "xiaochen", "我有线性代数+复习全书一套，预算内可以出。", dt(0, 16, 12)),
]
msg_sql = (
    "INSERT INTO messages (id, target_type, target_id, sender_id, content, created_at) VALUES\n"
    + ",\n".join(
        f"  ({mid}, '{tt}', {tid}, {sid[sender]}, '{q(content)}', '{t}')"
        for mid, tt, tid, sender, content, t in messages
    ) + ";\n"
)

wants = [
    (1, "xiaoman", 2, "求购二手平板（网课记笔记用）", 1200.00, "预算 1200 以内，iPad 或安卓平板都行，希望电池健康 85% 以上，校内面交。", "征集中", dt(0, 15)),
    (2, "xiaolan", 1, "收考研数学复习全书一套", 30.00, "张宇或汤家凤都可以，笔记多一点没关系，越全越好。", "已成交", dt(0, 14)),
    (3, "xiaobei", 4, "求购二手山地车（毕业骑行）", 300.00, "捷安特或美利达，刹车变速正常即可，顺路可去宿舍自提。", "征集中", dt(0, 16, 30)),
]
want_sql = (
    "INSERT INTO want_posts (id, user_id, category_id, title, budget, description, status, created_at) VALUES\n"
    + ",\n".join(
        f"  ({wid}, {sid[u]}, {cat}, '{q(title)}', {budget:.2f}, '{q(desc)}', '{status}', '{t}')"
        for wid, u, cat, title, budget, desc, status, t in wants
    ) + ";\n"
)

credits = [
    (1, 2, 4, "完成交易：Python编程：从入门到实践", 1, dt(-3, 11, 6)),
    (2, 4, 2, "完成交易给卖家的信用加分", 1, dt(-3, 11, 6)),
    (3, 3, 2, "完成交易：线性代数教材", 7, dt(-3, 17, 4)),
    (4, 4, 2, "完成交易给卖家的信用加分", 7, dt(-3, 17, 4)),
]
credit_sql = (
    "INSERT INTO credit_logs (id, user_id, delta, reason, order_id, created_at) VALUES\n"
    + ",\n".join(f"  ({cid}, {uid}, {d}, '{q(r)}', {oid}, '{t}')" for cid, uid, d, r, oid, t in credits)
    + ";\n"
)

header = f"""-- 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}
-- 由 tools/make_seed_sql.py 生成；演示账号密码：admin/admin1234，其余 demo1234（均为虚构数据）
"""

OUT.write_text(header + SCHEMA + "\n" + user_sql + "\n" + cat_sql + "\n" + prod_sql + "\n" + order_sql + "\n" + msg_sql + "\n" + want_sql + "\n" + credit_sql, encoding="utf-8")
print("wrote", OUT, OUT.stat().st_size, "bytes")

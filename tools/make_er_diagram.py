"""生成数据库 E-R 图（users/categories/products/orders/messages/want_posts/credit_logs）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "docs"
OUT.mkdir(exist_ok=True)
FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_B = r"C:\Windows\Fonts\msyhbd.ttc"

W, H = 1340, 1150
img = Image.new("RGB", (W, H), "#f6f8f6")
d = ImageDraw.Draw(img)

def font(size=16, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)

def box(x, y, w, title, fields, color="#0e7a4f"):
    fh = 26
    head_h = 36
    body_h = fh * len(fields) + 10
    d.rounded_rectangle((x, y, x + w, y + head_h + body_h), radius=10, fill="#ffffff", outline=color, width=2)
    d.rectangle((x, y, x + w, y + head_h), fill=color)
    d.text((x + w // 2 - font(17, True).getlength(title) / 2, y + 7), title, font=font(17, True), fill="#ffffff")
    for i, (name, typ) in enumerate(fields):
        yy = y + head_h + 6 + i * fh
        d.text((x + 12, yy), name, font=font(14, name.startswith("PK") or name.startswith("FK")), fill="#22332b")
        d.text((x + w - 12 - font(13).getlength(typ), yy), typ, font=font(13), fill="#71837a")
    return y + head_h + body_h

def rel(x1, y1, x2, y2, label):
    d.line((x1, y1, x2, y2), fill="#8aa394", width=2)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    d.text((mx - font(13).getlength(label) / 2, my - 22), label, font=font(13, True), fill="#44614f")

d.text((40, 24), "易学二手 · 校园二手交易平台 数据库 E-R 图（yixue_ershou · MySQL 8.0 · utf8mb4 / InnoDB）", font=font(22, True), fill="#123826")

# users（居中顶部）
u_x, u_w = 520, 300
u_y = 80
box(u_x, u_y, u_w, "users（用户）", [
    ("PK  id", "INT AI"),
    ("username", "VARCHAR(32) UQ"),
    ("nickname", "VARCHAR(32)"),
    ("password_hash", "VARCHAR(255)"),
    ("role  buyer/seller/admin", "VARCHAR(16)"),
    ("credit_score", "INT"),
    ("deals", "INT"),
    ("bio / created_at", "…"),
])

# categories / products
box(60, 430, 280, "categories（分类）", [
    ("PK  id", "INT AI"),
    ("name", "VARCHAR(32) UQ"),
    ("sort", "INT"),
])
p_x, p_w = 420, 340
box(p_x, 400, p_w, "products（商品）", [
    ("PK  id", "INT AI"),
    ("FK  seller_id → users.id", "INT"),
    ("FK  category_id → categories.id", "INT"),
    ("title / subtitle / description", "…"),
    ("price / original_price", "DECIMAL(8,2)"),
    ("quality / image", "VARCHAR"),
    ("status  待审核/在售/已下架/…", "VARCHAR(16)"),
    ("reject_reason / views / created_at", "…"),
])
box(860, 430, 280, "want_posts（求购）", [
    ("PK  id", "INT AI"),
    ("FK  user_id → users.id", "INT"),
    ("FK  category_id → categories.id", "INT"),
    ("title", "VARCHAR(60)"),
    ("budget", "DECIMAL(8,2)"),
    ("description / status", "…"),
])

# orders
box(60, 760, 300, "orders（订单）", [
    ("PK  id", "INT AI"),
    ("order_no", "VARCHAR(24) UQ"),
    ("FK  product_id → products.id", "INT"),
    ("FK  buyer_id → users.id", "INT"),
    ("FK  seller_id → users.id", "INT"),
    ("price", "DECIMAL(8,2)"),
    ("status  待发货/已交付/…", "VARCHAR(16)"),
    ("contact / remark / cancel_reason", "…"),
    ("shipped_at / completed_at", "DATETIME"),
])
box(430, 790, 280, "messages（留言）", [
    ("PK  id", "INT AI"),
    ("target_type  product/want", "VARCHAR(8)"),
    ("target_id", "INT"),
    ("FK  sender_id → users.id", "INT"),
    ("content", "VARCHAR(300)"),
])
box(790, 790, 300, "credit_logs（信用日志）", [
    ("PK  id", "INT AI"),
    ("FK  user_id → users.id", "INT"),
    ("delta / reason", "…"),
    ("order_id", "INT NULL"),
])

# 关系连线
rel(u_x + 40, u_y + 230, 200, 430, "1:N 发布")
rel(u_x + 120, u_y + 230, p_x + p_w - 60, 400, "1:N 上架")
rel(u_x + 240, u_y + 230, 1000, 430, "1:N 发布求购")
rel(200, 430 + 90, 120, 760, "1:N 成交为订单")
rel(p_x + 40, 400 + 300, 210, 760, "1:N 被交易")
rel(u_x - 160, u_y + 250, 500, 790, "1:N 发出留言")
rel(u_x + 60, u_y + 250, 900, 790, "1:N 信用日志")

d.text((40, H - 74), "说明：users 1:N products（seller） / orders（buyer、seller 双向） / want_posts / messages / credit_logs；", font=font(15), fill="#5c6f64")
d.text((40, H - 48), "categories 1:N products / want_posts；orders.product_id → products；messages 通过 target_type+target_id 多态关联商品与求购；金额字段统一 DECIMAL(8,2)。", font=font(15), fill="#5c6f64")

img.save(OUT / "er_diagram.png")
print("saved", OUT / "er_diagram.png", img.size)

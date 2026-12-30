"""生成功能结构图（五大模块 × 三角色）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "docs"
FONT, FONT_B = r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhbd.ttc"
W, H = 1340, 980
img = Image.new("RGB", (W, H), "#f6f8f6")
d = ImageDraw.Draw(img)

def font(size=16, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)

GREEN = "#0e7a4f"
AMBER = "#b97f1e"
PURPLE = "#5e35b1"

d.text((40, 26), "易学二手 · 校园二手交易平台 功能结构图", font=font(24, True), fill="#123826")

def module(x, y, w, h, title, color):
    d.rounded_rectangle((x, y, x + w, y + h), radius=12, fill="#ffffff", outline=color, width=2)
    d.rectangle((x, y, x + w, y + 40), fill=color)
    d.text((x + w // 2 - font(17, True).getlength(title) / 2, y + 8), title, font=font(17, True), fill="#ffffff")

def item(x, y, w, text):
    d.rounded_rectangle((x, y, x + w, y + 34), radius=8, fill="#eef4ef", outline="#c8dbcd", width=1)
    d.text((x + 12, y + 7), text, font=font(14), fill="#22332b")

# 顶部角色
for i, (name, color) in enumerate([("买家", GREEN), ("卖家", AMBER), ("管理员", PURPLE)]):
    x = 300 + i * 260
    d.rounded_rectangle((x, 80, x + 200, 130), radius=26, fill=color)
    d.text((x + 100 - font(16, True).getlength(name) / 2, 94), name, font=font(16, True), fill="#ffffff")

cols = [
    (60, GREEN, "商品浏览与检索", [
        "首页：新上好物 / 求购墙 / 统计", "分类筛选 + 关键词搜索", "4 种排序 + 分页（每页 8）",
        "商品详情：浏览量 / 卖家信用", "站内留言咨询（留痕公开）", "防注入：LIKE 通配符转义",
    ]),
    (300, AMBER, "交易与求购", [
        "下单（联系方式校验）", "单件商品唯一进行中交易", "订单列表 / 详情 / 进度条",
        "买家取消 / 卖家拒绝订单", "卖家确认面交 → 买家确认", "求购发布 / 应求留言 / 关闭",
    ]),
    (540, GREEN, "信用体系（创新）", [
        "完成交易双方信用 +2", "信用日志全程留痕", "四级信用等级徽章",
        "卖家卡片展示信用与成交数", "订单页展示对方信用", "个人中心信用明细",
    ]),
    (780, AMBER, "卖家工作台", [
        "发布商品（提交审核）", "价格 / 原价 / 成色校验", "编辑商品（仅限本人）",
        "上架 / 下架切换", "订单确认面交 / 拒绝", "店铺数据统计",
    ]),
    (1020, PURPLE, "管理后台", [
        "数据看板（成交额 / 状态分布）", "商品审核：通过 / 驳回（原因）", "订单监管：强制取消",
        "用户列表与信用分", "越权拦截 403", "全局 CSRF 防护",
    ]),
]
for x, color, title, items in cols:
    module(x, 170, 260, 60 + 44 * len(items), title, color)
    for i, it in enumerate(items):
        item(x + 14, 226 + i * 44, 232, it)

d.text((40, H - 60), "技术栈：Flask 3 + Flask-SQLAlchemy + Flask-Login + MySQL 8.0（PyMySQL）+ Jinja2 服务端渲染 + 原生 CSS；", font=font(15), fill="#5c6f64")
d.text((40, H - 34), "安全：PBKDF2-SHA256 密码哈希、CSRF 令牌、roles_required 三角色权限、统一异常页（400/403/404/409/500）。", font=font(15), fill="#5c6f64")

img.save(OUT / "功能结构图.png")
print("saved", OUT / "功能结构图.png", img.size)

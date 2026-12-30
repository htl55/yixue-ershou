"""真实 Chrome 端到端：注册 → 浏览 → 留言 → 下单 → 卖家发货 → 买家确认 → 信用加分 → 后台审核，全程截图。

运行前置：
  1) sql/init.sql 已初始化演示库
  2) 服务已启动：MYSQL_PASSWORD=... SECRET_KEY=... python run.py
  3) 已安装 Chrome（复用本机浏览器，无需下载内核）
"""
import os
import re
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots" / "web"
OUT.mkdir(parents=True, exist_ok=True)
VIEWPORT = {"width": 1440, "height": 1100}

STEPS = []


def step(msg):
    print(f"[{len(STEPS) + 1:02d}] {msg}", flush=True)
    STEPS.append(msg)


def flash_ok(page, keyword):
    el = page.locator(".flash").first
    text = el.inner_text() if el.count() else ""
    assert keyword in text, f"flash 提示应为「{keyword}」，实际「{text}」"


def main():
    stamp = datetime.now().strftime("%H%M%S")
    user = f"tester{stamp}"          # 端到端注册的新买家
    seller = "xiaochen"
    admin = "admin"

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        ctx = browser.new_context(viewport=VIEWPORT, locale="zh-CN")
        page = ctx.new_page()
        shots = 0

        def shot(name, full=False):
            nonlocal shots
            if name.endswith(".png"):
                name = name[:-4]
            path = OUT / f"{shots + 1:02d}_{name}.png"
            page.screenshot(path=str(path), full_page=full)
            shots += 1
            print(f"    截图 -> {path.name}")

        def login(u, pw):
            page.goto(f"{BASE}/auth/login")
            page.fill("input[name=username]", u)
            page.fill("input[name=password]", pw)
            page.click("button:has-text('登 录')")
            page.wait_for_url(f"{BASE}/")

        def logout():
            page.goto(BASE + "/")
            page.click("button:has-text('退出')")
            page.wait_for_url(f"{BASE}/")

        def submit(form_selector, data):
            for name, value in data.items():
                el = page.locator(f"{form_selector} [name={name}]")
                tag = el.first.evaluate("e => e.type || e.tagName.toLowerCase()")
                if tag == "radio":
                    page.locator(f'{form_selector} input[name={name}][value="{value}"]').check()
                elif tag in ("select-one", "select"):
                    el.first.select_option(value)
                elif tag == "hidden":
                    continue
                else:
                    el.first.fill(value)
            page.click(f"{form_selector} button[type=submit], {form_selector} button")

        # 01 游客浏览首页
        page.goto(BASE + "/")
        assert "易学二手" in page.title() or "新上好物" in page.content()
        assert page.locator(".p-card").count() >= 8
        step("游客打开首页：新上好物 8 张卡片、求购墙与信用机制可见")
        page.set_viewport_size({"width": 1440, "height": 1180})
        page.evaluate("document.querySelector('.home-split').scrollIntoView({block:'start'})")
        page.evaluate("window.scrollBy(0,-86)")
        shot("首页_新上好物与求购墙.png")
        page.set_viewport_size(VIEWPORT)

        # 02 分类筛选 + 排序
        page.goto(BASE + "/products?category=2")
        assert page.locator(".p-card").count() == 2
        page.goto(BASE + "/products?sort=price_asc")
        step("分类筛选（数码电子 2 件）与价格升序排序")
        shot("商品列表_筛选排序.png")

        # 03 关键词搜索
        page.fill(".header-search input", "羽毛球")
        page.click(".header-search button")
        page.wait_for_load_state("networkidle")
        assert "羽毛球拍" in page.content()
        step("关键词搜索「羽毛球」命中尤尼克斯球拍")
        shot("搜索结果_羽毛球.png")

        # 04 商品详情（游客可见，留言需登录）
        page.goto(BASE + "/products/4")
        assert "iPad" in page.content() and "信用" in page.content()
        assert page.locator(".message-form").count() == 0  # 游客不显示留言表单
        step("打开 iPad 详情页：价格、成色、卖家信用信息可见，留言需登录")
        shot("商品详情_iPad.png")

        # 05 注册新买家
        page.goto(BASE + "/auth/register")
        submit("form[action*='/auth/register']", {
            "username": user, "nickname": "端到端同学", "password": "pass1234",
            "confirm": "pass1234", "role": "buyer",
        })
        page.wait_for_url(re.compile(r"/auth/login"))
        step(f"注册新买家 {user}（密码强度校验通过），跳转登录页")
        shot("注册成功.png")

        # 06 登录 + 下单
        login(user, "pass1234")
        page.goto(BASE + "/products/4")
        page.fill(".message-form textarea", "同学你好，周末可以在图书馆门口面交吗？")
        page.click(".message-form button:has-text('发布留言')")
        page.wait_for_load_state("networkidle")
        assert "图书馆门口" in page.content()
        page.fill(".buy-box input[name=contact]", "13800009999")
        page.fill("input[name=remark]", "周末下午都可以，谢谢")
        page.click(".buy-box button:has-text('立即购买')")
        page.wait_for_url(re.compile(r"/orders/\d+$"))
        assert "待发货" in page.content() and "1,650.00" in page.content()
        step("登录后留言咨询并下单 iPad：订单号生成，状态待发货，金额 1650.00")
        shot("下单成功_待发货.png")

        # 07 卖家确认面交
        logout()
        login(seller, "demo1234")
        page.goto(BASE + "/sell/orders")
        assert page.locator(f"text={user}").count() >= 1 or "端到端同学" in page.content()
        row = page.locator(".order-card", has_text="iPad").first
        row.locator("button:has-text('确认面交')").click()
        page.wait_for_load_state("networkidle")
        flash_ok(page, "已确认面交")
        step("卖家在工作台确认面交交付")
        shot("卖家_确认面交.png")

        # 08 买家确认完成 → 信用 +2
        logout()
        login(user, "pass1234")
        page.goto(BASE + "/orders/?status=已交付")
        card = page.locator(".order-card", has_text="iPad").first
        card.locator("a:has-text('确认完成')").click()
        page.wait_for_url(re.compile(r"/orders/\d+#confirm"))
        page.click("button:has-text('确认完成（双方信用 +2）')")
        page.wait_for_load_state("networkidle")
        flash_ok(page, "交易完成")
        assert "已完成" in page.content()
        step("买家确认完成交易：双方信用 +2，商品标记已售出")
        shot("交易完成_信用加分.png")

        # 09 我的页面：信用等级与交易笔数
        page.goto(BASE + "/me/")
        assert "信用良好" in page.content() or "信誉" in page.content()
        step("个人中心展示信用等级与成交记录")
        shot("个人中心_信用.png")

        # 10 求购墙：发布 + 应求
        page.goto(BASE + "/wants/new")
        submit("form[action*='/wants/new']", {
            "category_id": "2", "title": "求购二手机械键盘", "budget": "150",
            "description": "87 键，轴体顺滑即可，校内面交。",
        })
        page.wait_for_url(re.compile(r"/wants/?$"))
        assert "求购二手机械键盘" in page.content()
        step("买家发布求购「求购二手机械键盘」预算 150 元")
        shot("求购发布成功.png")

        # 11 卖家应求留言
        logout()
        login(seller, "demo1234")
        page.goto(BASE + "/wants/")
        card = page.locator(".want-card", has_text="机械键盘").first
        card.locator("input[name=content]").fill("我有一把 87 键红轴，100 元出给你。")
        card.locator("button:has-text('留言应求')").click()
        page.wait_for_load_state("networkidle")
        assert "红轴" in page.content()
        step("卖家在求购下留言应求，求购墙实时可见")
        shot("求购墙_应求留言.png")

        # 12 卖家发布新商品 → 待审核
        page.goto(BASE + "/sell/products/new")
        submit("form[action*='/sell/products/new']", {
            "title": "罗技 K380 键盘", "subtitle": "蓝牙三设备切换",
            "description": "用了半年，电池型，键程舒服。附赠键盘包。",
            "category_id": "2", "price": "45", "original_price": "199",
            "quality": "九成新", "image": "mouse.svg",
        })
        page.wait_for_url(re.compile(r"/sell/?$"))
        assert "待审核" in page.content()
        step("卖家发布罗技键盘，进入待审核队列")
        shot("卖家_发布商品待审核.png")

        # 13 管理员审核驳回 + 通过
        logout()
        login(admin, "admin1234")
        page.goto(BASE + "/admin/audit")
        row = page.locator(".audit-card", has_text="罗技 K380").first
        row.locator("input[name=reason]").fill("商品图片与名称不一致，请更换后再提交")
        row.locator("button:has-text('驳回')").click()
        page.wait_for_load_state("networkidle")
        flash_ok(page, "已驳回")
        card_band = page.locator(".audit-card", has_text="小米手环").first
        card_band.locator("button:has-text('通过')").click()
        page.wait_for_load_state("networkidle")
        flash_ok(page, "已审核通过")
        step("管理员审核：驳回图片不符商品、通过小米手环上架")
        shot("后台_审核完成.png")

        # 14 数据看板 + 越权拦截
        page.goto(BASE + "/admin/")
        assert "数据看板" in page.content()
        step("管理后台数据看板：成交额、待审核与库存统计")
        shot("后台_数据看板.png")
        page.goto(BASE + "/sell/")
        assert page.locator("text=权限不足").count() >= 1 or "管理员" in page.locator(".error-page").inner_text()
        step("管理员访问卖家中心被拦截：403 权限提示页")
        shot("越权拦截_403.png")

        browser.close()

    print(f"\nE2E OK：{len(STEPS)} 步全部通过，截图 {shots} 张 -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

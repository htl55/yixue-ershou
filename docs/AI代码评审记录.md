# AI 代码评审记录（AI 建议 → 人工裁决）

本项目在编码完成后，使用 WorkBuddy AI 助手对全部源码做了一轮代码评审，共提出 **12 条建议**：采纳 10 条、拒绝 2 条。以下为记录摘要。

| # | AI 建议 | 裁决 | 落实位置 | 验证 |
|---|---|---|---|---|
| 1 | `Category.products` 使用 `lazy="joined"`，`scalars().all()` 会因集合型预加载抛 `InvalidRequestError` | **采纳**。改为按需加载 | `models.py` | `test_index_renders_sections` 等列表用例 |
| 2 | `admin.users` 对 `User.products` 做 joinedload，与 dynamic 关系冲突 | **采纳**。移除预加载，改为页面内按需统计 | `admin.py::users` | `test_users_page_with_counts_and_credit` |
| 3 | `sell.py` / `admin.py` 缺少 `current_user`、`Category` 导入（代码评审静态检查发现） | **采纳**。补齐导入 | 两个蓝图 | 全部卖家 / 后台用例 |
| 4 | 模板使用 `level_of` 但未注册为 Jinja 全局 | **采纳**。注册 `app.jinja_env.globals["level_of"]` | `app/__init__.py` | `test_admin_users`、profile 页 |
| 5 | `config.py` 在类加载时拼装 URI，测试覆盖 `MYSQL_DB` 后仍连旧库 | **采纳**。`create_app` 内按最终配置重建 URI | `app/__init__.py` | 测试库隔离（`yixue_ershou_test`） |
| 6 | `to_money(None)` 等非法输入会抛异常 | **采纳**。捕获后回退 `0.00` | `utils/pricing.py` | `test_to_money_invalid_fallback` |
| 7 | 求购墙缺少分类筛选（原型里规划了但未实现） | **采纳**。补 `category` 参数与模板筛选条 | `wants.py`、`wants.html` | `test_wall_category_filter` |
| 8 | 建议加购改为多商品购物车 | **拒绝**。工单 B4 明确“单件商品直购”，且唯一进行中交易是核心业务规则；购物车反而与该规则冲突 | — | `test_place_duplicate_active_conflict` |
| 9 | 建议引入 Flask-WTF 替代手写 CSRF | **拒绝**。手写实现仅 30 行、行为可测（CSRF_FAILED 400），引入新依赖收益低且与现有测试耦合 | — | `test_write_action_requires_csrf` |
| 10 | 留言 / 应求未校验纯空白输入 | **采纳**。`strip()` 后按 2~200 字校验 | `shop.py`、`wants.py` | `test_message_empty_rejected`、`test_reply_empty_rejected` |
| 11 | 登录 next 参数可能跳外站（开放重定向） | **采纳**。`safe_next_url` 仅放行站内相对路径 | `utils/security.py` | `test_safe_next_only_internal` |
| 12 | 注册成功直接自动登录体验更好 | **采纳一半**。保留跳登录页（明确告知密码规则成功），但 flash 提示改为“注册成功，请使用新账号登录” | `auth.py` | `test_register_success_redirects_to_login` |

- **第 8、9 条拒绝理由**已与实训目标核对：B4 工单要求“单件商品直购 + 交易留痕”，购物车与第三方表单库不属于工单范围；拒绝而不实现，避免超出范围的功能蔓延。
- 全部采纳项均有对应 pytest 用例锁定行为，评审后 106 项测试全部通过。

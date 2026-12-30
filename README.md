# 易学二手 · 校园二手交易平台

《Python 项目开发综合实训》工单 B4 成果：面向校园场景的多角色二手交易平台（买家 / 卖家 / 管理员），Flask + MySQL 8.0 服务端渲染实现，含信用体系与求购墙两项创新功能。

| 项 | 说明 |
|---|---|
| 技术栈 | Python 3.12 / Flask 3.1 / Flask-SQLAlchemy / Flask-Login / MySQL 8.0（PyMySQL）/ Jinja2 / 原生 CSS |
| 数据规模 | 7 张表；演示快照 6 用户、5 分类、13 商品、8 订单、8 留言、4 求购、6 条信用日志 |
| 测试 | pytest 106 项全部通过（独立测试库 `yixue_ershou_test`）；真实 Chrome 端到端 15 步全流程 |
| 安全 | PBKDF2-SHA256 密码哈希、全局 CSRF、三角色权限拦截、LIKE 转义、统一异常页 |

## 1. 解决什么问题

校园二手交易长期依赖微信群 / QQ 群刷屏，存在四个痛点：

1. **信息淹没**：群消息瀑布流，商品无法按分类、价格检索；
2. **无信用约束**：买卖双方互相不了解，爽约、放鸽子无从追责；
3. **交易无留痕**：沟通记录散落在私聊，出现纠纷口说无凭；
4. **内容无人把关**：广告、违规物品混在闲置里。

本项目把闲置商品、求购需求、留言沟通、订单状态与信用记录集中到一个平台上，用**信用分 + 全程留痕**约束双方行为，用**管理员审核**把关内容质量。

## 2. 主要功能

| 模块 | 功能 |
|---|---|
| 商品浏览 | 首页（新上好物 / 求购墙 / 平台统计）、分类筛选、关键词搜索、4 种排序（最新 / 价格升降 / 人气）、分页、商品详情（成色、浏览量、卖家信用） |
| 站内留言 | 商品下公开留言咨询（2~200 字留痕），支持匿名浏览、登录发言 |
| 交易 | 买家下单（联系方式校验、单件商品同一时间仅一笔进行中交易）、订单列表 / 详情 / 三步进度条、买家取消、卖家确认面交 / 拒绝、买家确认完成 |
| 求购墙（创新） | 买家发布求购（标题 / 预算 / 描述校验）、卖家留言应求、状态筛选（征集中 / 已成交 / 已关闭）、分类筛选、发布人关闭 |
| 信用体系（创新） | 完成交易双方信用 +2，全部变更写 `credit_logs` 留痕；四级信用等级（信誉极佳 / 信用良好 / 信用一般 / 需改进）；卖家卡片展示信用徽章与成交笔数 |
| 卖家工作台 | 发布商品（进入审核队列）、编辑本人商品、上架 / 下架切换、订单处理、店铺数据统计 |
| 管理后台 | 数据看板（用户 / 商品 / 订单统计、分类成交额）、商品审核（通过 / 驳回需填原因）、订单强制取消、用户列表 |

## 3. 快速开始

### 3.1 环境要求

| 项 | 要求 |
|---|---|
| Python | ≥ 3.10（实测 3.12.14） |
| MySQL | ≥ 8.0（实测 8.0.28） |
| 依赖 | `pip install -r requirements.txt` |

### 3.2 初始化

```bash
# 1) 建库建表 + 演示数据（可重复执行）
mysql -h127.0.0.1 -uroot -p < sql/init.sql

# 2) 配置环境变量（参考 .env.example）
#    Windows PowerShell：
$env:MYSQL_PASSWORD = "你的MySQL密码"
$env:SECRET_KEY = "一串随机字符串"

# 3) 启动
python run.py        # http://127.0.0.1:5000/
```

演示账号（均为虚构数据，密码见 `sql/init.sql` 头部注释）：

| 账号 | 角色 | 用途 |
|---|---|---|
| `admin` | 管理员 | 审核商品、监管订单 |
| `xiaochen` / `xiaobei` | 卖家 | 发布 / 管理商品、处理订单 |
| `xiaolan` / `xiaoman` | 买家 | 浏览 / 留言 / 下单 |

### 3.3 运行测试

```bash
# 需先设置 MYSQL_PASSWORD（测试库 yixue_ershou_test 自动创建）
set MYSQL_PASSWORD=你的密码        # PowerShell: $env:MYSQL_PASSWORD=...
.venv\Scripts\python.exe -m pytest -q          # 106 项
.venv\Scripts\python.exe tools\e2e_web.py      # 真实 Chrome 端到端（需先启动服务）
```

## 4. 使用示例（真实执行记录）

**游客浏览商品列表（`GET /products?category=2`）** → 数码电子分类 2 件在售商品（iPad / 罗技鼠标），待审核与已下架商品自动过滤：

```text
/ipad-2021-第九代-64g        ¥1,650.00  九成新  浏览 512
/logitech-g102-游戏鼠标      ¥59.00     九成新  浏览 167
```

**买家下单（POST /orders/place/4）** → 订单号 `YX20261230171019720`，状态「待发货」：

```text
订单号：YX20261230171019720
商品：iPad 2021 第九代 64G
成交价：¥1,650.00
状态：待发货 → 卖家确认面交 → 买家确认完成（双方信用 +2）
```

**完成交易后信用变化** → 双方 `credit_score` +2，`credit_logs` 新增两条留痕：

```text
xiaolan  信用分 104 → 106  等级：信用良好
xiaochen 信用分 108 → 110  等级：信誉极佳
```

**管理员驳回商品** → 填写 2~120 字原因，卖家工作台展示驳回理由，商品状态「已驳回」：

```text
商品「耐克运动跑鞋 42 码」已驳回
驳回原因：商品图片与实物不符，请更换实拍图后重新提交
```

## 5. 目录结构

```text
yixue-ershou/
├─ run.py                       # 启动入口（python run.py）
├─ requirements.txt             # 运行依赖
├─ requirements-dev.txt         # 测试 / 端到端依赖
├─ .env.example                 # 环境变量模板
├─ app/
│  ├─ __init__.py               # 应用工厂：蓝图装配、CSRF、统一异常、模板全局
│  ├─ config.py                 # 配置（密码 / SECRET_KEY 只从环境变量读取）
│  ├─ models.py                 # 7 个模型：User/Category/Product/Order/Message/WantPost/CreditLog
│  ├─ extensions.py             # db / login_manager 等扩展
│  ├─ blueprints/               # 7 个蓝图
│  │  ├─ auth.py                # 注册 / 登录 / 退出
│  │  ├─ shop.py                # 首页 / 列表 / 详情 / 留言
│  │  ├─ wants.py               # 求购墙
│  │  ├─ trade.py               # 下单 / 订单流转 / 信用加分
│  │  ├─ sell.py                # 卖家工作台
│  │  ├─ admin.py               # 管理后台
│  │  └─ me.py                  # 个人中心
│  ├─ utils/                    # security(CSRF/权限) / credit(信用) / pricing / errors
│  ├─ templates/                # 21 个 Jinja2 模板（含 admin/、sell/、_macros.html）
│  └─ static/                   # css/style.css、img/（本地 SVG 插画，无 CDN）
├─ sql/
│  ├─ init.sql                  # 建库建表 + 演示数据（可重复执行）
│  └─ dump.sql                  # 最终演示数据快照
├─ tests/                       # pytest：7 个文件 106 项用例
├─ tools/
│  ├─ e2e_web.py                # 真实 Chrome 端到端（15 步 + 截图）
│  ├─ make_seed_sql.py          # 生成 init.sql（含密码哈希）
│  ├─ make_product_images.py    # 生成商品 SVG 插画
│  ├─ make_er_diagram.py        # 生成 E-R 图
│  └─ make_struct_diagram.py    # 生成功能结构图
├─ docs/                        # 需求分析与设计 / 测试记录 / AI 使用日志 / 评审记录 / 问题记录 / E-R 图 / 结构图
└─ screenshots/                 # web（15 张浏览器截图）、db、test（真实终端截图）
```

## 6. 设计要点

1. **多角色权限**：`roles_required("buyer"/"seller"/"admin")` 装饰器统一拦截；未登录跳登录页（带 next），角色不符返回 403 中文提示页。
2. **单件商品唯一交易**：下单前查同商品「待发货 / 已交付」订单，存在即 409 冲突；取消 / 拒绝后商品自动回到可售状态。
3. **状态机集中**：订单状态流转（待发货 → 已交付 → 已完成 / 已取消）只在蓝图中收口，非法流转一律 409 并给出当前状态说明。
4. **留言留痕**：商品留言与求购应求均写入 `messages`（`target_type` + `target_id` 多态关联），公开可查，成为交易纠纷的依据。
5. **信用闭环**：确认完成事务内同时更新双方 `deals`、`credit_score` 并写 `credit_logs`，报告中的信用数字均可追溯到日志表。
6. **异常统一**：业务错误抛 `AppError`，HTTP 异常与未捕获异常统一渲染中文错误页（含错误码），500 不泄露堆栈。

## 7. 已知限制

- 面向校内面交场景，未实现线上支付、物流与即时聊天；
- 商品图片为本地 SVG 插画，未实现真实图片上传与存储；
- `run.py` 为开发服务器，生产部署需 WSGI 容器与 HTTPS；
- 站内信为留言板式（非即时），未做消息通知推送；
- 演示数据与截图采集于 2026-12-30，重跑 `sql/init.sql` 会重置。

## 8. 合规声明

演示数据全部虚构（用户、联系方式均为测试值），不包含任何真实个人信息；密码哈希使用 PBKDF2-SHA256 加盐，仓库不含明文密码、数据库密码与 SECRET_KEY。本项目仅用于课程实训演示。

## 9. 许可证

[MIT License](LICENSE)

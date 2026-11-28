# UI 自动化框架（Playwright + pytest + Allure）

针对 `https://mall.deyunce.com/pc/` 的端到端 UI 自动化测试框架。对话给出用例即可转成 pytest 脚本、真实执行、生成带截图/录屏的 Allure 报告，并推送到 Gitee。

## 核心特性

- **单浏览器 + 单登录态**：整个会话只启动一个浏览器、只登录一次，每条用例仅新建 page，快且隔离。
- **失败快速取证**：断言只等 1 秒（可配），失败瞬间截图；全局重试 2 次，3 次不符即判失败。
- **简洁中文归因**：报告里失败原因统一为 3 行（原因 / 实际 / 页面弹窗），不再刷屏堆栈。
- **完整证据链**：每条用例自动附带结束截图、失败现场截图、操作录屏（webm），直接在 Allure 报告播放。
- **真人操作节奏**：默认每个操作注入 250ms 延迟，避免机器式连点。

## 环境准备

1. Python 3.10+，Chrome/Edge 浏览器
2. JDK（Allure CLI 依赖）与 Allure CLI 2.x：`allure --version` 能输出版本号
3. 安装依赖（默认有头模式，浏览器通道 chrome）：

```bash
python -m venv .venv
# Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
# 国内可用镜像：-i https://mirrors.aliyun.com/pypi/simple
playwright install ffmpeg   # 录屏必需，仅需一次
```

4. 复制 `.env.example` 为 `.env` 并填写凭证。框架会**自动加载** `.env`，无需 source/export；外部已设置的环境变量优先级更高。

## 一键运行（推荐）

```bash
python cli.py run            # 执行全量用例 + 生成 Allure 报告
python cli.py run smoke      # 只跑冒烟用例
python cli.py run cart       # 只跑购物车模块
python cli.py report         # 仅从已有结果生成报告
python cli.py clean          # 清理报告产物
python cli.py doctor         # 检查依赖/凭证/浏览器是否就绪
```

也可直接用 pytest（`.env` 会自动加载）：

```bash
python -m pytest -m smoke
allure generate reports/allure-results -o reports/allure-report --clean
```

报告入口：`reports/allure-report/index.html`

## 新增用例（5 步）

1. 在 `tests/` 下建 `test_模块.py`，或追加到已有文件。
2. 用 `@allure.feature/story/title/severity` 注解，`title` 里写用例编号（如 `TC_CART_001 xxx`）。
3. 选择 fixture：需登录用 `cart` / `page`，未登录用 `guest_page`；无需账号的用例不要打 `@needs_login`。
4. 在 `pages/` 的 Page Object 里补语义方法（不要在用例里写裸 `locator`/`cart.page.xxx`）。
5. 跑 `python cli.py run <marker>` 验证，提交推送 Gitee。

用例模板见 `tests/_template_test.py`。可用的 Page Object 方法见下方"语义方法速查"。

### 语义方法速查

`CartPage`（`pages/cart_page.py`）：
`open()` / `clear()` / `add_product()` / `add_and_open()` / `increase_qty()` / `decrease_qty()` /
`toggle_select_all()` / `toggle_item_checkbox()` / `delete_row_item()` / `delete_selected_confirm()` /
`cancel_delete()` / `expect_empty()` / `expect_qty(n)` / `expect_total("3")` / `expect_badge(1)` /
`expect_selected_count(n)` / `expect_select_all_unchecked()` / `expect_columns(...)`

`LoginPage`（`pages/login_page.py`）：
`open()` / `login(user, pass)` / `switch_to_password_tab()` / `expect_logged_in()` / `expect_login_error(text)`

## 配置（`.env`）

| 变量 | 说明 | 默认 |
|---|---|---|
| `UI_BASE_URL` | 登录页地址 | 站点登录页 |
| `UI_ORIGIN` | 站点根地址 | `https://mall.deyunce.com` |
| `UI_BASIC_AUTH_USER/PASS` | nginx Basic Auth（必须，否则 401） | 空 |
| `UI_LOGIN_USER/PASS` | 商城业务账号（购物车用例必须） | 空 |
| `UI_BROWSER_CHANNEL` | `chrome`/`msedge`/`bundled` | `chrome` |
| `UI_HEADLESS` | `0` 有头，`1` 无头 | `0` |
| `UI_ASSERT_TIMEOUT_MS` | 断言等待窗口 | `1000` |
| `UI_SLOW_MO_MS` | 每个操作延迟，0 为取消 | `250` |
| `UI_TIMEOUT_MS` / `UI_NAV_TIMEOUT_MS` | 操作 / 导航超时 | `10000` / `60000` |

> 未配置账号时相关用例会**跳过**（不算通过）。凭证只在本地 `.env`，已 `.gitignore` 排除，切勿提交。

## 目录结构

```
ui-automation/
├── cli.py                 # 统一入口（run/report/clean/doctor）
├── conftest.py            # 全局夹具与证据收集钩子
├── pytest.ini             # pytest 与 Allure 配置
├── config/settings.py     # 环境变量集中配置（自动加载 .env）
├── pages/                 # Page Object（语义方法，隔离 DOM）
├── tests/                 # 用例
├── tools/                 # DOM 探查脚本（probe_common.py 为公共库）
└── reports/               # 产物（不入版本库）
    ├── screenshots/       # 失败截图
    ├── videos/            # 操作录屏
    ├── allure-results/    # Allure 原始数据
    └── allure-report/     # Allure HTML 报告
```

## 常见问题

- **报告里看不到截图/录屏**：确认用 `cli.py run` 而非直接拼命令；报告入口是 `reports/allure-report/index.html`（不是 `allure-results`）。
- **全部用例被跳过**：`.env` 未配置 Basic Auth 或业务账号；用 `python cli.py doctor` 自查。
- **录屏报 ffmpeg 缺失**：执行一次 `playwright install ffmpeg`。
- **页面改版定位器失效**：跑 `python tools/probe_cart.py` 等探针，看 INPUTS/BUTTONS 段，回填对应 Page Object。
- **多用户并行**：当前购物车用例共用同一业务账号且靠 UI 清车，**不支持并行**（勿用 pytest-xdist）。

## 约定与限制

- 同一条用例最多执行 3 次（首次 + 2 次重试），仅重试失败用例。
- 断言 1 秒窗口是为了捕捉瞬时错误弹窗；慢环境可调大 `UI_ASSERT_TIMEOUT_MS`。
- `reports/` 为本地产物，不入 Git；历史趋势需 CI 单独归档。

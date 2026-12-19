# UI 自动化框架（Playwright + pytest + Allure）

针对 `https://mall.deyunce.com/pc/` 的端到端 UI 自动化测试框架，覆盖登录与购物车。使用 Page Object 组织操作和断言，支持通过命令行运行并生成 Allure 报告。

## 运行约定

- **浏览器与登录态**　已登录用例复用一次业务登录，游客用例分别创建独立浏览器上下文。
- **购物车保护**　建议使用专用测试账号。默认要求初始购物车为空，结束时只尝试回收本用例从空车加入的指定测试商品。发现其他商品、行数异常或无法确认商品行时停止清理。
- **故障证据**　失败时保留错误和调用记录，并附中文摘要与截图，登录和加购等准备阶段也会取证。登录异常去除表单快照，截图遮盖密码输入框。录屏可全部保留、仅保留失败或关闭。报告仍可能包含页面上的个人信息，请限制访问。
- **重试与等待**　只重试超时和部分临时网络错误。操作默认不加人为延迟，调试时可设置 `UI_SLOW_MO_MS=250`。

## 环境准备

1. Python 3.10+，Chrome/Edge 浏览器
2. JDK（Allure CLI 依赖）与 Allure CLI 2.x：`allure --version` 能输出版本号
3. 安装依赖（默认有头模式，浏览器通道 chrome）：

```bash
python -m venv .venv
# Windows PowerShell 激活环境。macOS/Linux 请执行 source .venv/bin/activate
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m playwright install ffmpeg   # 关闭录屏时可省略
```

4. 复制 `.env.example` 为 `.env` 并填写凭证。框架会**自动加载** `.env`，无需 source/export；外部已设置的环境变量优先级更高。

如果要清理上次运行遗留的指定商品，请确认是专用账号，并将 `UI_CART_TEST_ACCOUNT` 明确设为与 `UI_LOGIN_USER` 相同的账号名。最多允许清理 20 行，超出上限时不会开始删除。即使启用清理，也请勿与手工操作或其他任务共用同一账号。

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
3. 选择夹具。`cart`、`cart_with_item` 和 `page` 自动检查业务账号。使用 `guest_page` 时仅需 Basic Auth，若要验证登录成功，另加 `@pytest.mark.needs_login`。
4. 在 `pages/` 的 Page Object 里补语义方法（不要在用例里写裸 `locator`/`cart.page.xxx`）。
5. 跑 `python cli.py run <marker>` 验证。

用例模板见 `tests/_template_test.py`。可用的 Page Object 方法见下方"语义方法速查"。

### 语义方法速查

`CartPage`（`pages/cart_page.py`）：
`open()` / `clear()` / `add_product()` / `add_and_open()` / `increase_qty()` / `decrease_qty()` /
`toggle_select_all()` / `toggle_item_checkbox()` / `delete_row_item()` / `delete_selected_confirm()` /
`cancel_delete()` / `expect_empty()` / `expect_qty(n)` / `expect_total("3")` / `expect_badge(1)` /
`expect_product()` / `expect_shopping_button()` / `expect_selected_count(n)` / `expect_select_all_unchecked()` / `expect_columns(...)`

`LoginPage`（`pages/login_page.py`）：
`open()` / `login(user, pass)` / `switch_to_password_tab()` / `expect_logged_in()` / `expect_login_error(text)`

## 配置（`.env`）

| 变量 | 说明 | 默认 |
|---|---|---|
| `UI_BASE_URL` | 登录页地址 | 站点登录页 |
| `UI_ORIGIN` | 站点根地址 | `https://mall.deyunce.com` |
| `UI_BASIC_AUTH_USER/PASS` | nginx Basic Auth（必须，否则 401） | 空 |
| `UI_LOGIN_USER/PASS` | 商城业务账号（购物车用例必须） | 空 |
| `UI_CART_TEST_ACCOUNT` | 允许清理遗留测试商品的专用账号，留空保护已有商品 | 空 |
| `UI_CART_TOTAL_SELECTOR` | 可选的结算总金额定位器，必须唯一且包含货币符号，默认识别合计标签和金额 | 空 |
| `UI_VIDEO_MODE` | `always` / `retain-on-failure` / `off` | `always` |
| `UI_BROWSER_CHANNEL` | `chrome`/`msedge`/`bundled` | `chrome` |
| `UI_HEADLESS` | `0` 有头，`1` 无头 | `0` |
| `UI_ASSERT_TIMEOUT_MS` | 断言等待窗口 | `1000` |
| `UI_SLOW_MO_MS` | 每个操作延迟，0 为取消 | `0` |
| `UI_TIMEOUT_MS` / `UI_NAV_TIMEOUT_MS` | 操作 / 导航超时 | `10000` / `60000` |

Basic Auth 缺少任一项会跳过所有商城用例。只缺业务账号时，游客页面等无需登录的用例仍可运行。本地保留 pytest 的跳过行为。设置 `CI=true` 时，选中用例全部跳过会返回退出码 5，`--collect-only` 不受影响。凭证仅放本地 `.env` 或环境变量中，请勿提交。

## 离线回归

```bash
python -m pytest -o addopts= qa -q
```

在仓库根目录运行，需安装依赖和对应浏览器。使用离线 HTML 和模拟对象验证金额、角标、清车边界、取证和命令行，无需商城账号或 FFmpeg。用 `-o addopts=` 避免清理现有的 Allure 结果。默认的商城测试不会收集 `qa/`。

## 目录结构

```
ui-automation/
├── cli.py                 # 统一入口（run/report/clean/doctor）
├── conftest.py            # 全局夹具与证据收集钩子
├── core/evidence.py       # 截图、摘要和录屏
├── qa/                    # 离线框架回归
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

- **报告里看不到截图/录屏**：确认用例未跳过，检查 `UI_VIDEO_MODE`，登录准备失败时查看 Allure 的前置夹具附件。
- **全部用例被跳过**：`.env` 未配置 Basic Auth 或业务账号；用 `python cli.py doctor` 自查。
- **录屏报 ffmpeg 缺失**：执行 `python -m playwright install ffmpeg`，或设置 `UI_VIDEO_MODE=off`。
- **页面改版定位器失效**：跑 `python -m tools.probe_cart` 等探针，看 INPUTS/BUTTONS 段，回填对应 Page Object。
- **多用户并行**：当前购物车用例共用同一业务账号且靠 UI 清车，**不支持并行**（勿用 pytest-xdist）。

## 约定与限制

- 超时、连接重置、连接超时和网络切换最多重试 2 次。普通断言失败不重试。
- 断言 1 秒窗口是为了捕捉瞬时错误弹窗；慢环境可调大 `UI_ASSERT_TIMEOUT_MS`。
- `reports/` 为本地产物，不入 Git；历史趋势需 CI 单独归档。

"""全局配置：所有敏感信息从环境变量读取，不写入脚本。

.env 会在本模块导入时自动加载（只填充未设置的环境变量，不覆盖外部注入），
因此无论用 cli.py 还是直接 pytest，都无需手动 source .env。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv(path: str) -> None:
    """轻量读取 .env：跳过注释/空行，已存在的环境变量优先。"""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_dotenv(os.path.join(ROOT, ".env"))

ORIGIN = os.getenv("UI_ORIGIN", "https://mall.deyunce.com").rstrip("/")
BASE_URL = os.getenv("UI_BASE_URL", ORIGIN + "/pc/account/login").rstrip("/")

# 站点 nginx 层的 HTTP Basic Auth（访问登录页之前需要）
BASIC_AUTH_USER = os.getenv("UI_BASIC_AUTH_USER", "")
BASIC_AUTH_PASS = os.getenv("UI_BASIC_AUTH_PASS", "")

# 业务登录账号（用例里通过 config.settings 引用，不在脚本里硬编码）
LOGIN_USER = os.getenv("UI_LOGIN_USER", "")
LOGIN_PASS = os.getenv("UI_LOGIN_PASS", "")
HAS_BASIC_AUTH = bool(BASIC_AUTH_USER and BASIC_AUTH_PASS)
HAS_LOGIN = bool(LOGIN_USER and LOGIN_PASS)
# 非空且与业务账号一致时，允许清理上次运行遗留的测试商品。
CART_TEST_ACCOUNT = os.getenv("UI_CART_TEST_ACCOUNT", "")
CART_TOTAL_SELECTOR = os.getenv("UI_CART_TOTAL_SELECTOR", "").strip()

HEADLESS = os.getenv("UI_HEADLESS", "0") != "0"
# chrome / msedge / bundled
BROWSER_CHANNEL = os.getenv("UI_BROWSER_CHANNEL", "chrome")
VIEWPORT = {"width": 1440, "height": 900}
DEFAULT_TIMEOUT_MS = int(os.getenv("UI_TIMEOUT_MS", "10000"))
# 断言等待窗口：默认 1 秒。错误弹窗通常只显示 2-3 秒，
# 短超时能让断言快速失败并在弹窗仍在时立即截图。
ASSERT_TIMEOUT_MS = int(os.getenv("UI_ASSERT_TIMEOUT_MS", "1000"))
NAV_TIMEOUT_MS = int(os.getenv("UI_NAV_TIMEOUT_MS", "60000"))
# 模拟真人操作节奏：每个 Playwright 操作后注入的延迟（毫秒）。
# 0 表示不加延迟；正常用户点击建议 150-400ms。
SLOW_MO_MS = int(os.getenv("UI_SLOW_MO_MS", "0"))
VIDEO_MODE = os.getenv("UI_VIDEO_MODE", "always").strip().lower()
if VIDEO_MODE not in {"always", "retain-on-failure", "off"}:
    raise ValueError("UI_VIDEO_MODE 仅支持 always、retain-on-failure 或 off")

REPORTS_DIR = os.path.join(ROOT, "reports")
VIDEOS_DIR = os.path.join(REPORTS_DIR, "videos")
SCREENSHOT_DIR = os.path.join(REPORTS_DIR, "screenshots")
ALLURE_RESULTS_DIR = os.path.join(REPORTS_DIR, "allure-results")
ALLURE_REPORT_DIR = os.path.join(REPORTS_DIR, "allure-report")

for _d in (REPORTS_DIR, VIDEOS_DIR, SCREENSHOT_DIR):
    os.makedirs(_d, exist_ok=True)

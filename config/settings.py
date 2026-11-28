"""全局配置：所有敏感信息从环境变量读取，不写入脚本。"""
import os

BASE_URL = os.getenv("UI_BASE_URL", "https://mall.deyunce.com/pc/account/login").rstrip("/")
ORIGIN = os.getenv("UI_ORIGIN", "https://mall.deyunce.com")

# 站点 nginx 层的 HTTP Basic Auth（访问登录页之前需要）
BASIC_AUTH_USER = os.getenv("UI_BASIC_AUTH_USER", "")
BASIC_AUTH_PASS = os.getenv("UI_BASIC_AUTH_PASS", "")

# 业务登录账号（用例里通过 config.settings 引用，不在脚本里硬编码）
LOGIN_USER = os.getenv("UI_LOGIN_USER", "")
LOGIN_PASS = os.getenv("UI_LOGIN_PASS", "")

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
SLOW_MO_MS = int(os.getenv("UI_SLOW_MO_MS", "250"))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(ROOT, "reports")
VIDEOS_DIR = os.path.join(REPORTS_DIR, "videos")

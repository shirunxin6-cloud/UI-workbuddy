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
NAV_TIMEOUT_MS = int(os.getenv("UI_NAV_TIMEOUT_MS", "60000"))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(ROOT, "reports")

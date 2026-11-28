"""一次性探针：打开登录页，输出可定位元素信息并截图。"""
import json

from config.settings import BASE_URL
from tools.probe_common import close, dump, launch, shot


def main():
    pw, browser, context, page = launch()
    try:
        errors = []
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        resp = page.goto(BASE_URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        print("STATUS:", resp.status if resp else "None")
        dump(page, "LOGIN", buttons="button, [role=button], .el-button, .ant-btn")
        print("--- ERRORS ---")
        print(json.dumps(errors, ensure_ascii=False, indent=2))
        print("SCREENSHOT:", shot(page, "login_probe"))
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

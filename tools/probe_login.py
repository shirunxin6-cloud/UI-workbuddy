"""一次性探针：打开目标登录页，输出可定位元素信息并截图。"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE_URL = "https://mall.deyunce.com/pc/account/login"
REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


def main() -> None:
    channel = sys.argv[1] if len(sys.argv) > 1 else "chrome"
    with sync_playwright() as p:
        kwargs = dict(headless=True)
        if channel and channel != "bundled":
            kwargs["channel"] = channel
        browser = p.chromium.launch(**kwargs)
        ctx_kwargs = {
            "viewport": {"width": 1440, "height": 900},
            "ignore_https_errors": True,
        }
        basic_user = os.getenv("UI_BASIC_AUTH_USER", "")
        basic_pass = os.getenv("UI_BASIC_AUTH_PASS", "")
        if basic_user and basic_pass:
            ctx_kwargs["http_credentials"] = {
                "username": basic_user,
                "password": basic_pass,
            }
        ctx = browser.new_context(**ctx_kwargs)
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        try:
            resp = page.goto(BASE_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(2500)
            print("STATUS:", resp.status if resp else "None")
            print("TITLE:", page.title())
            print("URL:", page.url)
            print("--- INPUTS ---")
            inputs = page.locator("input").evaluate_all(
                """els => els.map(e => ({
                    outer: e.outerHTML.slice(0, 400),
                    type: e.type, name: e.name, id: e.id,
                    placeholder: e.placeholder, className: e.className,
                    ariaLabel: e.getAttribute('aria-label'),
                    visible: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length)
                }))"""
            )
            print(json.dumps(inputs, ensure_ascii=False, indent=2))
            print("--- BUTTONS ---")
            buttons = page.locator("button, [role=button], .el-button, .ant-btn").evaluate_all(
                """els => els.map(e => ({
                    outer: e.outerHTML.slice(0, 400),
                    text: (e.innerText || '').trim().slice(0, 120),
                    type: e.type || '', className: e.className,
                    visible: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length)
                }))"""
            )
            print(json.dumps(buttons, ensure_ascii=False, indent=2))
            print("--- LINKS/TEXT ---")
            print(page.locator("body").inner_text()[:3000])
            print("--- ERRORS ---")
            print(json.dumps(errors, ensure_ascii=False, indent=2))
            shot = os.path.join(REPORT_DIR, "login_probe.png")
            page.screenshot(path=shot, full_page=True)
            print("SCREENSHOT:", shot)
        finally:
            browser.close()


if __name__ == "__main__":
    main()

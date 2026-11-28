"""探查登录页两种登录方式切换后的 DOM，并尝试用环境变量里的账号登录。"""
import json
import os

from playwright.sync_api import sync_playwright

BASE_URL = os.getenv("UI_BASE_URL", "https://mall.deyunce.com/pc/account/login")
REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports")
os.makedirs(REPORT_DIR, exist_ok=True)


def dump(page, tag):
    print(f"--- {tag} INPUTS ---")
    print(json.dumps(page.locator("input").evaluate_all(
        """els => els.filter(e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length))
             .map(e => ({outer: e.outerHTML.slice(0,300), placeholder: e.placeholder, type: e.type}))"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} BUTTONS ---")
    print(json.dumps(page.locator("button").evaluate_all(
        """els => els.filter(e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length))
             .map(e => ({text: (e.innerText||'').trim(), outer: e.outerHTML.slice(0,300)}))"""
    ), ensure_ascii=False, indent=2))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False)
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            ignore_https_errors=True,
            http_credentials={
                "username": os.getenv("UI_BASIC_AUTH_USER", ""),
                "password": os.getenv("UI_BASIC_AUTH_PASS", ""),
            },
        )
        page = ctx.new_page()
        page.goto(BASE_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)

        tab = page.get_by_text("账号密码登录", exact=True)
        print("TAB COUNT:", tab.count())
        print("TAB HTML:", tab.first.evaluate("e => e.outerHTML.slice(0,500)") if tab.count() else "N/A")
        tab.first.click()
        page.wait_for_timeout(800)
        dump(page, "PASSWORD_TAB")
        page.screenshot(path=os.path.join(REPORT_DIR, "login_password_tab.png"), full_page=True)

        user = os.getenv("UI_LOGIN_USER", "")
        pwd = os.getenv("UI_LOGIN_PASS", "")
        if user and pwd:
            print("TRY LOGIN WITH:", user)
            page.get_by_placeholder("请输入账号/手机号码").fill(user)
            page.get_by_placeholder("请输入密码").fill(pwd)
            page.get_by_role("button", name="立即登录").click()
            page.wait_for_timeout(3000)
            print("AFTER LOGIN URL:", page.url)
            print("AFTER LOGIN TITLE:", page.title())
            print("BODY TEXT:", page.locator("body").inner_text()[:2000])
            page.screenshot(path=os.path.join(REPORT_DIR, "after_login.png"), full_page=True)
        else:
            print("NO BUSINESS LOGIN CREDENTIALS IN ENV")
        browser.close()


if __name__ == "__main__":
    main()

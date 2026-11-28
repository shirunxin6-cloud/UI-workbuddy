"""探查购物车删除确认弹窗。"""
import json

from playwright.sync_api import sync_playwright

from config.settings import BASIC_AUTH_PASS, BASIC_AUTH_USER, LOGIN_PASS, LOGIN_USER, ORIGIN
from pages.login_page import LoginPage


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False)
        ctx = browser.new_context(
            viewport={"width": 1440, "height": 900},
            ignore_https_errors=True,
            http_credentials={"username": BASIC_AUTH_USER, "password": BASIC_AUTH_PASS},
        )
        page = ctx.new_page()
        login = LoginPage(page)
        login.open()
        login.login(LOGIN_USER, LOGIN_PASS)
        login.expect_logged_in()
        page.locator('a[href="/pc/shop_cart"]').first.click()
        page.wait_for_timeout(1500)

        print("BODY BEFORE:", page.locator("body").inner_text()[:1200])
        print("CHECKBOX COUNT:", page.locator("input.el-checkbox__original").count())
        page.locator("input.el-checkbox__original").first.check()
        page.wait_for_timeout(500)
        print("BODY AFTER SELECT:", page.locator("body").inner_text()[:1200])
        page.get_by_text("删除选中商品", exact=True).click()
        page.wait_for_timeout(1200)
        print("--- DIALOG ---")
        print(page.locator("body").inner_text()[:1800])
        print(json.dumps(page.locator("button").evaluate_all(
            """els => els.map(e => ({text:(e.innerText||'').trim(), outer:e.outerHTML.slice(0,300)}))
                 .filter(x=>x.text)"""
        ), ensure_ascii=False, indent=2))
        browser.close()


if __name__ == "__main__":
    main()

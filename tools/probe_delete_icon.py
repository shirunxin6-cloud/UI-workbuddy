"""查找购物车行内删除图标的 DOM。"""
from playwright.sync_api import sync_playwright

from config.settings import BASIC_AUTH_PASS, BASIC_AUTH_USER, LOGIN_PASS, LOGIN_USER, ORIGIN
from pages.login_page import LoginPage


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False)
        ctx = browser.new_context(
            ignore_https_errors=True,
            http_credentials={"username": BASIC_AUTH_USER, "password": BASIC_AUTH_PASS},
        )
        page = ctx.new_page()
        login = LoginPage(page)
        login.open()
        login.login(LOGIN_USER, LOGIN_PASS)
        login.expect_logged_in()
        page.goto(ORIGIN + "/pc/shop_cart")
        page.wait_for_timeout(1200)
        print("ICONS:")
        print(page.locator("i, span, div").evaluate_all(
            """els => els.filter(e => /delete|remove|trash|icon/i.test(e.className||''))
                 .map(e => ({tag:e.tagName, cls:e.className, html:e.outerHTML.slice(0,400)})).slice(0,30)"""
        ))
        print("ALL SELECT ALL:")
        print(page.get_by_text("全选", exact=True).count())
        print(page.get_by_text("全选", exact=True).first.evaluate("e => e.parentElement.outerHTML.slice(0,800)"))
        browser.close()


if __name__ == "__main__":
    main()

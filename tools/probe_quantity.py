"""探查购物车数量为 1 时的加减控件状态。"""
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
        page.goto(ORIGIN + "/pc/shop_cart")
        page.wait_for_timeout(1200)
        if page.get_by_text("购物车是空的～").count() == 0:
            page.locator("input.el-checkbox__original").first.check()
            page.get_by_text("删除选中商品", exact=True).click()
            page.get_by_role("button", name="确定").last.click()
            page.wait_for_timeout(1200)
        page.goto(ORIGIN + "/pc/")
        page.get_by_text("dyc 测试商品 -铅笔111", exact=True).first.click()
        page.wait_for_timeout(1000)
        page.get_by_text("加入购物车", exact=True).click()
        page.wait_for_timeout(1000)
        page.goto(ORIGIN + "/pc/shop_cart")
        page.wait_for_timeout(1200)

        qty = page.locator("input.number-input")
        print("QTY VALUE:", qty.input_value())
        for label in ["-", "+"]:
            el = page.get_by_text(label, exact=True).first
            print(label, "HTML:", el.evaluate("e => e.parentElement.outerHTML.slice(0,800)"))
        print("BODY BEFORE:", page.locator("body").inner_text()[-600:])
        page.get_by_text("-", exact=True).first.click()
        page.wait_for_timeout(1000)
        print("QTY AFTER MINUS:", qty.input_value())
        print("BODY AFTER MINUS:", page.locator("body").inner_text()[-600:])
        browser.close()


if __name__ == "__main__":
    main()

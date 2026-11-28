"""探查购物车复选框原生状态与切换效果。"""
from playwright.sync_api import sync_playwright

from config.settings import BASIC_AUTH_PASS, BASIC_AUTH_USER, LOGIN_PASS, LOGIN_USER, ORIGIN
from pages.cart_page import CartPage
from pages.login_page import LoginPage


def show(page, tag):
    boxes = page.locator("input.el-checkbox__original")
    states = [boxes.nth(i).is_checked() for i in range(boxes.count())]
    text = page.locator("body").inner_text()
    selected = [line.strip() for line in text.splitlines() if "已选" in line]
    print(tag, "checkboxes=", states, "selected=", selected)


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
        cart = CartPage(page)
        cart.clear()
        cart.add_product()
        cart.open()
        show(page, "INITIAL")
        boxes = page.locator("input.el-checkbox__original")
        print("COUNT", boxes.count())
        page.locator("label.el-checkbox").filter(has_text="全选").first.locator("span.el-checkbox__inner").click()
        page.wait_for_timeout(800)
        show(page, "AFTER UNCHECK FIRST")
        page.locator("label.el-checkbox").filter(has_text="全选").first.locator("span.el-checkbox__inner").click()
        page.wait_for_timeout(800)
        show(page, "AFTER CHECK FIRST")
        page.locator("label.el-checkbox").nth(1).locator("span.el-checkbox__inner").click()
        page.wait_for_timeout(800)
        show(page, "AFTER UNCHECK SECOND")
        print("SELECT ALL CLASS:", page.locator("label.el-checkbox").filter(has_text="全选").first.get_attribute("class"))
        browser.close()


if __name__ == "__main__":
    main()

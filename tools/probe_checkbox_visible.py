"""精准验证勾选后可见的已选数量与提示。"""
from playwright.sync_api import sync_playwright

from config.settings import BASIC_AUTH_PASS, BASIC_AUTH_USER, LOGIN_PASS, LOGIN_USER
from pages.cart_page import CartPage
from pages.login_page import LoginPage


def visible_selected(page, tag):
    els = page.get_by_text("已选", exact=False)
    out = []
    for i in range(els.count()):
        el = els.nth(i)
        if el.is_visible():
            out.append((el.inner_text(), el.evaluate("e => e.outerHTML.slice(0,300)")))
    print(tag, "VISIBLE SELECTED:", out)
    print(tag, "VISIBLE TOASTS:", [
        t for t in page.locator(".el-message, .el-message-box, .el-notification").all_inner_texts()
    ])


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
        visible_selected(page, "INITIAL")
        page.locator("label.el-checkbox").nth(1).locator("span.el-checkbox__inner").click()
        page.wait_for_timeout(1500)
        visible_selected(page, "AFTER ROW UNCHECK")
        browser.close()


if __name__ == "__main__":
    main()

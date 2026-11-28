"""探查商品详情页与加入购物车流程。"""
import json
import os

from playwright.sync_api import sync_playwright

from config.settings import (
    BASIC_AUTH_PASS,
    BASIC_AUTH_USER,
    LOGIN_PASS,
    LOGIN_USER,
    ORIGIN,
    REPORTS_DIR,
)
from pages.login_page import LoginPage


def dump(page, tag):
    print(f"--- {tag} URL/TITLE ---", page.url, page.title())
    print(f"--- {tag} INPUTS ---")
    print(json.dumps(page.locator("input").evaluate_all(
        """els => els.map(e => ({outer:e.outerHTML.slice(0,260), type:e.type,
             placeholder:e.placeholder,
             visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}))
             .filter(x=>x.visible)"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} BUTTONS ---")
    print(json.dumps(page.locator("button, .el-button, a.btn").evaluate_all(
        """els => els.map(e => ({text:(e.innerText||'').trim().slice(0,80),
             outer:e.outerHTML.slice(0,300),
             visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}))
             .filter(x=>x.visible && x.text)"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} BODY ---")
    print(page.locator("body").inner_text()[:4000])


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

        product = page.get_by_text("dyc 测试商品 -铅笔111", exact=True)
        print("PRODUCT COUNT:", product.count())
        product.first.click()
        page.wait_for_timeout(2000)
        dump(page, "PRODUCT")
        page.screenshot(path=os.path.join(REPORTS_DIR, "product_page.png"), full_page=True)

        add = page.get_by_text("加入购物车", exact=True)
        print("ADD BUTTON COUNT:", add.count())
        if add.count():
            print("ADD HTML:", add.first.evaluate("e => e.outerHTML.slice(0,500)"))
            add.first.click()
            page.wait_for_timeout(2000)
            dump(page, "AFTER_ADD")
            page.screenshot(path=os.path.join(REPORTS_DIR, "after_add.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()

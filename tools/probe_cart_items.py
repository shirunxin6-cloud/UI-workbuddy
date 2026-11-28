"""加购一件商品后探查购物车列表 DOM。"""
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

        page.get_by_text("dyc 测试商品 -铅笔111", exact=True).first.click()
        page.wait_for_timeout(1200)
        page.get_by_text("加入购物车", exact=True).click()
        page.wait_for_timeout(1200)
        page.locator('a[href="/pc/shop_cart"]').first.click()
        page.wait_for_timeout(1800)

        print("URL:", page.url)
        print("--- INPUTS ---")
        print(json.dumps(page.locator("input").evaluate_all(
            """els => els.map(e => ({outer:e.outerHTML.slice(0,320), type:e.type,
                 cls:e.className,
                 visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}))"""
        ), ensure_ascii=False, indent=2))
        print("--- BUTTONS/DIV ACTIONS ---")
        print(json.dumps(page.locator("button, .el-button, div, span").evaluate_all(
            """els => els.filter(e => {
                 const t=(e.innerText||'').trim();
                 return /^(去结算|删除选中商品|全选|\\+|-|🗑|删除)$/.test(t) && e.children.length===0;
               }).map(e => ({tag:e.tagName, text:(e.innerText||'').trim(), outer:e.outerHTML.slice(0,400)})).slice(0,40)"""
        ), ensure_ascii=False, indent=2))
        print("--- BODY ---")
        print(page.locator("body").inner_text()[:5000])
        page.screenshot(path=os.path.join(REPORTS_DIR, "cart_with_item.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()

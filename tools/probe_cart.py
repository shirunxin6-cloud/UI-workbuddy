"""探查购物车页面 DOM：登录后进入购物车，输出可定位元素。"""
import json
import os

from playwright.sync_api import sync_playwright

from config.settings import (
    BASIC_AUTH_PASS,
    BASIC_AUTH_USER,
    LOGIN_PASS,
    LOGIN_USER,
    REPORTS_DIR,
)
from pages.login_page import LoginPage

BASE_URL = os.getenv("UI_BASE_URL", "https://mall.deyunce.com/pc/account/login")


def dump(page, tag):
    print(f"--- {tag} URL/TITLE ---", page.url, page.title())
    print(f"--- {tag} LINKS ---")
    print(json.dumps(page.locator("a").evaluate_all(
        """els => els.filter(e => (e.innerText||'').trim())
             .map(e => ({text:(e.innerText||'').trim().slice(0,60), href:e.getAttribute('href')}))
             .filter(x => /购物车|cart/i.test(x.text + ' ' + (x.href||'')))"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} INPUTS ---")
    print(json.dumps(page.locator("input").evaluate_all(
        """els => els.map(e => ({outer:e.outerHTML.slice(0,300), type:e.type,
             placeholder:e.placeholder, cls:e.className,
             visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}))"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} BUTTONS ---")
    print(json.dumps(page.locator("button, .el-button").evaluate_all(
        """els => els.map(e => ({text:(e.innerText||'').trim().slice(0,80),
             outer:e.outerHTML.slice(0,300),
             visible:!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length)}))
             .filter(x=>x.visible)"""
    ), ensure_ascii=False, indent=2))
    print(f"--- {tag} BODY ---")
    print(page.locator("body").inner_text()[:5000])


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
        dump(page, "HOME")
        page.screenshot(path=os.path.join(REPORTS_DIR, "cart_home.png"), full_page=True)

        cart = page.get_by_text("购物车", exact=True)
        print("CART TEXT COUNT:", cart.count())
        if cart.count():
            cart.first.click()
            page.wait_for_timeout(2000)
            dump(page, "CART")
            page.screenshot(path=os.path.join(REPORTS_DIR, "cart_page.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()

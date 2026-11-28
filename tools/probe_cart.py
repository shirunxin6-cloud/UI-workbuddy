"""探查购物车页面 DOM：登录后进入购物车，输出可定位元素。"""
from config.settings import ORIGIN
from pages.cart_page import CART_URL
from tools.probe_common import close, dump, launch, logged_in_page, shot


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        dump(page, "HOME")
        shot(page, "cart_home")
        page.goto(CART_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        dump(page, "CART")
        shot(page, "cart_page")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

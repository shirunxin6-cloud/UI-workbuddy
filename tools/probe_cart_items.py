"""探查含商品的购物车行内控件结构。"""
from config.settings import ORIGIN
from pages.cart_page import HOME_URL, PRODUCT_NAME
from tools.probe_common import close, dump, launch, logged_in_page, shot


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        page.goto(HOME_URL, wait_until="domcontentloaded")
        page.get_by_text(PRODUCT_NAME, exact=True).first.click()
        page.get_by_text("加入购物车", exact=True).click()
        page.locator('a[href="/pc/shop_cart"]').first.click()
        page.wait_for_timeout(1200)
        dump(page, "CART_WITH_ITEM", buttons="button, .el-button, div, span")
        shot(page, "cart_with_item")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

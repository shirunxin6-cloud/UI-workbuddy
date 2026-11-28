"""探查购物车数量加减控件与状态。"""
from config.settings import ORIGIN
from pages.cart_page import HOME_URL, PRODUCT_NAME
from tools.probe_common import close, launch, logged_in_page


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        # 确保购物车有商品
        page.goto(ORIGIN + "/pc/shop_cart", wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        if page.get_by_text("购物车是空的～").count():
            page.goto(HOME_URL, wait_until="domcontentloaded")
            page.get_by_text(PRODUCT_NAME, exact=True).first.click()
            page.get_by_text("加入购物车", exact=True).click()
        page.goto(ORIGIN + "/pc/shop_cart", wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        qty = page.locator("input.number-input")
        print("QTY VALUE:", qty.input_value())
        for label in ("-", "+"):
            el = page.get_by_text(label, exact=True).first
            print(label, "HTML:", el.evaluate("e => e.parentElement.outerHTML.slice(0, 800)"))
        print("BODY BEFORE:", page.locator("body").inner_text()[-600:])
        page.get_by_text("-", exact=True).first.click()
        page.wait_for_timeout(800)
        print("QTY AFTER MINUS:", qty.input_value())
        print("BODY AFTER MINUS:", page.locator("body").inner_text()[-600:])
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

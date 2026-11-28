"""探查商品详情页与加购按钮。"""
from pages.cart_page import HOME_URL, PRODUCT_NAME
from tools.probe_common import close, dump, launch, logged_in_page, shot


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        page.goto(HOME_URL, wait_until="domcontentloaded")
        product = page.get_by_text(PRODUCT_NAME, exact=True)
        print("PRODUCT COUNT:", product.count())
        product.first.click()
        page.wait_for_timeout(1500)
        dump(page, "PRODUCT", buttons="button, .el-button, a.btn")
        shot(page, "product_page")
        add = page.get_by_text("加入购物车", exact=True)
        print("ADD BUTTON COUNT:", add.count())
        if add.count():
            print("ADD HTML:", add.first.evaluate("e => e.outerHTML.slice(0, 500)"))
            add.click()
            page.wait_for_timeout(1200)
            dump(page, "AFTER_ADD", buttons="button, .el-button, a.btn")
            shot(page, "after_add")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

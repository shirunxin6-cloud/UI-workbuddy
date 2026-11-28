"""探查勾选后"已选数量"与可见 toast 文本。"""
from pages.cart_page import CartPage
from tools.probe_common import close, launch, logged_in_page


def visible_selected(page, tag):
    out = [t.strip() for t in page.get_by_text("已选", exact=False).all_inner_texts() if t.strip()]
    print(tag, "VISIBLE SELECTED:", out)
    print(tag, "VISIBLE TOASTS:", [
        t for t in page.locator(".el-message, .el-message-box, .el-notification").all_inner_texts()
    ])


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        cart = CartPage(page)
        cart.clear()
        cart.add_product()
        cart.open()
        visible_selected(page, "INITIAL")
        cart.toggle_item_checkbox()
        page.wait_for_timeout(1200)
        visible_selected(page, "AFTER UNCHECK ITEM")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

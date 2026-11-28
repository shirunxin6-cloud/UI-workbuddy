"""探查复选框原生状态与切换效果。"""
from pages.cart_page import CartPage
from tools.probe_common import close, launch, logged_in_page


def show(page, tag):
    boxes = page.locator("input.el-checkbox__original")
    states = [boxes.nth(i).is_checked() for i in range(boxes.count())]
    selected = [l.strip() for l in page.locator("body").inner_text().splitlines() if "已选" in l]
    print(tag, "checkboxes=", states, "selected=", selected)


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        cart = CartPage(page)
        cart.clear()
        cart.add_product()
        cart.open()
        show(page, "INITIAL")
        cart.toggle_select_all()
        page.wait_for_timeout(800)
        show(page, "AFTER UNCHECK ALL")
        cart.toggle_select_all()
        page.wait_for_timeout(800)
        show(page, "AFTER CHECK ALL")
        cart.toggle_item_checkbox()
        page.wait_for_timeout(800)
        show(page, "AFTER UNCHECK ITEM")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

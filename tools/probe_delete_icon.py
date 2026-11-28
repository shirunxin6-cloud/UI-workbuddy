"""探查购物车行内删除图标与全选元素。"""
from pages.cart_page import CART_URL
from tools.probe_common import close, launch, logged_in_page


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        page.goto(CART_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        print("ICONS:")
        print(page.locator("i, span, div").evaluate_all(
            "els => els.filter(e => /delete|trash|删除/i.test(e.className||''))"
            ".map(e => e.outerHTML.slice(0, 300)).slice(0, 20)"
        ))
        print("ALL SELECT ALL:", page.get_by_text("全选", exact=True).count())
        print(page.get_by_text("全选", exact=True).first.evaluate(
            "e => e.parentElement.outerHTML.slice(0, 800)"
        ))
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

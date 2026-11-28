"""探查"删除选中商品"确认弹窗的元素。"""
import json

from pages.cart_page import CART_URL
from tools.probe_common import launch, logged_in_page, close


def main():
    pw, browser, context, page = launch()
    try:
        logged_in_page(page)
        page.goto(CART_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
        print("BODY BEFORE:", page.locator("body").inner_text()[:1200])
        page.locator("input.el-checkbox__original").first.check()
        page.get_by_text("删除选中商品", exact=True).click()
        print("--- DIALOG ---")
        print(page.locator("body").inner_text()[:1800])
        print(json.dumps(page.locator("button").evaluate_all(
            "els => els.map(e => ({text:(e.innerText||'').trim(), outer:e.outerHTML.slice(0,300)}))"
        ), ensure_ascii=False, indent=2))
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

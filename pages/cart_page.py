"""购物车 Page Object（基于真实商城 DOM 校准）。"""
from playwright.sync_api import Page, expect

from config.settings import DEFAULT_TIMEOUT_MS, ORIGIN

CART_URL = ORIGIN + "/pc/shop_cart"
HOME_URL = ORIGIN + "/pc/"
PRODUCT_NAME = "dyc 测试商品 -铅笔111"


class CartPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.empty_tip = page.get_by_text("购物车是空的～")
        self.select_all = (
            page.locator("label.el-checkbox").filter(has_text="全选").first
            .locator("span.el-checkbox__inner")
        )
        self.item_checkbox = (
            page.locator("label.el-checkbox").nth(1)
            .locator("span.el-checkbox__inner")
        )
        self.qty_input = page.locator("input.number-input").first
        self.minus = page.locator("div.minus").first
        self.plus = page.locator("div.plus").first
        self.delete_row = page.locator(".delete-btn").first
        self.delete_selected = page.get_by_text("删除选中商品", exact=True)
        self.checkout = page.get_by_text("去结算", exact=True)

    def open(self) -> None:
        self.page.goto(CART_URL, wait_until="domcontentloaded")
        self.page.wait_for_timeout(600)

    def clear(self) -> None:
        """清空购物车，保证每条用例从空车开始。"""
        self.open()
        for _ in range(20):
            if self.empty_tip.count() and self.empty_tip.is_visible():
                return
            self.delete_row.click()
            self.page.locator(".el-popconfirm button.el-button--primary").last.click()
            self.page.wait_for_timeout(500)
        raise AssertionError("清空购物车失败")

    def add_product(self, name: str = PRODUCT_NAME) -> None:
        """从首页进入商品详情并加入购物车。"""
        self.page.goto(HOME_URL, wait_until="domcontentloaded")
        self.page.get_by_text(name, exact=True).first.click()
        self.page.wait_for_timeout(800)
        self.page.get_by_text("加入购物车", exact=True).click()
        expect(self.page.locator("body")).to_contain_text("加入成功")

    def cart_link_text(self) -> str:
        return self.page.locator('a[href="/pc/shop_cart"]').first.inner_text()

    def expect_empty(self) -> None:
        expect(self.empty_tip).to_be_visible()

    def expect_qty(self, value: int) -> None:
        expect(self.qty_input).to_have_value(str(value))

    def expect_total(self, value: str) -> None:
        expect(self.page.locator("body")).to_contain_text(f"¥{value}")

    def selected_count_text(self) -> str:
        text = self.page.locator("body").inner_text()
        for line in text.splitlines():
            if "已选" in line:
                return line.strip()
        return ""

"""购物车 Page Object（基于真实商城 DOM 校准）。

只暴露业务语义方法，DOM 定位器集中在此，用例不直接操作裸 locator。
"""
from playwright.sync_api import Page, expect

from config.settings import ORIGIN

CART_URL = ORIGIN + "/pc/shop_cart"
HOME_URL = ORIGIN + "/pc/"
PRODUCT_NAME = "dyc 测试商品 -铅笔111"
CART_LINK = 'a[href="/pc/shop_cart"]'
POP_CONFIRM_OK = ".el-popconfirm button.el-button--primary"


class CartPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.empty_tip = page.get_by_text("购物车是空的～")
        self._select_all = (
            page.locator("label.el-checkbox").filter(has_text="全选").first
            .locator("span.el-checkbox__inner")
        )
        self._item_checkbox = (
            page.locator("label.el-checkbox").nth(1)
            .locator("span.el-checkbox__inner")
        )
        self._qty_input = page.locator("input.number-input").first
        self._minus = page.locator("div.minus").first
        self._plus = page.locator("div.plus").first
        self._delete_row = page.locator(".delete-btn").first

    # ---------- 导航与准备 ----------
    def open(self) -> None:
        self.page.goto(CART_URL, wait_until="domcontentloaded")
        expect(self.page.locator("body")).to_be_visible()

    def clear(self) -> None:
        """清空购物车，保证每条用例从空车开始。"""
        self.open()
        for _ in range(20):
            if self.empty_tip.is_visible():
                return
            self._delete_row.click()
            self.delete_selected_confirm()
            self.page.wait_for_timeout(300)
        raise AssertionError(f"清空购物车失败，仍有 {self._delete_row.count()} 行")

    def add_product(self, name: str = PRODUCT_NAME) -> None:
        """从首页进入商品详情并加入购物车。"""
        self.page.goto(HOME_URL, wait_until="domcontentloaded")
        self.page.get_by_text(name, exact=True).first.click()
        expect(self.page.get_by_text("加入购物车", exact=True)).to_be_visible()
        self.page.get_by_text("加入购物车", exact=True).click()
        expect(self.page.locator("body")).to_contain_text("加入成功")

    def add_and_open(self, name: str = PRODUCT_NAME) -> None:
        """常用前置：加购一件商品并进入购物车。"""
        self.add_product(name)
        self.open()
        self.expect_qty(1)

    # ---------- 操作 ----------
    def increase_qty(self) -> None:
        self._plus.click()

    def decrease_qty(self) -> None:
        self._minus.click()

    def toggle_select_all(self) -> None:
        self._select_all.click()

    def toggle_item_checkbox(self) -> None:
        self._item_checkbox.click()

    def delete_selected_confirm(self) -> None:
        """确认删除弹窗的主按钮。"""
        self.page.locator(POP_CONFIRM_OK).last.click()

    def cancel_delete(self) -> None:
        """取消删除弹窗。"""
        self.page.get_by_role("button", name="取消").last.click()

    def delete_row_item(self) -> None:
        self._delete_row.click()

    # ---------- 断言 ----------
    def expect_empty(self) -> None:
        expect(self.empty_tip).to_be_visible()

    def expect_qty(self, value: int) -> None:
        expect(self._qty_input).to_have_value(str(value))

    def expect_total(self, value: str) -> None:
        expect(self.page.locator("body")).to_contain_text(f"¥{value}")

    def expect_badge(self, value: int = 1) -> None:
        expect(self.page.locator(CART_LINK).first).to_contain_text(str(value))

    def expect_selected_count(self, value: int) -> None:
        expect(self.page.get_by_text(f"已选 ({value})", exact=True)).to_be_visible()

    def expect_select_all_unchecked(self) -> None:
        css_class = self._select_all.locator("xpath=ancestor::label").get_attribute("class") or ""
        assert "is-checked" not in css_class, "全选仍处于勾选状态"

    def expect_columns(self, *columns: str) -> None:
        body = self.page.locator("body")
        for column in columns:
            expect(body).to_contain_text(column)

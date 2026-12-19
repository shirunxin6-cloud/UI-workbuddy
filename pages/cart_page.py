"""购物车 Page Object（基于真实商城 DOM 校准）。

只暴露业务语义方法，DOM 定位器集中在此，用例不直接操作裸 locator。
"""
import re
from decimal import Decimal

from playwright.sync_api import Page, expect

from config.settings import (
    CART_TEST_ACCOUNT,
    CART_TOTAL_SELECTOR,
    DEFAULT_TIMEOUT_MS,
    LOGIN_USER,
    ORIGIN,
)

CART_URL = ORIGIN + "/pc/shop_cart"
HOME_URL = ORIGIN + "/pc/"
PRODUCT_NAME = "dyc 测试商品 -铅笔111"
CART_LINK = 'a[href="/pc/shop_cart"]'
POP_CONFIRM_OK = ".el-popconfirm button.el-button--primary:visible"
MAX_CLEANUP_ROWS = 20
_TOTAL_LABEL = r"(?:合计(?:金额)?|总计|总价|应付金额)\s*[:：]?\s*"
_TOTAL_TEXT = re.compile(rf"^\s*{_TOTAL_LABEL}[¥￥]\s*[\d.]+\s*$")


def _amount_pattern(value: str) -> re.Pattern:
    """兼容 ¥3、¥3.0 和 ¥3.00，禁止把 3 当作 30 或 3.01 的前缀。"""
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValueError(f"无效金额 {value!r}")
    yuan, cents = format(amount, ".2f").split(".")
    fraction = r"(?:\.0{1,2})?" if cents == "00" else rf"\.{cents}"
    if cents != "00" and cents.endswith("0"):
        fraction += "?"
    return re.compile(rf"^\s*(?:{_TOTAL_LABEL})?[¥￥]\s*{yuan}{fraction}\s*$")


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
        self._delete_buttons = page.locator(".delete-btn:visible")
        # 仅在同一行内同时找到数量控件、商品名和删除按钮时，才允许删除。
        rows = self._delete_buttons.locator(
            "xpath=ancestor::*[.//input[contains(@class, 'number-input')]][1]"
            "[not(self::body or self::html) and count(.//*[contains(@class, 'delete-btn')])=1]"
        )
        self._product = page.get_by_text(PRODUCT_NAME, exact=True).filter(visible=True)
        self._test_buttons = rows.filter(has=self._product).locator(".delete-btn:visible")
        self._total = (
            page.locator(CART_TOTAL_SELECTOR) if CART_TOTAL_SELECTOR
            else page.get_by_text(_TOTAL_TEXT).filter(visible=True)
        )
        self._started_empty = False
        self._added = False

    # ---------- 导航与准备 ----------
    def open(self) -> None:
        self.page.goto(CART_URL, wait_until="domcontentloaded")
        ready = self.empty_tip.filter(visible=True).or_(self._delete_buttons)
        expect(ready.first).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)

    def clear(self) -> None:
        """只允许指定的测试账号清理遗留测试商品，默认要求空车。"""
        self.open()
        if self._delete_buttons.count():
            if not CART_TEST_ACCOUNT or CART_TEST_ACCOUNT != LOGIN_USER:
                raise AssertionError(
                    "购物车中已有商品，已停止清理。请使用空车，或为专用账号配置 UI_CART_TEST_ACCOUNT"
                )
            self._remove_test_rows(MAX_CLEANUP_ROWS)
        self.expect_empty()
        self._started_empty = True

    def cleanup_added_product(self) -> None:
        """仅回收本用例从空车加入的指定商品。出现额外商品时保留现场。"""
        if self._started_empty and self._added:
            self.open()
            self._remove_test_rows(1)
            self._added = False

    def _remove_test_rows(self, limit: int) -> None:
        count = self._delete_buttons.count()
        if count > limit:
            raise AssertionError(f"购物车有 {count} 行，超过清理上限 {limit}，未删除")
        for remaining in range(count, 0, -1):
            if self._delete_buttons.count() != remaining or self._test_buttons.count() != remaining:
                raise AssertionError("购物车出现无关商品或无法识别商品行，已停止清理")
            self._test_buttons.first.click()
            self.delete_selected_confirm()
            expect(self._delete_buttons).to_have_count(remaining - 1, timeout=DEFAULT_TIMEOUT_MS)
        expect(self.empty_tip).to_be_visible(timeout=DEFAULT_TIMEOUT_MS)

    def add_product(self, name: str = PRODUCT_NAME) -> None:
        """从首页进入商品详情并加入购物车。"""
        self.page.goto(HOME_URL, wait_until="domcontentloaded")
        self.page.get_by_text(name, exact=True).first.click()
        expect(self.page.get_by_text("加入购物车", exact=True)).to_be_visible()
        self.page.get_by_text("加入购物车", exact=True).click()
        expect(self.page.locator("body")).to_contain_text("加入成功")
        self._added = name == PRODUCT_NAME

    def add_and_open(self, name: str = PRODUCT_NAME) -> None:
        """常用前置：加购一件商品并进入购物车。"""
        self.add_product(name)
        self.open()
        self.expect_product(name)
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
        self.page.locator(POP_CONFIRM_OK).click()

    def cancel_delete(self) -> None:
        """取消删除弹窗。"""
        self.page.locator(".el-popconfirm:visible").get_by_role("button", name="取消").click()

    def delete_row_item(self) -> None:
        expect(self._delete_buttons).to_have_count(1)
        self._test_buttons.click()

    # ---------- 断言 ----------
    def expect_empty(self) -> None:
        expect(self.empty_tip).to_be_visible()

    def expect_product(self, name: str = PRODUCT_NAME) -> None:
        expect(self.page.get_by_text(name, exact=True)).to_be_visible()

    def expect_shopping_button(self) -> None:
        expect(self.page.get_by_role("button", name="去逛逛～")).to_be_visible()

    def expect_qty(self, value: int) -> None:
        expect(self._qty_input).to_have_value(str(value))

    def expect_total(self, value: str) -> None:
        expect(self._total).to_have_text(_amount_pattern(value))

    def expect_badge(self, value: int = 1) -> None:
        badge = self.page.locator(CART_LINK).filter(visible=True).first
        expect(badge).to_have_text(re.compile(rf"^\D*{value}\D*$"))

    def expect_selected_count(self, value: int) -> None:
        expect(self.page.get_by_text(f"已选 ({value})", exact=True)).to_be_visible()

    def expect_select_all_unchecked(self) -> None:
        label = self._select_all.locator("xpath=ancestor::label")
        expect(label.locator("input[type=checkbox]")).not_to_be_checked()

    def expect_columns(self, *columns: str) -> None:
        body = self.page.locator("body")
        for column in columns:
            expect(body).to_contain_text(column)

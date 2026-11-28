"""购物车模块 UI 自动化用例（源自 购物车模块用例.xmind）。"""
import re

import allure
import pytest
from playwright.sync_api import expect

from config.settings import LOGIN_PASS, LOGIN_USER, ORIGIN, NAV_TIMEOUT_MS
from pages.cart_page import CART_URL, PRODUCT_NAME, CartPage

needs_login = pytest.mark.skipif(
    not (LOGIN_USER and LOGIN_PASS),
    reason="未配置商城业务登录账号，跳过该用例",
)


@pytest.fixture
def cart(page) -> CartPage:
    """复用会话登录态，只清空购物车，保证每条用例从空车开始。"""
    if not (LOGIN_USER and LOGIN_PASS):
        pytest.skip("未配置商城业务登录账号")
    cart = CartPage(page)
    cart.clear()
    return cart


@pytest.fixture
def cart_with_item(cart: CartPage) -> CartPage:
    """常用前置：空车 → 加购一件 → 进入购物车且数量为 1。"""
    with allure.step("前置：加购一件商品并进入购物车"):
        cart.add_and_open()
    return cart


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_001 添加已上架有库存商品到购物车成功")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.smoke
@pytest.mark.cart
@needs_login
def test_add_product_to_cart(cart: CartPage) -> None:
    with allure.step("从首页进入商品详情并加购"):
        cart.add_product()
    with allure.step("校验购物车角标显示 1"):
        cart.expect_badge(1)
    with allure.step("进入购物车校验商品与数量"):
        cart.open()
        expect(cart.page.get_by_text(PRODUCT_NAME, exact=True)).to_be_visible()
        cart.expect_qty(1)


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_002 修改购物车商品数量成功")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
@pytest.mark.cart
@needs_login
def test_change_quantity(cart_with_item: CartPage) -> None:
    with allure.step("点击【+】数量 +1 并校验总价"):
        cart_with_item.increase_qty()
        cart_with_item.expect_qty(2)
        cart_with_item.expect_total("6")


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_003 删除购物车商品，点击确认删除成功")
@allure.severity(allure.severity_level.CRITICAL)
@pytest.mark.smoke
@pytest.mark.cart
@needs_login
def test_delete_product_confirm(cart_with_item: CartPage) -> None:
    with allure.step("点击行内删除图标后取消，商品保留"):
        cart_with_item.delete_row_item()
        cart_with_item.cancel_delete()
        cart_with_item.expect_qty(1)
    with allure.step("再次点击删除并确认，购物车为空"):
        cart_with_item.delete_row_item()
        cart_with_item.delete_selected_confirm()
        cart_with_item.expect_empty()


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_004 购物车列表显示所有商品信息")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.smoke
@pytest.mark.cart
@needs_login
def test_cart_list_shows_info(cart_with_item: CartPage) -> None:
    with allure.step("校验商品名称、单价、数量、合计、操作列"):
        cart_with_item.expect_columns(PRODUCT_NAME, "单价", "数量", "合计", "操作", "¥3.00")


@allure.feature("购物车")
@allure.story("功能-修改数量")
@allure.title("TC_CART_FUNC_001 商品数量为 1 时【-】不可再减少")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.cart
@needs_login
def test_minus_at_one(cart_with_item: CartPage) -> None:
    with allure.step("点击【-】后数量仍为 1"):
        cart_with_item.decrease_qty()
        cart_with_item.expect_qty(1)


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_002 全选与取消全选更新已选数量和总价")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.cart
@needs_login
def test_select_all_toggle(cart_with_item: CartPage) -> None:
    with allure.step("取消全选，已选数量为 0"):
        cart_with_item.toggle_select_all()
        cart_with_item.expect_selected_count(0)
    with allure.step("再次全选，已选数量为 1 且总价为 ¥3"):
        cart_with_item.toggle_select_all()
        cart_with_item.expect_selected_count(1)
        cart_with_item.expect_total("3")


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_003 取消商品勾选时全选被取消")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.cart
@needs_login
def test_uncheck_item_unchecks_all(cart_with_item: CartPage) -> None:
    with allure.step("取消唯一商品的勾选"):
        cart_with_item.toggle_item_checkbox()
        cart_with_item.expect_selected_count(0)
        cart_with_item.expect_select_all_unchecked()


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_004 购物车为空时展示提示")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.cart
@needs_login
def test_empty_cart_tip(cart: CartPage) -> None:
    with allure.step("清空购物车后校验空车提示"):
        cart.expect_empty()
        expect(cart.page.get_by_role("button", name="去逛逛～")).to_be_visible()


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_005 未登录访问购物车跳转登录页")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.cart
def test_unlogged_visit_cart_redirects_login(guest_page) -> None:
    with allure.step("不登录直接访问购物车地址"):
        guest_page.goto(CART_URL, wait_until="domcontentloaded")
    with allure.step("校验跳转到登录页"):
        expect(guest_page).to_have_url(
            re.compile(re.escape(ORIGIN) + r"/pc/account/login"), timeout=NAV_TIMEOUT_MS
        )

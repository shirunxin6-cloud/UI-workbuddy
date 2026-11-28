"""购物车模块 UI 自动化用例（源自 购物车模块用例.xmind）。"""
import allure
import pytest
from playwright.sync_api import expect

from config.settings import LOGIN_PASS, LOGIN_USER, ORIGIN
from pages.cart_page import CART_URL, PRODUCT_NAME, CartPage
from pages.login_page import LoginPage

pytestmark = pytest.mark.skipif(
    not (LOGIN_USER and LOGIN_PASS),
    reason="未配置商城业务登录账号，跳过购物车用例",
)


@pytest.fixture
def cart(page) -> CartPage:
    """登录并清空购物车，保证每条用例从空车开始。"""
    login = LoginPage(page)
    login.open()
    login.login(LOGIN_USER, LOGIN_PASS)
    login.expect_logged_in()
    cart = CartPage(page)
    cart.clear()
    return cart


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_001 添加已上架有库存商品到购物车成功")
@allure.severity(allure.severity_level.BLOCKER)
def test_add_product_to_cart(cart: CartPage) -> None:
    with allure.step("从首页进入商品详情并加购"):
        cart.add_product()
    with allure.step("校验购物车角标为 1"):
        assert "1" in cart.cart_link_text(), cart.cart_link_text()
    with allure.step("进入购物车校验商品与数量"):
        cart.open()
        expect(cart.page.get_by_text(PRODUCT_NAME, exact=True)).to_be_visible()
        cart.expect_qty(1)


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_002 修改购物车商品数量成功")
@allure.severity(allure.severity_level.CRITICAL)
def test_change_quantity(cart: CartPage) -> None:
    with allure.step("加购一件商品"):
        cart.add_product()
        cart.open()
        cart.expect_qty(1)
    with allure.step("点击【+】数量 +1"):
        cart.plus.click()
        cart.expect_qty(2)
    with allure.step("校验商品总价更新为 ¥6"):
        cart.expect_total("6")


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_003 删除购物车商品，点击确认删除成功")
@allure.severity(allure.severity_level.CRITICAL)
def test_delete_product_confirm(cart: CartPage) -> None:
    with allure.step("加购一件商品"):
        cart.add_product()
        cart.open()
    with allure.step("点击行内删除图标后取消，商品保留"):
        cart.delete_row.click()
        cart.page.get_by_role("button", name="取消").last.click()
        cart.expect_qty(1)
    with allure.step("再次点击删除并确认，购物车为空"):
        cart.delete_row.click()
        cart.page.locator(".el-popconfirm button.el-button--primary").last.click()
        cart.expect_empty()


@allure.feature("购物车")
@allure.story("冒烟")
@allure.title("TC_CART_SMOKE_004 购物车列表显示所有商品信息")
@allure.severity(allure.severity_level.NORMAL)
def test_cart_list_shows_info(cart: CartPage) -> None:
    with allure.step("加购一件商品并进入购物车"):
        cart.add_product()
        cart.open()
    with allure.step("校验商品名称、单价、数量、合计、操作列"):
        body = cart.page.locator("body")
        expect(body).to_contain_text(PRODUCT_NAME)
        expect(body).to_contain_text("单价")
        expect(body).to_contain_text("数量")
        expect(body).to_contain_text("合计")
        expect(body).to_contain_text("操作")
        expect(body).to_contain_text("¥3.00")


@allure.feature("购物车")
@allure.story("功能-修改数量")
@allure.title("TC_CART_FUNC_001 商品数量为 1 时【-】不可再减少")
@allure.severity(allure.severity_level.NORMAL)
def test_minus_at_one(cart: CartPage) -> None:
    with allure.step("加购一件商品，数量为 1"):
        cart.add_product()
        cart.open()
        cart.expect_qty(1)
    with allure.step("点击【-】后数量仍为 1"):
        cart.minus.click()
        cart.expect_qty(1)


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_002 全选与取消全选更新已选数量和总价")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.xfail(strict=True, reason="站点缺陷：切换全选触发“参数错误”，已选数量不更新")
def test_select_all_toggle(cart: CartPage) -> None:
    with allure.step("加购一件商品并进入购物车"):
        cart.add_product()
        cart.open()
    with allure.step("取消全选，已选数量为 0"):
        cart.select_all.click()
        expect(cart.page.get_by_text("已选 (0)", exact=True)).to_be_visible()
    with allure.step("再次全选，已选数量为 1 且总价为 ¥3"):
        cart.select_all.click()
        expect(cart.page.get_by_text("已选 (1)", exact=True)).to_be_visible()
        cart.expect_total("3")


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_003 取消商品勾选时全选被取消")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.xfail(strict=True, reason="站点缺陷：取消勾选触发“参数错误”，已选数量与全选状态不更新")
def test_uncheck_item_unchecks_all(cart: CartPage) -> None:
    with allure.step("加购一件商品并进入购物车"):
        cart.add_product()
        cart.open()
    with allure.step("取消唯一商品的勾选"):
        cart.item_checkbox.click()
        expect(cart.page.get_by_text("已选 (0)", exact=True)).to_be_visible()
        assert "is-checked" not in (
            cart.select_all.locator("xpath=ancestor::label").get_attribute("class") or ""
        )


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_004 购物车为空时展示提示")
@allure.severity(allure.severity_level.NORMAL)
def test_empty_cart_tip(cart: CartPage) -> None:
    with allure.step("清空购物车后校验空车提示"):
        cart.expect_empty()
        expect(cart.page.get_by_role("button", name="去逛逛～")).to_be_visible()


@allure.feature("购物车")
@allure.story("功能-列表")
@allure.title("TC_CART_FUNC_005 未登录访问购物车跳转登录页")
@allure.severity(allure.severity_level.NORMAL)
def test_unlogged_visit_cart_redirects_login(page) -> None:
    with allure.step("不登录直接访问购物车地址"):
        page.goto(CART_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1200)
    with allure.step("校验跳转到登录页"):
        expect(page).to_have_url(
            __import__("re").compile(r"/pc/account/login"), timeout=10000
        )

"""商城用例的访问条件与共享数据准备。离线框架测试不依赖这些凭据。"""
from collections.abc import Iterator

import allure
import pytest

from config.settings import HAS_BASIC_AUTH, HAS_LOGIN
from pages.cart_page import CartPage


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    # 在创建浏览器前检查，游客访问也需要站点 Basic Auth。
    fixtures = set(item.fixturenames)
    needs_login = "auth_context" in fixtures or item.get_closest_marker("needs_login")
    if not HAS_BASIC_AUTH and (needs_login or "guest_context" in fixtures):
        pytest.skip("未完整配置 UI_BASIC_AUTH_USER 和 UI_BASIC_AUTH_PASS")
    if needs_login and not HAS_LOGIN:
        pytest.skip("未完整配置 UI_LOGIN_USER 和 UI_LOGIN_PASS")


@pytest.fixture
def cart(page) -> Iterator[CartPage]:
    cart = CartPage(page)
    with allure.step("前置：检查购物车初始状态"):
        cart.clear()
    yield cart
    cart.cleanup_added_product()


@pytest.fixture
def cart_with_item(cart: CartPage) -> CartPage:
    with allure.step("前置：加购一件商品并进入购物车"):
        cart.add_and_open()
    return cart

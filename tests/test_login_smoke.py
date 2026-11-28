"""登录页冒烟用例（真实站点，Basic Auth 由环境注入，Allure 报告）。"""
import allure
import pytest
from playwright.sync_api import expect

from config.settings import BASIC_AUTH_USER, LOGIN_PASS, LOGIN_USER
from pages.login_page import LoginPage

pytestmark = pytest.mark.skipif(
    not BASIC_AUTH_USER,
    reason="未配置站点 Basic Auth，跳过真实站点用例",
)


@allure.feature("购物中心-登录")
@allure.story("登录页加载")
@allure.title("TC_LOGIN_000 登录页可正常打开")
@allure.severity(allure.severity_level.CRITICAL)
def test_login_page_loads(guest_page) -> None:
    with allure.step("打开登录页"):
        login = LoginPage(guest_page)
        resp = login.open()
    with allure.step("校验 HTTP 200 与页面标题"):
        assert resp is not None and resp.status == 200, (
            f"期望 200，实际 {resp.status if resp else 'None'}"
        )
        expect(guest_page).to_have_title("【德云测】购物中心")
    with allure.step("校验两种登录方式 Tab 可见"):
        expect(login.tab_sms).to_be_visible()
        expect(login.tab_password).to_be_visible()


@allure.feature("购物中心-登录")
@allure.story("登录方式切换")
@allure.title("TC_LOGIN_001 切换到账号密码登录后表单可见")
@allure.severity(allure.severity_level.NORMAL)
def test_switch_to_password_tab(guest_page) -> None:
    with allure.step("打开登录页并确认默认验证码登录"):
        login = LoginPage(guest_page)
        login.open()
        expect(login.phone_input).to_be_visible()
        expect(login.sms_code_input).to_be_visible()
    with allure.step("切换到账号密码登录 Tab"):
        login.switch_to_password_tab()
    with allure.step("校验账号、密码输入框和登录按钮可见"):
        expect(login.username_input).to_be_visible()
        expect(login.password_input).to_be_visible()
        expect(login.login_button).to_be_visible()


@allure.feature("购物中心-登录")
@allure.story("账号密码登录")
@allure.title("TC_LOGIN_002 正确账号密码登录成功")
@allure.severity(allure.severity_level.BLOCKER)
@pytest.mark.skipif(
    not (LOGIN_USER and LOGIN_PASS),
    reason="未提供业务登录账号密码，跳过登录成功用例",
)
def test_login_with_valid_credentials(guest_page) -> None:
    with allure.step("打开登录页"):
        login = LoginPage(guest_page)
        login.open()
    with allure.step("切换到账号密码登录并填写账号密码"):
        login.switch_to_password_tab()
        login.username_input.fill(LOGIN_USER)
        login.password_input.fill(LOGIN_PASS)
    with allure.step("点击立即登录"):
        login.login_button.click()
    with allure.step("校验跳转到商城首页且用户区域可见"):
        login.expect_logged_in()

"""登录页 Page Object（已根据真实 DOM 校准）。

站点访问层：nginx HTTP Basic Auth（由 conftest 注入 context）。
业务页面：默认“验证码登录”，需切到“账号密码登录”Tab。
"""
import re
from contextlib import contextmanager

from playwright.sync_api import Error, Page, expect

from config.settings import BASE_URL, DEFAULT_TIMEOUT_MS, NAV_TIMEOUT_MS, ORIGIN, LOGIN_PASS


@contextmanager
def _login_diagnostics(password: str):
    """在异常离开登录步骤前去掉可能含有表单值的快照和密码填充记录。"""
    try:
        yield
    except (AssertionError, Error) as error:
        message = str(error).partition("Aria snapshot:")[0].rstrip()
        if password:
            message = message.replace(password, "***")
        if message == str(error):
            raise
        raise type(error)(message) from None


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.tab_sms = page.get_by_text("验证码登录", exact=True)
        self.tab_password = page.get_by_text("账号密码登录", exact=True)
        self.phone_input = page.get_by_placeholder("请输入手机号码")
        self.sms_code_input = page.get_by_placeholder("短信验证码")
        self.sms_button = page.get_by_role("button", name="获取验证码")
        self.username_input = page.get_by_placeholder("请输入账号/手机号码")
        self.password_input = page.get_by_placeholder("请输入密码")
        self.login_button = page.get_by_role("button", name="立即登录")
        self.remember_checkbox = page.locator("input[type=checkbox]")

    def open(self):
        resp = self.page.goto(
            BASE_URL, wait_until="domcontentloaded", timeout=NAV_TIMEOUT_MS
        )
        expect(self.page).not_to_have_title("401 Authorization Required")
        return resp

    def switch_to_password_tab(self) -> None:
        self.tab_password.click()
        expect(self.username_input).to_be_visible()
        expect(self.password_input).to_be_visible()

    def login(self, username: str, password: str) -> None:
        self.switch_to_password_tab()
        with _login_diagnostics(password):
            self.username_input.fill(username)
            self.password_input.fill(password)
            self.login_button.click()

    def expect_login_error(self, text: str = "密码错误") -> None:
        expect(self.page.locator("body")).to_contain_text(text)

    def expect_logged_in(self) -> None:
        with _login_diagnostics(LOGIN_PASS):
            expect(self.page).to_have_url(
                re.compile(r"^" + re.escape(ORIGIN) + r"/pc/?(?:[?#].*)?$"),
                timeout=DEFAULT_TIMEOUT_MS,
            )
            expect(self.page.locator("body")).to_contain_text("优惠券")

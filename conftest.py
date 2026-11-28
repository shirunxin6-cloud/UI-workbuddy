"""pytest 全局夹具：浏览器、上下文、页面，以及 Allure 截图附件。"""
import os
import re

import allure
import pytest
from playwright.sync_api import expect, sync_playwright

from config.settings import (
    BASIC_AUTH_PASS,
    BASIC_AUTH_USER,
    BROWSER_CHANNEL,
    DEFAULT_TIMEOUT_MS,
    HEADLESS,
    REPORTS_DIR,
    VIEWPORT,
)

os.makedirs(REPORTS_DIR, exist_ok=True)
SCREENSHOT_DIR = os.path.join(REPORTS_DIR, "screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
expect.set_options(timeout=DEFAULT_TIMEOUT_MS)


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """用例失败时把当前页面截图落盘，便于人工查看（重试也会各留一张）。"""
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    page = item.funcargs.get("page")
    if page is None:
        return
    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", item.name)
    shot_path = os.path.join(SCREENSHOT_DIR, f"{safe_name}.png")
    try:
        page.screenshot(path=shot_path, full_page=True)
    except Exception:
        pass


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(pw):
    kwargs = {"headless": HEADLESS}
    if BROWSER_CHANNEL and BROWSER_CHANNEL != "bundled":
        kwargs["channel"] = BROWSER_CHANNEL
    browser = pw.chromium.launch(**kwargs)
    yield browser
    browser.close()


@pytest.fixture
def context(browser):
    kwargs = {"viewport": VIEWPORT, "ignore_https_errors": True}
    if BASIC_AUTH_USER and BASIC_AUTH_PASS:
        kwargs["http_credentials"] = {
            "username": BASIC_AUTH_USER,
            "password": BASIC_AUTH_PASS,
        }
    ctx = browser.new_context(**kwargs)
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    ctx.set_default_navigation_timeout(60000)
    yield ctx
    ctx.close()


@pytest.fixture
def page(context, request):
    page = context.new_page()
    yield page
    try:
        allure.attach(
            page.screenshot(full_page=True),
            name="用例结束页面截图",
            attachment_type=allure.attachment_type.PNG,
        )
        allure.attach(
            f"URL: {page.url}\nTitle: {page.title()}",
            name="页面状态",
            attachment_type=allure.attachment_type.TEXT,
        )
    except Exception:
        pass
    page.close()

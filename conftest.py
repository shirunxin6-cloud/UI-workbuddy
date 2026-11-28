"""pytest 全局夹具：浏览器、上下文、页面，以及 Allure 截图附件。"""
import os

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
expect.set_options(timeout=DEFAULT_TIMEOUT_MS)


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
def page(context):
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

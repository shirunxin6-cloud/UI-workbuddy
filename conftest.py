"""pytest 全局夹具：单浏览器 + 单登录态复用；断言 1 秒超时；失败截图与操作录屏。"""
import os
import re

import allure
import pytest
from playwright.sync_api import expect, sync_playwright

from config.settings import (
    ASSERT_TIMEOUT_MS,
    BASIC_AUTH_PASS,
    BASIC_AUTH_USER,
    BROWSER_CHANNEL,
    DEFAULT_TIMEOUT_MS,
    HEADLESS,
    LOGIN_PASS,
    LOGIN_USER,
    REPORTS_DIR,
    SLOW_MO_MS,
    VIDEOS_DIR,
    VIEWPORT,
)
from pages.login_page import LoginPage

os.makedirs(REPORTS_DIR, exist_ok=True)
os.makedirs(VIDEOS_DIR, exist_ok=True)
SCREENSHOT_DIR = os.path.join(REPORTS_DIR, "screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# 断言只等 1 秒：错误弹窗通常只显示 2-3 秒，短超时能让断言快速失败，
# 从而在弹窗仍在时立即截图。
expect.set_options(timeout=ASSERT_TIMEOUT_MS)


def _safe_name(item) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", item.name)


def _brief_failure(call) -> str:
    """把冗长的断言堆栈提炼成 3 行以内、能直接看懂的中文原因。"""
    if call.excinfo is None or call.excinfo.value is None:
        return "用例执行异常"
    exc = call.excinfo.value
    msg = str(exc)
    first = msg.splitlines()[0].strip() if msg.splitlines() else "断言失败"

    # 归类常见断言失败
    rules = [
        ("expected to be visible", "预期元素可见，实际未出现"),
        ("expected to have text", "页面文本与预期不一致"),
        ("expected to contain text", "页面未包含预期文本"),
        ("expected to have value", "输入框的值与预期不一致"),
        ("expected to have URL", "页面跳转地址与预期不一致"),
        ("expected to have title", "页面标题与预期不一致"),
        ("AssertionError", "断言未通过"),
        ("TimeoutError", "操作超时"),
    ]
    reason = next((zh for en, zh in rules if en in first), first[:60])

    # 提取实际值（Playwright 会把真实内容写在 Actual value / Received 行）
    actual = ""
    for line in msg.splitlines():
        if "Actual value:" in line or "Received:" in line:
            actual = line.split(":", 1)[-1].strip()[:60]
            break

    parts = [f"失败原因：{reason}"]
    if actual:
        parts.append(f"实际：{actual}")
    # 页面上的错误弹窗是最有价值的线索，单独拎出来
    for popup in ("参数错误", "密码错误", "验证码错误", "系统繁忙", "操作失败"):
        if popup in msg:
            parts.append(f"页面弹窗：{popup}")
            break
    return "\n".join(parts)


@pytest.hookimpl(trylast=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """断言失败时：截图落盘 + 附简洁中文原因 + 精简报告 traceback。"""
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    brief = _brief_failure(call)
    # 把 Allure 报告里的长堆栈替换成简洁原因
    report.longrepr = brief
    # Allure 的 message 取自 call.excinfo.exconly()，给本次失败的 excinfo
    # 实例打补丁，让报告里也只显示简洁原因（不影响异常类本身）。
    if call.excinfo is not None:
        try:
            call.excinfo.exconly = lambda *a, **k: brief
        except Exception:
            pass
    try:
        allure.attach(brief, name="失败原因（简洁版）", attachment_type=allure.attachment_type.TEXT)
    except Exception:
        pass
    page = item.funcargs.get("page") or item.funcargs.get("guest_page")
    if page is None:
        return
    try:
        page.screenshot(path=os.path.join(SCREENSHOT_DIR, f"{_safe_name(item)}.png"), full_page=True)
    except Exception:
        pass


@pytest.fixture(scope="session")
def pw():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(pw):
    """整个会话只启动一个浏览器。"""
    kwargs = {"headless": HEADLESS, "slow_mo": SLOW_MO_MS}
    if BROWSER_CHANNEL and BROWSER_CHANNEL != "bundled":
        kwargs["channel"] = BROWSER_CHANNEL
    browser = pw.chromium.launch(**kwargs)
    yield browser
    browser.close()


def _context_kwargs() -> dict:
    kwargs = {
        "viewport": VIEWPORT,
        "ignore_https_errors": True,
        # 每个 page 自动生成独立 webm 视频
        "record_video_dir": VIDEOS_DIR,
        "record_video_size": VIEWPORT,
    }
    if BASIC_AUTH_USER and BASIC_AUTH_PASS:
        kwargs["http_credentials"] = {
            "username": BASIC_AUTH_USER,
            "password": BASIC_AUTH_PASS,
        }
    return kwargs


@pytest.fixture(scope="session")
def auth_state(browser):
    """会话内只登录一次，导出登录态给后续所有用例复用。"""
    if not (LOGIN_USER and LOGIN_PASS):
        return None
    ctx = browser.new_context(**_context_kwargs())
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    ctx.set_default_navigation_timeout(60000)
    page = ctx.new_page()
    try:
        login = LoginPage(page)
        login.open()
        login.login(LOGIN_USER, LOGIN_PASS)
        login.expect_logged_in()
        return ctx.storage_state()
    finally:
        page.close()
        ctx.close()


@pytest.fixture(scope="session")
def auth_context(browser, auth_state):
    """已登录的会话级上下文，所有需要登录的用例共享。"""
    kwargs = _context_kwargs()
    kwargs["storage_state"] = auth_state
    ctx = browser.new_context(**kwargs)
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    ctx.set_default_navigation_timeout(60000)
    yield ctx
    ctx.close()


@pytest.fixture(scope="session")
def guest_context(browser):
    """未登录的会话级上下文，供登录相关/未登录跳转用例共享。"""
    ctx = browser.new_context(**_context_kwargs())
    ctx.set_default_timeout(DEFAULT_TIMEOUT_MS)
    ctx.set_default_navigation_timeout(60000)
    yield ctx
    ctx.close()


def _serve_page(context, request):
    """每条用例仅新建 page；结束后附加截图、URL/Title 与操作录屏。"""
    page = context.new_page()
    video = page.video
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
    if video is not None:
        try:
            saved = os.path.join(VIDEOS_DIR, f"{_safe_name(request.node)}.webm")
            video.save_as(saved)
            with open(saved, "rb") as fh:
                allure.attach(
                    fh.read(),
                    name="操作录屏",
                    attachment_type=allure.attachment_type.WEBM,
                )
        except Exception:
            pass


@pytest.fixture
def page(auth_context, request):
    """共享登录态的页面：购物车等已登录用例使用。"""
    yield from _serve_page(auth_context, request)


@pytest.fixture
def guest_page(guest_context, request):
    """未登录页面：登录相关与未登录跳转用例使用。"""
    yield from _serve_page(guest_context, request)

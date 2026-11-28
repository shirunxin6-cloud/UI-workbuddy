"""pytest 全局夹具：单浏览器 + 单登录态复用；断言 1 秒超时；失败截图与操作录屏。

设计要点：
- 浏览器和登录态全会话复用，每条用例只新建 page，兼顾速度与隔离。
- 断言短超时 + 失败瞬间截图，用于捕捉只显示几秒的错误弹窗。
- 证据（截图/录屏/弹窗文本）在 makereport 钩子内 attach，确保关联到 Allure 用例。
"""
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
    NAV_TIMEOUT_MS,
    SCREENSHOT_DIR,
    SLOW_MO_MS,
    VIDEOS_DIR,
    VIEWPORT,
)
from pages.login_page import LoginPage

# 断言只等 1 秒：错误弹窗通常只显示 2-3 秒，短超时能让断言快速失败，
# 从而在弹窗仍在时立即截图。
expect.set_options(timeout=ASSERT_TIMEOUT_MS)

# 常见断言失败 → 中文原因（顺序敏感，先匹配具体项）
_FAIL_RULES = [
    ("page url expected to be", "页面跳转地址与预期不一致"),
    ("expected to be visible", "预期元素可见，实际未出现"),
    ("expected to have text", "页面文本与预期不一致"),
    ("expected to contain text", "页面未包含预期文本"),
    ("expected to have value", "输入框的值与预期不一致"),
    ("expected to have url", "页面跳转地址与预期不一致"),
    ("expected to have title", "页面标题与预期不一致"),
    ("assertionerror", "断言未通过"),
    ("timeouterror", "操作超时"),
]
# 页面可见弹窗选择器（Element UI / 通用通知）
_POPUP_SELECTORS = ".el-message, .el-notification, .el-message-box, [role=alert]"


def _safe_name(item) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", item.name)


def _page_of(item):
    """从用例参数里取当前 page（兼容已登录/未登录两种 fixture）。"""
    return item.funcargs.get("page") or item.funcargs.get("guest_page")


def _visible_popup(page) -> str:
    """失败瞬间从页面真实 DOM 读取可见弹窗，避免从异常文本猜测造成误报。"""
    if page is None:
        return ""
    try:
        for text in page.locator(_POPUP_SELECTORS).all_inner_texts():
            if text.strip():
                return text.strip().replace("\n", " ")[:80]
    except Exception:
        pass
    return ""


def _brief_failure(call, popup: str = "") -> str:
    """把冗长的断言堆栈提炼成 3 行以内、能直接看懂的中文原因。"""
    if call.excinfo is None or call.excinfo.value is None:
        return "用例执行异常"
    msg = str(call.excinfo.value)
    lines = msg.splitlines()
    first = lines[0].strip() if lines else "断言失败"
    reason = next((zh for en, zh in _FAIL_RULES if en in first.lower()), first[:60])

    actual = ""
    for line in lines:
        if "Actual value:" in line or "Received:" in line:
            actual = line.split(":", 1)[-1].strip()[:60]
            break
    if actual.lower() in ("none", ""):
        actual = ""

    parts = [f"失败原因：{reason}"]
    if actual:
        parts.append(f"实际：{actual}")
    if popup:
        parts.append(f"页面弹窗：{popup}")
    return "\n".join(parts)


@pytest.hookimpl(trylast=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """收集证据并在钩子内 attach（Allure 在钩子后写结果，此处 attach 才会关联）。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        page = _page_of(item)
        if report.failed:
            popup = _visible_popup(page)
            brief = _brief_failure(call, popup)
            report.longrepr = brief
            if call.excinfo is not None:
                try:
                    call.excinfo.exconly = lambda *a, **k: brief
                except Exception:
                    pass
            try:
                allure.attach(brief, name="失败原因", attachment_type=allure.attachment_type.TEXT)
            except Exception:
                pass
            if page is not None:
                try:
                    shot = page.screenshot(full_page=True)
                    allure.attach(shot, name="失败现场截图", attachment_type=allure.attachment_type.PNG)
                    page.screenshot(
                        path=os.path.join(SCREENSHOT_DIR, f"{_safe_name(item)}.png"), full_page=True
                    )
                except Exception:
                    pass
        elif page is not None:
            # 成功用例也留一张结束截图，便于核对最终状态
            try:
                allure.attach(
                    page.screenshot(full_page=True),
                    name="用例结束截图",
                    attachment_type=allure.attachment_type.PNG,
                )
                allure.attach(
                    f"URL: {page.url}\nTitle: {page.title()}",
                    name="页面状态",
                    attachment_type=allure.attachment_type.TEXT,
                )
            except Exception:
                pass
    elif report.when == "teardown":
        # 视频在 page 关闭后已保存，此时 attach 才会进入用例结果
        video_path = getattr(item, "_ui_video_path", None)
        if video_path and os.path.isfile(video_path):
            try:
                allure.attach.file(
                    video_path, name="操作录屏", attachment_type=allure.attachment_type.WEBM
                )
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


def _build_context(browser, record_video: bool = True):
    """统一构建 context：Basic Auth、录屏、超时集中配置，避免重复样板。"""
    kwargs = {
        "viewport": VIEWPORT,
        "ignore_https_errors": True,
    }
    if record_video:
        kwargs["record_video_dir"] = VIDEOS_DIR
        kwargs["record_video_size"] = VIEWPORT
    if BASIC_AUTH_USER and BASIC_AUTH_PASS:
        kwargs["http_credentials"] = {"username": BASIC_AUTH_USER, "password": BASIC_AUTH_PASS}
    context = browser.new_context(**kwargs)
    context.set_default_timeout(DEFAULT_TIMEOUT_MS)
    context.set_default_navigation_timeout(NAV_TIMEOUT_MS)
    return context


@pytest.fixture(scope="session")
def auth_context(browser):
    """已登录的会话级 context：只在会话内登录一次并直接复用该 context 的登录态。"""
    context = _build_context(browser)
    if LOGIN_USER and LOGIN_PASS:
        page = context.new_page()
        try:
            login = LoginPage(page)
            login.open()
            login.login(LOGIN_USER, LOGIN_PASS)
            login.expect_logged_in()
        finally:
            page.close()
    yield context
    context.close()


@pytest.fixture(scope="session")
def guest_context(browser):
    """未登录的会话级上下文，供登录页相关用例共享。"""
    context = _build_context(browser)
    yield context
    context.close()


def _serve_page(context, request, reset_cookies: bool = False):
    """每条用例仅新建 page；结束时保存录屏到稳定路径，由 hook attach 到报告。"""
    page = context.new_page()
    video = page.video
    item = request.node
    yield page
    page.close()
    if reset_cookies:
        # 登录用例会写入 cookie，清理后避免污染后续"未登录"用例
        try:
            context.clear_cookies()
        except Exception:
            pass
    if video is not None:
        try:
            saved = os.path.join(VIDEOS_DIR, f"{_safe_name(item)}.webm")
            video.save_as(saved)
            original = video.path()
            if original and os.path.abspath(original) != os.path.abspath(saved) and os.path.isfile(original):
                os.remove(original)
            item._ui_video_path = saved
        except Exception:
            pass


@pytest.fixture
def page(auth_context, request):
    """共享登录态的页面：购物车等已登录用例使用。"""
    yield from _serve_page(auth_context, request)


@pytest.fixture
def guest_page(guest_context, request):
    """未登录页面：登录相关与未登录跳转用例使用；结束清理 cookie 防污染。"""
    yield from _serve_page(guest_context, request, reset_cookies=True)

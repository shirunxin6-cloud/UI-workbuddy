"""pytest 夹具与失败取证。浏览器和业务登录态会话复用，游客上下文逐例隔离。"""
import os
import re
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect, sync_playwright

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
    SLOW_MO_MS,
    VIDEO_MODE,
    VIDEOS_DIR,
    VIEWPORT,
)
from core.evidence import capture_failure, capture_success, publish_video, save_video
from pages.login_page import LoginPage

expect.set_options(timeout=ASSERT_TIMEOUT_MS)

_FAILED = pytest.StashKey[bool]()
_VIDEOS = pytest.StashKey[list[Path]]()
_PAGE = pytest.StashKey[Page]()
_EXECUTED = pytest.StashKey[bool]()


def _safe_name(item) -> str:
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", item.name)[:80]
    return f"{name}_run{getattr(item, 'execution_count', 1)}_{uuid4().hex[:8]}"


@pytest.hookimpl(trylast=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """保留 pytest 原生错误和回溯。仅在当前轮测试结束后决定是否保留视频。"""
    report = (yield).get_result()
    if report.when == "call" and not report.skipped:
        item.session.stash[_EXECUTED] = True
    if report.when == "setup":
        # pytest-rerunfailures 会复用同一个 item。
        item.stash[_FAILED] = False
        item.stash[_VIDEOS] = []
    if report.failed:
        item.stash[_FAILED] = True
    if report.when == "teardown":
        keep = VIDEO_MODE == "always" or item.stash[_FAILED]
        for path in item.stash[_VIDEOS]:
            publish_video(path, keep)
        return

    page = item.stash.get(_PAGE, None)
    if page is not None:
        if report.failed:
            error = call.excinfo.value if call.excinfo else report.longrepr
            capture_failure(page, error, _safe_name(item))
        elif report.when == "call" and report.passed:
            capture_success(page)


def pytest_sessionfinish(session, exitstatus):
    """CI 中选中的测试全部跳过时，避免误报成功。收集和本地调试不受影响。"""
    if (os.getenv("CI", "").lower() in {"1", "true", "yes"}
            and exitstatus == pytest.ExitCode.OK and session.testscollected
            and not session.config.option.collectonly and not session.stash.get(_EXECUTED, False)):
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        if reporter:
            reporter.write_line("CI 未执行任何测试，请检查跳过原因与环境配置。", red=True)
        session.exitstatus = pytest.ExitCode.NO_TESTS_COLLECTED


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
    with closing(pw.chromium.launch(**kwargs)) as browser:
        yield browser


def _build_context(browser):
    """统一构建 context，集中配置 Basic Auth、录屏与超时。"""
    kwargs = {"viewport": VIEWPORT, "ignore_https_errors": True}
    if VIDEO_MODE != "off":
        kwargs["record_video_dir"] = VIDEOS_DIR
        kwargs["record_video_size"] = VIEWPORT
    if BASIC_AUTH_USER and BASIC_AUTH_PASS:
        kwargs["http_credentials"] = {"username": BASIC_AUTH_USER, "password": BASIC_AUTH_PASS}
    context = browser.new_context(**kwargs)
    context.set_default_timeout(DEFAULT_TIMEOUT_MS)
    context.set_default_navigation_timeout(NAV_TIMEOUT_MS)
    return context


def _login(context):
    """此时 page 夹具尚不存在，失败时直接将证据挂到 Allure 登录前置。"""
    page = context.new_page()
    video = page.video
    failure = None
    try:
        login = LoginPage(page)
        login.open()
        login.login(LOGIN_USER, LOGIN_PASS)
        login.expect_logged_in()
    except Exception as error:
        failure = f"login_{uuid4().hex[:8]}"
        capture_failure(page, error, failure)
        raise
    finally:
        page.close()
        publish_video(save_video(video, failure), keep=True)


@pytest.fixture(scope="session")
def auth_context(browser):
    """登录成功后复用该 context；登录异常时也会关闭它。"""
    with closing(_build_context(browser)) as context:
        if LOGIN_USER and LOGIN_PASS:
            _login(context)
        yield context


@pytest.fixture
def guest_context(browser):
    """独立上下文隔离 cookie、localStorage 和其他站点数据。"""
    with closing(_build_context(browser)) as context:
        yield context


def _serve_page(context, request):
    page = context.new_page()
    video = page.video
    item = request.node
    # 嵌套夹具（如 cart_with_item）初始化失败时，pytest 可能还没填充 item.funcargs。
    item.stash[_PAGE] = page
    try:
        yield page
    finally:
        if item.stash.get(_PAGE, None) is page:
            del item.stash[_PAGE]
        page.close()
        if video is not None:
            path = save_video(video, _safe_name(item))
            if path:
                item.stash[_VIDEOS].append(path)


@pytest.fixture
def page(auth_context, request):
    """共享登录态的页面。"""
    yield from _serve_page(auth_context, request)


@pytest.fixture
def guest_page(guest_context, request):
    """仅本条用例使用的未登录页面。"""
    yield from _serve_page(guest_context, request)

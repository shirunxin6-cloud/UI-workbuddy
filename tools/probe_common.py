"""探针公共工具：统一的浏览器启动、登录、DOM dump 与截图。

各 probe_*.py 只保留自己的特有探测逻辑，样板代码集中在这里。
"""
import json
import os

from playwright.sync_api import sync_playwright

from config.settings import (
    BASIC_AUTH_PASS,
    BASIC_AUTH_USER,
    BROWSER_CHANNEL,
    HEADLESS,
    LOGIN_PASS,
    LOGIN_USER,
    REPORTS_DIR,
    VIEWPORT,
)

# DOM 元素通用摘要脚本：输出 outerHTML、文本、类型与可见性
_JS_INPUTS = """els => els.map(e => ({
    outer: e.outerHTML.slice(0, 400), type: e.type, name: e.name, id: e.id,
    placeholder: e.placeholder, className: e.className,
    visible: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length)
}))"""
_JS_BUTTONS = """els => els.map(e => ({
    outer: e.outerHTML.slice(0, 400), text: (e.innerText || '').trim().slice(0, 120),
    type: e.type || '', className: e.className,
    visible: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length)
}))"""


def build_context(browser):
    """按全局配置构建 context（Basic Auth + 视口），与正式框架口径一致。"""
    kwargs = {"viewport": VIEWPORT, "ignore_https_errors": True}
    if BASIC_AUTH_USER and BASIC_AUTH_PASS:
        kwargs["http_credentials"] = {"username": BASIC_AUTH_USER, "password": BASIC_AUTH_PASS}
    return browser.new_context(**kwargs)


def launch():
    """启动浏览器并返回 (playwright, browser, context, page)。调用方负责 close。"""
    pw = sync_playwright().start()
    kwargs = {"headless": HEADLESS}
    if BROWSER_CHANNEL and BROWSER_CHANNEL != "bundled":
        kwargs["channel"] = BROWSER_CHANNEL
    browser = pw.chromium.launch(**kwargs)
    context = build_context(browser)
    return pw, browser, context, context.new_page()


def close(pw, browser):
    browser.close()
    pw.stop()


def logged_in_page(page) -> None:
    """用全局账号登录并校验登录态。"""
    from pages.login_page import LoginPage

    login = LoginPage(page)
    login.open()
    login.login(LOGIN_USER, LOGIN_PASS)
    login.expect_logged_in()


def dump(page, tag: str, body_limit: int = 4000, buttons: str = "button, .el-button") -> None:
    """打印页面 input/button/body 摘要，用于定位器探查。"""
    print(f"--- {tag} URL/TITLE ---", page.url, page.title())
    print(f"--- {tag} INPUTS ---")
    print(json.dumps(page.locator("input").evaluate_all(_JS_INPUTS), ensure_ascii=False, indent=2))
    print(f"--- {tag} BUTTONS ---")
    print(json.dumps(page.locator(buttons).evaluate_all(_JS_BUTTONS), ensure_ascii=False, indent=2))
    print(f"--- {tag} BODY ---")
    print(page.locator("body").inner_text()[:body_limit])


def shot(page, name: str) -> str:
    """截图到 reports 目录，返回路径。"""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    path = os.path.join(REPORTS_DIR, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    return path

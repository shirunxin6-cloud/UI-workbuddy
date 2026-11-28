"""探查登录页 Tab 切换与账号密码登录结果。"""
import os

from config.settings import BASE_URL, LOGIN_PASS, LOGIN_USER
from tools.probe_common import close, dump, launch, shot


def main():
    pw, browser, context, page = launch()
    try:
        page.goto(BASE_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(1500)
        tab = page.get_by_text("账号密码登录", exact=True)
        print("TAB COUNT:", tab.count())
        if tab.count():
            print("TAB HTML:", tab.first.evaluate("e => e.outerHTML.slice(0, 500)"))
            tab.first.click()
            page.wait_for_timeout(800)
        dump(page, "PASSWORD_TAB", buttons="button")
        print("SCREENSHOT:", shot(page, "login_password_tab"))
        if LOGIN_USER and LOGIN_PASS:
            from pages.login_page import LoginPage

            login = LoginPage(page)
            login.username_input.fill(LOGIN_USER)
            login.password_input.fill(LOGIN_PASS)
            login.login_button.click()
            page.wait_for_timeout(2500)
            print("AFTER LOGIN URL:", page.url)
            print("AFTER LOGIN TITLE:", page.title())
            print("BODY TEXT:", page.locator("body").inner_text()[:2000])
            print("SCREENSHOT:", shot(page, "after_login"))
        else:
            print("NO BUSINESS LOGIN CREDENTIALS IN ENV")
    finally:
        close(pw, browser)


if __name__ == "__main__":
    main()

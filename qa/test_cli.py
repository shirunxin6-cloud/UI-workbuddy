"""命令行离线回归。只在临时目录模拟用例结果和报告。"""
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import cli


@pytest.mark.parametrize("ci, expected", [("false", 0), ("true", 5)])
def test_no_basic_password_skips_before_browser_start(ci, expected, tmp_path):
    env = dict(
        os.environ, CI=ci, UI_BASIC_AUTH_USER="qa", UI_BASIC_AUTH_PASS="",
        UI_LOGIN_USER="qa", UI_LOGIN_PASS="qa", UI_VIDEO_MODE="off",
        UI_ORIGIN="http://127.0.0.1:1", UI_BASE_URL="http://127.0.0.1:1/login",
        UI_BROWSER_CHANNEL="invalid-for-offline-check", PYTEST_ADDOPTS="", PYTHONUTF8="1",
    )
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-o", "addopts=", "-q", "--output", str(tmp_path / "out"),
         "tests/test_cart.py::test_unlogged_visit_cart_redirects_login",
         "tests/test_login_smoke.py::test_login_page_loads", "tests/_template_test.py"],
        cwd=cli.ROOT, env=env, capture_output=True, encoding="utf-8", timeout=30,
    )
    assert result.returncode == expected, result.stdout + result.stderr
    assert "3 skipped" in result.stdout


@pytest.fixture
def results(tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "ALLURE_RESULTS_DIR", str(tmp_path))
    monkeypatch.setattr(cli, "ALLURE_REPORT_DIR", str(tmp_path))
    monkeypatch.setattr(cli.shutil, "which", lambda _: "C:/Allure CLI/bin/allure.BAT")
    (tmp_path / "old-result.json").write_text("{}")
    return tmp_path


def test_report_uses_resolved_executable(results, monkeypatch, capsys):
    def generate(cmd, cwd):
        assert cmd[:2] == ["C:/Allure CLI/bin/allure.BAT", "generate"]
        (results / "index.html").touch()
        return 0

    monkeypatch.setattr(cli.subprocess, "call", generate)
    assert cli.cmd_report(None) == 0
    assert "报告入口" in capsys.readouterr().out


def test_missing_allure_does_not_print_old_report(results, monkeypatch, capsys):
    (results / "index.html").touch()
    monkeypatch.setattr(cli.shutil, "which", lambda _: None)
    assert cli.cmd_report(None) != 0
    assert "报告入口" not in capsys.readouterr().out


def test_no_new_results_does_not_regenerate_old_report(results, monkeypatch):
    run = MagicMock(return_value=4)
    monkeypatch.setattr(cli, "_run", run)
    assert cli.cmd_run(SimpleNamespace(marker="smoke")) == 4
    run.assert_called_once()


@pytest.mark.parametrize("test_code, expected", [(2, 2), (0, 1)])
def test_report_failure_preserves_test_exit_code(results, monkeypatch, capsys, test_code, expected):
    (results / "index.html").touch()

    def run(cmd, cwd):
        if "pytest" in cmd:
            (results / "new-result.json").write_text("{}")
            return test_code
        raise FileNotFoundError("Allure unavailable")

    monkeypatch.setattr(cli.subprocess, "call", run)
    assert cli.cmd_run(SimpleNamespace(marker=None)) == expected
    output = capsys.readouterr().out
    assert "Allure unavailable" in output and "报告入口" not in output


@pytest.mark.parametrize("missing", [None, "basic", "java", "allure", "pytest_playwright"])
def test_doctor_checks_required_items_but_allows_guests(monkeypatch, missing):
    def load(pkg):
        if pkg.split(".")[0] == missing:
            raise ImportError(pkg)

    monkeypatch.setattr(cli, "import_module", load)
    monkeypatch.setattr(cli, "HAS_BASIC_AUTH", missing != "basic")
    monkeypatch.setattr(cli, "HAS_LOGIN", False)
    monkeypatch.setattr(cli.shutil, "which", lambda tool: None if tool == missing else tool)
    monkeypatch.setattr(cli, "_check_browser", lambda: None)
    assert cli.cmd_doctor(None) == (1 if missing else 0)


@pytest.mark.parametrize("mode", ["off", "always", "retain-on-failure"])
def test_browser_probe_only_requires_video_when_enabled(monkeypatch, mode):
    driver = MagicMock()
    pw = driver.return_value.__enter__.return_value
    browser = pw.chromium.launch.return_value.__enter__.return_value
    context = browser.new_context.return_value.__enter__.return_value
    context.new_page.return_value.video = None
    monkeypatch.setattr("playwright.sync_api.sync_playwright", driver)
    monkeypatch.setattr(cli, "VIDEO_MODE", mode)
    if mode == "off":
        cli._check_browser()
        browser.new_context.assert_called_once_with(offline=True, record_video_dir=None)
    else:
        with pytest.raises(RuntimeError, match="录屏"):
            cli._check_browser()

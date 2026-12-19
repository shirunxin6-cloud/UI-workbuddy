"""验证 Allure 附件和录屏处理，无需启动浏览器。"""
from unittest.mock import MagicMock

import pytest
from playwright.sync_api import TimeoutError

from core import evidence
from pages.login_page import _login_diagnostics


def test_failure_reuses_screenshot_and_includes_visible_popup(tmp_path, monkeypatch):
    attach = MagicMock()
    monkeypatch.setattr(evidence.allure, "attach", attach)
    monkeypatch.setattr(evidence, "SCREENSHOT_DIR", str(tmp_path))
    monkeypatch.setattr(evidence, "LOGIN_PASS", "test-pass")
    monkeypatch.setattr(evidence, "BASIC_AUTH_PASS", "")
    page = MagicMock()
    page.screenshot.return_value = b"screenshot"
    popups = page.locator.return_value
    popups.filter.return_value.all_inner_texts.return_value = ["", "库存不足"]
    error = AssertionError("Locator expected to have value 2\nActual value: 1")
    evidence.capture_failure(page, error, "case")
    popups.filter.assert_called_once_with(visible=True)
    page.screenshot.assert_called_once_with(
        path=tmp_path / "case.png", full_page=True, mask=[page.locator.return_value]
    )
    assert attach.call_args_list[0].args[0] == b"screenshot"
    summary = attach.call_args_list[1].args[0]
    assert "库存不足" in summary and "实际：1" in summary
    assert "expected to have value 2" in str(error)


@pytest.mark.parametrize("error_type", [TimeoutError, AssertionError])
def test_login_errors_hide_form_values(error_type):
    with pytest.raises(error_type) as caught:
        with _login_diagnostics("test-pass"):
            raise error_type("Call log: fill test-pass\nAria snapshot:\nsecret form value")
    assert str(caught.value) == "Call log: fill ***"


def test_video_retention(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "VIDEOS_DIR", str(tmp_path))
    attach = MagicMock()
    monkeypatch.setattr(evidence.allure, "attach", attach)
    video = MagicMock()
    video.save_as.side_effect = lambda path: path.write_bytes(b"video")
    path = evidence.save_video(video, "failed")
    video.delete.assert_called_once()
    evidence.publish_video(path, keep=True)
    assert path.read_bytes() == b"video"
    assert attach.file.call_args.args[0] == str(path)
    evidence.publish_video(path, keep=False)
    assert not path.exists()
    attach.file.assert_called_once()


def test_login_success_discards_temporary_video():
    video = MagicMock()
    assert evidence.save_video(video, None) is None
    video.delete.assert_called_once()
    video.save_as.assert_not_called()

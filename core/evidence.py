"""截屏和录屏均为辅助证据。取证失败记录日志，保留原始测试异常。"""
import logging
from pathlib import Path

import allure

from config.settings import BASIC_AUTH_PASS, LOGIN_PASS, SCREENSHOT_DIR, VIDEOS_DIR

_log = logging.getLogger(__name__)
_POPUP_SELECTORS = ".el-message, .el-notification, .el-message-box, [role=alert]"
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


def _visible_popup(page) -> str:
    try:
        texts = page.locator(_POPUP_SELECTORS).filter(visible=True).all_inner_texts()
        return next((" ".join(t.split())[:80] for t in texts if t.strip()), "")
    except Exception:
        _log.warning("读取弹窗失败", exc_info=True)
        return ""


def _brief_failure(error, popup: str) -> str:
    lines = str(error).splitlines()
    first = lines[0].strip() if lines else "断言失败"
    reason = next((zh for en, zh in _FAIL_RULES if en in first.lower()), first[:60])
    if reason == first[:60] and type(error).__name__ == "TimeoutError":
        reason = "操作超时"
    parts = [f"失败原因：{reason}"]
    for line in lines:
        if "Actual value:" in line or "Received:" in line:
            actual = line.split(":", 1)[-1].strip()[:60]
            if actual.lower() not in ("none", ""):
                parts.append(f"实际：{actual}")
            break
    if popup:
        parts.append(f"页面弹窗：{popup}")
    summary = "\n".join(parts)
    for secret in (LOGIN_PASS, BASIC_AUTH_PASS):
        if secret:
            summary = summary.replace(secret, "***")
    return summary


def _screenshot(page, **kwargs):
    return page.screenshot(full_page=True, mask=[page.locator('input[type="password"]')], **kwargs)


def capture_failure(page, error, name: str) -> None:
    popup = _visible_popup(page)
    try:
        shot = _screenshot(page, path=Path(SCREENSHOT_DIR) / f"{name}.png")
        allure.attach(shot, name="失败现场截图", attachment_type=allure.attachment_type.PNG)
    except Exception:
        _log.warning("保存失败截图时发生异常", exc_info=True)
    try:
        allure.attach(
            _brief_failure(error, popup), name="失败原因", attachment_type=allure.attachment_type.TEXT
        )
    except Exception:
        _log.warning("保存失败摘要时发生异常", exc_info=True)


def capture_success(page) -> None:
    try:
        allure.attach(_screenshot(page), name="用例结束截图", attachment_type=allure.attachment_type.PNG)
        allure.attach(
            f"URL: {page.url}\nTitle: {page.title()}",
            name="页面状态",
            attachment_type=allure.attachment_type.TEXT,
        )
    except Exception:
        _log.warning("保存结束状态失败", exc_info=True)


def save_video(video, name: str | None) -> Path | None:
    """关闭 page 后调用。无名称时直接丢弃临时录屏。"""
    if video is None:
        return None
    saved = None
    try:
        if name is not None:
            path = Path(VIDEOS_DIR) / f"{name}.webm"
            video.save_as(path)
            saved = path
        video.delete()
    except Exception:
        _log.warning("处理录屏失败", exc_info=True)
    return saved


def publish_video(path: Path | None, keep: bool) -> None:
    if path is None:
        return
    try:
        if keep:
            allure.attach.file(str(path), name="操作录屏", attachment_type=allure.attachment_type.WEBM)
        else:
            path.unlink(missing_ok=True)
    except Exception:
        _log.warning("归档录屏失败", exc_info=True)

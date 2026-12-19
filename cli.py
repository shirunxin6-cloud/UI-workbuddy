"""统一命令行入口：run / report / clean / doctor。

跨平台（不依赖 shell 语法），自动加载 .env，封装完整执行链路。
"""
import argparse
import os
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

from config.settings import (
    ALLURE_REPORT_DIR,
    ALLURE_RESULTS_DIR,
    BROWSER_CHANNEL,
    CART_TEST_ACCOUNT,
    HAS_BASIC_AUTH,
    HAS_LOGIN,
    HEADLESS,
    LOGIN_USER,
    ORIGIN,
    ROOT,
    SCREENSHOT_DIR,
    VIDEO_MODE,
    VIDEOS_DIR,
)

PY = sys.executable


def _run(cmd: list, label: str) -> int:
    print(f"\n==> {label}\n    {' '.join(cmd)}", flush=True)
    try:
        code = subprocess.call(cmd, cwd=ROOT)
    except OSError as exc:
        print(f"[!] 无法启动{label}：{exc}")
        return 1
    if code != 0:
        print(f"[!] {label} 失败，退出码 {code}")
    return code


def _results() -> set[Path]:
    return {p for p in Path(ALLURE_RESULTS_DIR).glob("*-result.json") if p.is_file()}


def cmd_run(args) -> int:
    marker = args.marker
    pytest_cmd = [PY, "-m", "pytest"]
    if marker:
        pytest_cmd += ["-m", marker]
    # 每次运行 Allure 都生成新的 UUID。pytest 启动失败时，旧文件可能仍在。
    previous = _results()
    code = _run(pytest_cmd, f"执行用例{'（'+marker+'）' if marker else ''}")
    if not (_results() - previous):
        print("[!] 本次没有生成新的 Allure 用例结果，跳过报告生成。")
        return code or 1
    report_code = cmd_report(args)
    return code or report_code


def cmd_report(args) -> int:
    if not _results():
        print(f"[!] 未找到 Allure 用例结果：{ALLURE_RESULTS_DIR}")
        return 1
    allure = shutil.which("allure")
    if not allure:
        print("[!] 未找到 Allure CLI，请安装并将其 bin 目录加入 PATH。")
        return 1
    code = _run(
        [allure, "generate", ALLURE_RESULTS_DIR, "-o", ALLURE_REPORT_DIR, "--clean"],
        "生成 Allure 报告",
    )
    if code:
        return code
    index = Path(ALLURE_REPORT_DIR) / "index.html"
    if not index.is_file():
        print(f"[!] 报告生成后未找到入口文件：{index}")
        return 1
    print(f"\n报告入口：{index}")
    return 0


def cmd_clean(args) -> int:
    targets = [ALLURE_RESULTS_DIR, ALLURE_REPORT_DIR, VIDEOS_DIR, SCREENSHOT_DIR]
    for path in targets:
        if os.path.isdir(path):
            shutil.rmtree(path)
            print(f"已清理：{path}")
    print("完成。")
    return 0


def _check_browser() -> None:
    """用离线空白页验证实际通道和录屏依赖，不打开商城。"""
    from playwright.sync_api import sync_playwright

    channel = BROWSER_CHANNEL
    if not channel or channel == "bundled":
        # 有头模式用完整 Chromium，缺省无头模式用 chromium-headless-shell。
        channel = None if HEADLESS else "chromium"
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        with pw.chromium.launch(channel=channel, headless=True, timeout=15000) as browser:
            record_dir = tmp if VIDEO_MODE != "off" else None
            with browser.new_context(offline=True, record_video_dir=record_dir) as context:
                video = context.new_page().video
            if record_dir and (not video or not video.path().stat().st_size):
                raise RuntimeError("未能生成有效录屏")


def cmd_doctor(args) -> int:
    print(f"=== 环境自检 ===\n站点：{ORIGIN}\n必需项")
    ok = sys.version_info >= (3, 10) and HAS_BASIC_AUTH
    print(f"Python 3.10+：{sys.version.split()[0]}")
    print("Basic Auth：" + ("已配置" if HAS_BASIC_AUTH else "请填写 UI_BASIC_AUTH_USER 和 UI_BASIC_AUTH_PASS"))
    for tool in ("allure", "java"):
        found = shutil.which(tool)
        print(f"{tool}：{found or '请安装并加入 PATH'}")
        if not found:
            ok = False
    for pkg in ("pytest", "pytest_playwright.pytest_playwright", "allure_pytest.plugin", "pytest_rerunfailures"):
        name = pkg.split(".")[0].replace("_", "-")
        try:
            import_module(pkg)
            print(f"{name}：OK")
        except ImportError:
            print(f"{name}：导入失败，请执行 python -m pip install -r requirements.txt")
            ok = False
    print(f"Playwright：浏览器 {BROWSER_CHANNEL}，录屏 {VIDEO_MODE}")
    try:
        _check_browser()
        print("离线空白页检查通过")
    except Exception as exc:
        ok = False
        detail = str(exc).strip() or type(exc).__name__
        print(f"[!] {detail.splitlines()[0]}")
        print("请检查 Playwright 依赖与 UI_BROWSER_CHANNEL 对应的浏览器。")
        if VIDEO_MODE != "off":
            print("录屏需要执行 python -m playwright install ffmpeg，或设置 UI_VIDEO_MODE=off。")
    print("\n可选项")
    print("业务账号：" + ("已配置" if HAS_LOGIN else "未完整配置，将跳过需要登录的用例"))
    cleanup = HAS_LOGIN and CART_TEST_ACCOUNT == LOGIN_USER
    print("专用账号清理：" + ("已启用" if cleanup else "未启用，保留已有商品"))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="UI 自动化统一入口")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="执行用例并生成报告")
    p_run.add_argument("marker", nargs="?", help="可选标记：smoke / cart / login")
    p_run.set_defaults(func=cmd_run)

    sub.add_parser("report", help="仅生成 Allure 报告").set_defaults(func=cmd_report)
    sub.add_parser("clean", help="清理报告产物").set_defaults(func=cmd_clean)
    sub.add_parser("doctor", help="环境自检").set_defaults(func=cmd_doctor)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

"""统一命令行入口：run / report / clean / doctor。

跨平台（不依赖 shell 语法），自动加载 .env，封装完整执行链路。
"""
import argparse
import os
import shutil
import subprocess
import sys

from config.settings import (
    ALLURE_RESULTS_DIR,
    BASIC_AUTH_USER,
    LOGIN_USER,
    ORIGIN,
    REPORTS_DIR,
    VIDEOS_DIR,
)
from config.settings import ROOT

PY = sys.executable
ALLURE_REPORT_DIR = os.path.join(REPORTS_DIR, "allure-report")


def _run(cmd: list, label: str) -> int:
    print(f"\n==> {label}\n    {' '.join(cmd)}")
    code = subprocess.call(cmd, cwd=ROOT)
    if code != 0:
        print(f"[!] {label} 失败，退出码 {code}")
    return code


def cmd_run(args) -> int:
    marker = args.marker
    env = os.environ.copy()
    pytest_cmd = [PY, "-m", "pytest"]
    if marker:
        pytest_cmd += ["-m", marker]
    code = _run(pytest_cmd, f"执行用例{'（'+marker+'）' if marker else ''}")
    if code != 0:
        print("[!] 存在失败用例，仍会生成报告供排查。")
    return cmd_report(args) or code


def cmd_report(args) -> int:
    if not os.path.isdir(ALLURE_RESULTS_DIR):
        print(f"[!] 无可生成报告的结果目录：{ALLURE_RESULTS_DIR}")
        return 1
    code = _run(
        ["allure", "generate", ALLURE_RESULTS_DIR, "-o", ALLURE_REPORT_DIR, "--clean"],
        "生成 Allure 报告",
    )
    index = os.path.join(ALLURE_REPORT_DIR, "index.html")
    if os.path.isfile(index):
        print(f"\n报告入口：{index}")
    return code


def cmd_clean(args) -> int:
    targets = [ALLURE_RESULTS_DIR, ALLURE_REPORT_DIR, VIDEOS_DIR,
               os.path.join(REPORTS_DIR, "screenshots")]
    for path in targets:
        if os.path.isdir(path):
            shutil.rmtree(path)
            print(f"已清理：{path}")
    print("完成。")
    return 0


def cmd_doctor(args) -> int:
    print("=== 环境自检 ===")
    print(f"Python      : {sys.version.split()[0]}")
    print(f"站点        : {ORIGIN}")
    print(f"Basic Auth  : {'已配置' if BASIC_AUTH_USER else '未配置（用例将跳过/401）'}")
    print(f"业务账号    : {'已配置' if LOGIN_USER else '未配置（购物车用例将跳过）'}")
    for tool in ("allure", "java"):
        found = shutil.which(tool)
        print(f"{tool:<12}: {found or '未找到（报告生成可能失败）'}")
    print("\n依赖包：")
    for pkg in ("playwright", "pytest", "allure_pytest", "pytest_rerunfailures"):
        try:
            mod = __import__(pkg)
            print(f"  {pkg:<20} OK")
        except ImportError:
            print(f"  {pkg:<20} 缺失")
    return 0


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

"""新增用例模板（复制本文件为 test_xxx.py 后修改）。

要点：
- 标题里写用例编号；用 pytest marker 分层（smoke/cart/login）。
- 需要登录的用例加 @needs_login；未登录用例不要加。
- 只调用 Page Object 的语义方法，不写裸 locator / page.xxx。
"""
import allure
import pytest

from pages.cart_page import CartPage

# 需要业务账号的用例才打这个标记（从 conftest 或本模块导入）
needs_login = pytest.mark.skipif(False, reason="示例")


@allure.feature("模块名")
@allure.story("子功能")
@allure.title("TC_XXX_001 用例标题")
@allure.severity(allure.severity_level.NORMAL)
@pytest.mark.smoke
# @needs_login   # 需要登录时取消注释
def test_example(cart_with_item: CartPage) -> None:
    with allure.step("执行业务动作"):
        cart_with_item.increase_qty()
    with allure.step("校验预期结果"):
        cart_with_item.expect_qty(2)

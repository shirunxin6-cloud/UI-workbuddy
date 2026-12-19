"""使用内存页面验证断言与清车边界。无需登录、站点或 ffmpeg。"""
import pytest

from config.settings import BROWSER_CHANNEL
from pages import cart_page
from pages.cart_page import PRODUCT_NAME, CartPage


@pytest.fixture(scope="module")
def offline_browser(pw):
    channel = None if BROWSER_CHANNEL == "bundled" else BROWSER_CHANNEL
    browser = pw.chromium.launch(headless=True, channel=channel)
    yield browser
    browser.close()


@pytest.fixture
def cart_view(offline_browser, monkeypatch):
    monkeypatch.setattr(cart_page, "CART_TOTAL_SELECTOR", "")
    monkeypatch.setattr(cart_page, "CART_TEST_ACCOUNT", "")
    monkeypatch.setattr(cart_page, "LOGIN_USER", "qa")
    monkeypatch.setattr(cart_page, "CART_URL", "https://offline.test/cart")
    context = offline_browser.new_context(offline=True, service_workers="block")
    try:
        yield CartPage(context.new_page())
    finally:
        context.close()


def test_price_and_badge(cart_view):
    cart_view.page.set_content("""
        <a href="/pc/shop_cart">购物车 10</a>
        <div>单价 ¥3.00</div><div>小计 ¥6.00</div>
        <footer><span>合计：</span><strong>¥0.00</strong></footer>
    """)
    cart_view.expect_total("0")
    cart_view.expect_badge(10)
    for value in ("3", "6"):
        with pytest.raises(AssertionError):
            cart_view.expect_total(value)
    with pytest.raises(AssertionError):
        cart_view.expect_badge(1)
    cart_view.page.set_content("<footer>合计 ￥60.00</footer>")
    cart_view.expect_total("60")
    with pytest.raises(AssertionError):
        cart_view.expect_total("6")


def test_custom_total_selector(cart_view, monkeypatch):
    cart_view.page.set_content("<div>合计 ¥3.00</div><strong id='sum'>¥3.50</strong>")
    monkeypatch.setattr(cart_page, "CART_TOTAL_SELECTOR", "#sum")
    CartPage(cart_view.page).expect_total("3.5")


def serve_cart(cart, products):
    rows = "".join(
        f'<div class="row"><span>{name}</span><input class="number-input">'
        '<button class="delete-btn" onclick="showDialog(this)">删除</button></div>'
        for name in products
    )
    html = rows + """
        <div class="el-popconfirm" hidden>
            <button class="el-button--primary" onclick="removeRow()">确认</button>
        </div>
        <p hidden>购物车是空的～</p>
        <script>
        const dialog = document.querySelector('.el-popconfirm');
        let row;
        function showDialog(btn) { row = btn.parentElement; dialog.hidden = false; }
        function showEmpty() {
            if (!document.querySelector('.row')) document.querySelector('p').hidden = false;
        }
        function removeRow() {
            dialog.hidden = true;
            setTimeout(() => { row.remove(); showEmpty(); }, 20);
        }
        setTimeout(showEmpty, 100);
        </script>
    """
    cart.page.route(
        cart_page.CART_URL,
        lambda route: route.fulfill(body=html, content_type="text/html; charset=utf-8"),
    )


@pytest.mark.parametrize("count", [0, 1, 20])
def test_wait_for_cart_state(cart_view, monkeypatch, count):
    monkeypatch.setattr(cart_page, "CART_TEST_ACCOUNT", "qa")
    serve_cart(cart_view, [PRODUCT_NAME] * count)
    cart_view.clear()
    assert cart_view.page.locator(".row").count() == 0


@pytest.mark.parametrize(("account", "products"), [
    ("", [PRODUCT_NAME]),
    ("different", [PRODUCT_NAME]),
    ("qa", [PRODUCT_NAME, "其他商品"]),
    ("qa", [PRODUCT_NAME] * 21),
])
def test_refuse_unsafe_cleanup(cart_view, monkeypatch, account, products):
    monkeypatch.setattr(cart_page, "CART_TEST_ACCOUNT", account)
    serve_cart(cart_view, products)
    with pytest.raises(AssertionError, match="已有商品|无关商品|超过清理上限"):
        cart_view.clear()
    assert cart_view.page.locator(".row").count() == len(products)
    assert not cart_view.page.locator(".el-popconfirm").is_visible()

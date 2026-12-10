"""F1 (Catalog), F2 (Currency), and F5 (Recommendations) via the HTTP entry point."""

import pytest
from bs4 import BeautifulSoup

from conftest import url_for


@pytest.mark.fr("FR-01")
def test_tc_sys_01_home_catalog_returns_200_with_products(http_session):
    """[TC-SYS-01] GET / returns 200 and renders the catalog product list."""
    response = http_session.get(url_for("/"), timeout=10)
    assert response.status_code == 200

    soup = BeautifulSoup(response.text, "html.parser")
    cards = soup.select(".hot-product-card")
    assert len(cards) == 9, f"Expected exactly 9 catalog products on /, got {len(cards)}"
    for card in cards:
        assert card.select_one(".hot-product-card-name").get_text(strip=True)
        assert card.select_one(".hot-product-card-price").get_text(strip=True)
        assert card.select_one("a[href*='/product/']") is not None


@pytest.mark.fr("FR-01")
def test_tc_sys_02_valid_product_page_returns_200_with_details(http_session, valid_product_id):
    """[TC-SYS-02] GET /product/<valid_id> returns 200 with product details."""
    response = http_session.get(url_for(f"/product/{valid_product_id}"), timeout=10)
    assert response.status_code == 200

    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.select_one(".product-wrapper h2")
    price = soup.select_one(".product-price")
    add_form = soup.select_one("form[action$='/cart']")
    assert title is not None and title.get_text(strip=True)
    assert price is not None and price.get_text(strip=True)
    assert add_form is not None


@pytest.mark.fr("FR-02")
def test_tc_sys_03_nonexistent_product_returns_controlled_4xx(http_session):
    """[TC-SYS-03] GET /product/ID_INEXISTENTE_999 returns a controlled 4xx error."""
    response = http_session.get(url_for("/product/ID_INEXISTENTE_999"), timeout=10)
    assert 400 <= response.status_code < 500, (
        f"Expected controlled 4xx for nonexistent product, got {response.status_code}"
    )


@pytest.mark.fr("FR-03")
@pytest.mark.parametrize(
    "currency_code, expected_symbol",
    [
        ("EUR", "€"),
        ("JPY", "¥"),
        ("GBP", "£"),
        ("CAD", "$"),
        ("USD", "$"),
    ],
    ids=["EUR", "JPY", "GBP", "CAD", "USD"],
)
def test_tc_sys_04_supported_currency_persists_and_converts(
    http_session, currency_code, expected_symbol
):
    """[TC-SYS-04] POST /setCurrency persists supported currency and updates prices on /."""
    response = http_session.post(
        url_for("/setCurrency"),
        data={"currency_code": currency_code},
        allow_redirects=False,
        timeout=10,
    )
    assert response.status_code in (200, 302, 303)

    home = http_session.get(url_for("/"), timeout=10)
    assert home.status_code == 200

    soup = BeautifulSoup(home.text, "html.parser")
    selected = soup.select_one("#currency_form select[name='currency_code'] option[selected]")
    assert selected is not None and selected.get("value") == currency_code

    icon = soup.select_one("span.currency-icon")
    assert icon is not None and expected_symbol in icon.get_text(strip=True)

    prices = [p.get_text(strip=True) for p in soup.select(".hot-product-card-price")]
    assert prices and all(p.startswith(expected_symbol) for p in prices)


@pytest.mark.fr("FR-03")
def test_tc_sys_05_invalid_currency_does_not_break_session(http_session):
    """[TC-SYS-05] POST /setCurrency with invalid code XYZ is rejected without 500 or session loss."""
    response = http_session.post(
        url_for("/setCurrency"),
        data={"currency_code": "XYZ"},
        allow_redirects=False,
        timeout=10,
    )
    assert 400 <= response.status_code < 500, (
        f"Expected 4xx for invalid currency XYZ, got {response.status_code}"
    )

    home = http_session.get(url_for("/"), timeout=10)
    assert home.status_code == 200
    soup = BeautifulSoup(home.text, "html.parser")
    selected = soup.select_one("#currency_form select[name='currency_code'] option[selected]")
    assert selected is not None and selected.get("value") == "USD"


@pytest.mark.fr("FR-08")
def test_tc_sys_13_product_page_shows_recommendations(http_session, valid_product_id):
    """[TC-SYS-13] GET /product/<valid_id> renders product recommendations without breaking the view."""
    response = http_session.get(url_for(f"/product/{valid_product_id}"), timeout=10)
    assert response.status_code == 200

    soup = BeautifulSoup(response.text, "html.parser")
    assert soup.select_one(".product-wrapper h2") is not None
    rec_section = soup.select_one("section.recommendations")
    assert rec_section is not None, "Expected recommendations section on product page"
    rec_items = rec_section.select("a[href*='/product/']")
    assert len(rec_items) > 0, "Expected at least one recommended product"


@pytest.mark.fr("FR-08")
def test_tc_sys_15_recommendations_absent_for_nonexistent_product(http_session):
    """[TC-SYS-15] Exception course: nonexistent product view does not render recommendations."""
    response = http_session.get(url_for("/product/ID_INEXISTENTE_999"), timeout=10)
    soup = BeautifulSoup(response.text, "html.parser")
    assert soup.select_one("section.recommendations") is None


@pytest.mark.fr("FR-03")
def test_tc_sys_16_try_currency_converts_home_and_cart(http_session, valid_product_id):
    """[TC-SYS-16] Valid partition TRY: converts prices on both / and /cart."""
    resp = http_session.post(
        url_for("/setCurrency"),
        data={"currency_code": "TRY"},
        allow_redirects=False,
        timeout=10,
    )
    assert resp.status_code in (200, 302, 303)

    home = http_session.get(url_for("/"), timeout=10)
    assert home.status_code == 200
    home_soup = BeautifulSoup(home.text, "html.parser")
    prices = [p.get_text(strip=True) for p in home_soup.select(".hot-product-card-price")]
    assert prices and all(p.startswith("₺") for p in prices)

    http_session.post(
        url_for("/cart"),
        data={"product_id": valid_product_id, "quantity": "1"},
        allow_redirects=False,
        timeout=10,
    )
    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    cart_soup = BeautifulSoup(cart.text, "html.parser")
    total_text = cart_soup.select_one(".cart-summary-total-row .text-right").get_text(strip=True)
    assert total_text.startswith("₺")


@pytest.mark.fr("FR-03")
@pytest.mark.parametrize("invalid_currency", ["", "AUD"], ids=["empty", "unsupported_AUD"])
def test_tc_sys_16_unlisted_or_empty_currency_rejected(http_session, invalid_currency):
    """[TC-SYS-16] Invalid partition: empty or unlisted currency code is rejected without 500."""
    resp = http_session.post(
        url_for("/setCurrency"),
        data={"currency_code": invalid_currency},
        allow_redirects=False,
        timeout=10,
    )
    assert 400 <= resp.status_code < 500, (
        f"Expected controlled 4xx for currency={invalid_currency!r}, got {resp.status_code}"
    )

"""F3 (Cart management) and F4 (Order & Payment) via the HTTP entry point."""

from datetime import datetime

import pytest
from bs4 import BeautifulSoup

from conftest import url_for


def _valid_checkout_payload(exp_month: int | None = None, exp_year: int | None = None) -> dict:
    """Build a valid checkout form payload with a future card expiration date."""
    future_year = exp_year if exp_year is not None else datetime.now().year + 1
    month = exp_month if exp_month is not None else 12
    return {
        "email": "qa.tester@example.com",
        "street_address": "1600 Amphitheatre Parkway",
        "zip_code": "94043",
        "city": "Mountain View",
        "state": "CA",
        "country": "United States",
        "credit_card_number": "4432801561520454",
        "credit_card_expiration_month": str(month),
        "credit_card_expiration_year": str(future_year),
        "credit_card_cvv": "672",
    }


def _add_item(http_session, product_id: str, quantity):
    return http_session.post(
        url_for("/cart"),
        data={"product_id": product_id, "quantity": str(quantity)},
        allow_redirects=False,
        timeout=10,
    )


@pytest.mark.fr("FR-04")
def test_tc_sys_06_add_quantity_1_lower_boundary(http_session, valid_product_id):
    """[TC-SYS-06] BVA lower valid boundary: quantity=1 updates cart counter and persists across navigations."""
    response = _add_item(http_session, valid_product_id, 1)
    assert response.status_code in (200, 302, 303)

    home = http_session.get(url_for("/"), timeout=10)
    assert home.status_code == 200
    home_soup = BeautifulSoup(home.text, "html.parser")
    home_badge = home_soup.select_one("a.cart-link span.cart-size-circle")
    assert home_badge is not None and home_badge.get_text(strip=True) == "1"

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    soup = BeautifulSoup(cart.text, "html.parser")
    badge = soup.select_one("a.cart-link span.cart-size-circle")
    assert badge is not None and badge.get_text(strip=True) == "1"
    assert valid_product_id in cart.text
    assert "Quantity: 1" in cart.text


@pytest.mark.fr("FR-04")
def test_tc_sys_07_add_quantity_10_upper_ui_boundary(http_session, valid_product_id):
    """[TC-SYS-07] BVA upper UI boundary: quantity=10 updates cart counter and /cart."""
    response = _add_item(http_session, valid_product_id, 10)
    assert response.status_code in (200, 302, 303)

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    soup = BeautifulSoup(cart.text, "html.parser")
    badge = soup.select_one("a.cart-link span.cart-size-circle")
    assert badge is not None and badge.get_text(strip=True) == "10"
    assert valid_product_id in cart.text
    assert "Quantity: 10" in cart.text


@pytest.mark.fr("FR-05")
@pytest.mark.parametrize("invalid_qty", [0, -1, "abc"], ids=["qty_0", "qty_-1", "qty_abc"])
def test_tc_sys_08_invalid_quantities_are_rejected(http_session, valid_product_id, invalid_qty):
    """[TC-SYS-08] BVA/EP invalid quantities: 0, -1, and 'abc' are rejected and leave cart empty."""
    response = _add_item(http_session, valid_product_id, invalid_qty)
    assert 400 <= response.status_code < 500, (
        f"Expected 4xx for quantity={invalid_qty}, got {response.status_code}"
    )

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    assert "Your shopping cart is empty!" in cart.text
    soup = BeautifulSoup(cart.text, "html.parser")
    assert soup.select_one("form[action$='/cart/checkout']") is None


@pytest.mark.fr("FR-04", "FR-05")
def test_tc_sys_14_add_quantity_11_above_upper_boundary(http_session, valid_product_id):
    """[TC-SYS-14] BVA above upper UI limit: quantity=11 is rejected and leaves cart empty."""
    response = _add_item(http_session, valid_product_id, 11)
    assert 400 <= response.status_code < 500, (
        f"Expected 4xx for quantity=11 above upper boundary, got {response.status_code}"
    )

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    assert "Your shopping cart is empty!" in cart.text
    soup = BeautifulSoup(cart.text, "html.parser")
    assert soup.select_one("form[action$='/cart/checkout']") is None


@pytest.mark.fr("FR-05")
def test_tc_sys_09_empty_cart_transitions_to_empty_state(http_session, valid_product_id):
    """[TC-SYS-09] State transition With Items -> Empty via POST /cart/empty."""
    add_resp = _add_item(http_session, valid_product_id, 2)
    assert add_resp.status_code in (200, 302, 303)

    empty_resp = http_session.post(url_for("/cart/empty"), allow_redirects=False, timeout=10)
    assert empty_resp.status_code in (200, 302, 303)

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    assert "Your shopping cart is empty!" in cart.text
    soup = BeautifulSoup(cart.text, "html.parser")
    assert soup.select_one("form[action$='/cart/checkout']") is None
    soup = BeautifulSoup(cart.text, "html.parser")
    assert soup.select_one("a.cart-link span.cart-size-circle") is None


@pytest.mark.fr("FR-06")
def test_tc_sys_10_valid_checkout_confirms_order_and_empties_cart(http_session, valid_product_id):
    """[TC-SYS-10] State transition With Items -> Order Confirmed with shipping and cart reset."""
    add_resp = _add_item(http_session, valid_product_id, 1)
    assert add_resp.status_code in (200, 302, 303)

    cart_before = http_session.get(url_for("/cart"), timeout=10)
    assert cart_before.status_code == 200
    assert "Shipping" in cart_before.text

    checkout_resp = http_session.post(
        url_for("/cart/checkout"),
        data=_valid_checkout_payload(),
        timeout=15,
    )
    assert checkout_resp.status_code == 200
    assert "Your order is complete!" in checkout_resp.text
    assert "Confirmation #" in checkout_resp.text
    assert "Tracking #" in checkout_resp.text
    assert "Total Paid" in checkout_resp.text

    cart_after = http_session.get(url_for("/cart"), timeout=10)
    assert cart_after.status_code == 200
    assert "Your shopping cart is empty!" in cart_after.text


@pytest.mark.fr("FR-07")
def test_tc_sys_11_checkout_with_empty_cart_is_rejected(http_session):
    """[TC-SYS-11] Exception course: POST /cart/checkout on an empty cart must not confirm an order."""
    checkout_resp = http_session.post(
        url_for("/cart/checkout"),
        data=_valid_checkout_payload(),
        timeout=15,
    )
    assert checkout_resp.status_code >= 400
    assert "Your order is complete!" not in checkout_resp.text


@pytest.mark.fr("FR-07")
@pytest.mark.parametrize(
    "case_name, overrides",
    [
        ("expired_card", {"credit_card_expiration_year": str(datetime.now().year - 1)}),
        ("empty_email", {"email": ""}),
    ],
    ids=["expired_card", "empty_email"],
)
def test_tc_sys_12_checkout_with_invalid_payment_or_fields_preserves_cart(
    http_session, valid_product_id, case_name, overrides
):
    """[TC-SYS-12] Exception course: invalid checkout data returns error and keeps cart items."""
    add_resp = _add_item(http_session, valid_product_id, 1)
    assert add_resp.status_code in (200, 302, 303)

    payload = _valid_checkout_payload()
    payload.update(overrides)

    checkout_resp = http_session.post(
        url_for("/cart/checkout"),
        data=payload,
        timeout=15,
    )
    assert checkout_resp.status_code >= 400, f"Expected error for {case_name}"
    assert "Your order is complete!" not in checkout_resp.text

    cart_after = http_session.get(url_for("/cart"), timeout=10)
    assert cart_after.status_code == 200
    assert valid_product_id in cart_after.text
    assert "Your shopping cart is empty!" not in cart_after.text


def _parse_usd(text: str) -> float:
    return float(text.strip().replace("$", "").replace(",", ""))


@pytest.mark.fr("FR-04")
@pytest.mark.parametrize("q1, q2, expected_total", [(2, 3, 5), (10, 10, 20)], ids=["2+3", "10+10"])
def test_tc_sys_17_adding_same_product_accumulates_quantity(
    http_session, valid_product_id, q1, q2, expected_total
):
    """[TC-SYS-17] Repeated additions of the same product consolidate and accumulate quantity."""
    assert _add_item(http_session, valid_product_id, q1).status_code in (200, 302, 303)
    assert _add_item(http_session, valid_product_id, q2).status_code in (200, 302, 303)

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    soup = BeautifulSoup(cart.text, "html.parser")
    rows = soup.select(".cart-summary-item-row")
    assert len(rows) == 1
    assert f"Quantity: {expected_total}" in rows[0].get_text()
    badge = soup.select_one("a.cart-link span.cart-size-circle")
    assert badge is not None and badge.get_text(strip=True) == str(expected_total)


@pytest.mark.fr("FR-04")
def test_tc_sys_18_two_sessions_have_isolated_carts(valid_product_id):
    """[TC-SYS-18] Session isolation: adding an item in session A leaves session B cart empty."""
    import requests

    with requests.Session() as session_a, requests.Session() as session_b:
        assert _add_item(session_a, valid_product_id, 1).status_code in (200, 302, 303)

        cart_a = session_a.get(url_for("/cart"), timeout=10)
        cart_b = session_b.get(url_for("/cart"), timeout=10)
        assert valid_product_id in cart_a.text
        assert "Your shopping cart is empty!" in cart_b.text


@pytest.mark.fr("FR-05")
def test_tc_sys_19_empty_already_empty_cart_remains_empty(http_session):
    """[TC-SYS-19] State transition Empty -> Empty via POST /cart/empty without error."""
    empty_resp = http_session.post(url_for("/cart/empty"), allow_redirects=False, timeout=10)
    assert empty_resp.status_code in (200, 302, 303)

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert cart.status_code == 200
    assert "Your shopping cart is empty!" in cart.text
    soup = BeautifulSoup(cart.text, "html.parser")
    assert soup.select_one("form[action$='/cart/checkout']") is None


@pytest.mark.fr("FR-04", "FR-06")
def test_tc_sys_20_cart_shipping_and_total_arithmetic(http_session, valid_product_id):
    """[TC-SYS-20] Arithmetic rule: shipping is $8.99 USD and total equals subtotal + shipping."""
    product_page = http_session.get(url_for(f"/product/{valid_product_id}"), timeout=10)
    product_soup = BeautifulSoup(product_page.text, "html.parser")
    unit_price = _parse_usd(product_soup.select_one(".product-price").get_text())

    qty = 2
    assert _add_item(http_session, valid_product_id, qty).status_code in (200, 302, 303)

    cart = http_session.get(url_for("/cart"), timeout=10)
    soup = BeautifulSoup(cart.text, "html.parser")
    item_subtotal = _parse_usd(soup.select_one(".cart-summary-item-row strong").get_text())
    shipping = _parse_usd(soup.select_one(".cart-summary-shipping-row .text-right").get_text())
    total = _parse_usd(soup.select_one(".cart-summary-total-row .text-right").get_text())

    assert abs(item_subtotal - (unit_price * qty)) <= 0.01
    assert abs(shipping - 8.99) <= 0.01
    assert abs(total - (item_subtotal + shipping)) <= 0.01


@pytest.mark.fr("FR-06")
def test_tc_sys_21_valid_mastercard_confirms_order(http_session, valid_product_id):
    """[TC-SYS-21] Decision table: valid non-expired MasterCard confirms the order."""
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    payload = _valid_checkout_payload()
    payload["credit_card_number"] = "5500000000000004"

    resp = http_session.post(url_for("/cart/checkout"), data=payload, timeout=15)
    assert resp.status_code == 200
    assert "Your order is complete!" in resp.text


@pytest.mark.fr("FR-07")
@pytest.mark.parametrize(
    "brand, card_number",
    [
        ("AmEx", "378282246310005"),
        ("Discover", "6011111111111117"),
    ],
    ids=["AmEx", "Discover"],
)
def test_tc_sys_22_unsupported_card_brands_rejected_preserving_cart(
    http_session, valid_product_id, brand, card_number
):
    """[TC-SYS-22] Decision table: AmEx and Discover are rejected and cart remains intact."""
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    payload = _valid_checkout_payload()
    payload["credit_card_number"] = card_number

    resp = http_session.post(url_for("/cart/checkout"), data=payload, timeout=15)
    assert resp.status_code >= 400, f"Expected rejection for {brand}"
    assert "Your order is complete!" not in resp.text

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert valid_product_id in cart.text


@pytest.mark.fr("FR-06", "FR-07")
def test_tc_sys_23_expiration_month_boundary_current_vs_previous(http_session, valid_product_id):
    """[TC-SYS-23] Expiration boundary: current month is accepted; previous month is rejected."""
    now = datetime.now()

    # Current month/year -> accepted (FR-06)
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    ok_payload = _valid_checkout_payload(exp_month=now.month, exp_year=now.year)
    ok_resp = http_session.post(url_for("/cart/checkout"), data=ok_payload, timeout=15)
    assert ok_resp.status_code == 200
    assert "Your order is complete!" in ok_resp.text

    # Previous month -> rejected (FR-07)
    prev_month = now.month - 1 if now.month > 1 else 12
    prev_year = now.year if now.month > 1 else now.year - 1
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    bad_payload = _valid_checkout_payload(exp_month=prev_month, exp_year=prev_year)
    bad_resp = http_session.post(url_for("/cart/checkout"), data=bad_payload, timeout=15)
    assert bad_resp.status_code >= 400
    assert "Your order is complete!" not in bad_resp.text


@pytest.mark.fr("FR-07")
@pytest.mark.parametrize(
    "field_case, overrides",
    [
        ("invalid_zip_123", {"zip_code": "123"}),
        ("invalid_cvv_12", {"credit_card_cvv": "12"}),
        ("invalid_month_13", {"credit_card_expiration_month": "13"}),
        ("empty_street", {"street_address": ""}),
        ("empty_exp_year", {"credit_card_expiration_year": ""}),
    ],
    ids=["zip_123", "cvv_12", "month_13", "empty_street", "empty_exp_year"],
)
def test_tc_sys_24_invalid_checkout_field_bounds_rejected(
    http_session, valid_product_id, field_case, overrides
):
    """[TC-SYS-24] Invalid field bounds (zip='123', cvv='12', month='13') are rejected."""
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    payload = _valid_checkout_payload()
    payload.update(overrides)

    resp = http_session.post(url_for("/cart/checkout"), data=payload, timeout=15)
    assert resp.status_code >= 400, f"Expected rejection for {field_case}"
    assert "Your order is complete!" not in resp.text

    cart = http_session.get(url_for("/cart"), timeout=10)
    assert valid_product_id in cart.text


@pytest.mark.fr("FR-06")
def test_tc_sys_24_valid_checkout_field_bounds_accepted(http_session, valid_product_id):
    """[TC-SYS-24] Valid boundary values (month='12', cvv='000') confirm the order."""
    assert _add_item(http_session, valid_product_id, 1).status_code in (200, 302, 303)
    payload = _valid_checkout_payload(exp_month=12)
    payload["credit_card_cvv"] = "000"

    resp = http_session.post(url_for("/cart/checkout"), data=payload, timeout=15)
    assert resp.status_code == 200
    assert "Your order is complete!" in resp.text

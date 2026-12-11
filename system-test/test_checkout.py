"""F6 Realizar pedido. Técnicas: partición de equivalencia y valores límite sobre los campos, tabla de
decisión sobre la aceptación del pago (marca de tarjeta x vigencia), transición de estados del carrito
(vacío -> con productos -> pedido -> vacío) y un escenario encadenado con fallo y recuperación."""
import pytest

from conftest import (MUG, PRODUCTS, SUNGLASSES, WATCH, close, convert, error_page, expected_cart_total,
                      expiry, order_page, valid_order)

VISA, MASTERCARD = "4111111111111111", "5555555555554444"
AMEX, DISCOVER, LUHN_INVALID = "378282246310005", "6011111111111117", "4432801561520455"


def with_items(shop, currency=None):
    if currency:
        shop.set_currency(currency)
    shop.add(SUNGLASSES, 2)
    shop.add(MUG, 1)
    return {SUNGLASSES: 2, MUG: 1}


def assert_rejected(shop, response, units, status=None):
    """Rechazo: página de error, ningún pedido y carrito intacto (el cobro no ocurrió)."""
    assert error_page(response)[0] and order_page(response.text) is None
    if status:
        assert response.status_code == status
    else:
        assert response.status_code >= 400
    assert shop.view_cart().units() == units


# ------------------------------------------------------------------ camino principal
@pytest.mark.fr("FR-17", "FR-18")
def test_valid_order_completes_with_total_and_empties_the_cart(shop):     # TC-SYS-25
    units = with_items(shop)
    response = shop.checkout()
    order = order_page(response.text)
    assert response.status_code == 200 and order is not None
    assert len(order["confirmation"]) >= 32 and order["tracking"]
    assert close(order["total_paid"], expected_cart_total(units), units=4)
    assert shop.view_cart().empty


@pytest.mark.fr("FR-17", "FR-20")
def test_mastercard_is_accepted(shop):                                    # TC-SYS-26
    with_items(shop)
    assert order_page(shop.checkout(credit_card_number=MASTERCARD).text) is not None


@pytest.mark.fr("FR-17", "FR-14", "FR-15")
def test_order_is_paid_in_the_selected_currency(shop):                    # TC-SYS-27
    units = with_items(shop, "EUR")
    order = order_page(shop.checkout().text)
    assert order and close(order["total_paid"], expected_cart_total(units, "EUR"), units=4)


@pytest.mark.fr("FR-21")
def test_confirmation_email_is_sent_exactly_once(shop, confirmation_emails):  # TC-SYS-28
    with_items(shop)
    address = valid_order()["email"]
    assert order_page(shop.checkout(email=address).text)
    assert confirmation_emails(address, wait=10) == 1


# ------------------------------------------------------------------ validación de campos (rechazo 422)
INVALID_FIELDS = [
    ("email", "plainaddress"), ("street_address", ""), ("zip_code", "123"),
    ("credit_card_expiration_month", "13"), ("credit_card_number", LUHN_INVALID),
    ("credit_card_cvv", "12"), ("credit_card_expiration_year", ""),
]


@pytest.mark.fr("FR-19")
@pytest.mark.parametrize("field, value", INVALID_FIELDS,
                         ids=[f"TC-SYS-{n}" for n in range(29, 29 + len(INVALID_FIELDS))])
def test_invalid_field_is_rejected_and_nothing_is_charged(shop, field, value):
    units = with_items(shop)
    response = shop.checkout(**{field: value})
    assert_rejected(shop, response, units, status=422)


VALID_BOUNDARIES = [("credit_card_expiration_month", "12"), ("credit_card_cvv", "000")]


@pytest.mark.fr("FR-19")
@pytest.mark.parametrize("field, value", VALID_BOUNDARIES, ids=["TC-SYS-36", "TC-SYS-37"])
def test_boundary_values_inside_the_valid_class_are_accepted(shop, field, value):
    with_items(shop)
    assert order_page(shop.checkout(**{field: value}).text) is not None


# ------------------------------------------------------------------ tabla de decisión del pago (marca x vigencia)
@pytest.mark.fr("FR-20")
def test_card_brand_other_than_visa_or_mastercard_is_rejected(shop):      # TC-SYS-38
    units = with_items(shop)
    response = shop.checkout(credit_card_number=AMEX)
    assert_rejected(shop, response, units)
    assert "VISA or MasterCard" in error_page(response)[1]


@pytest.mark.fr("FR-20")
@pytest.mark.parametrize("months_back, accepted", [(1, False), (0, True)],
                         ids=["TC-SYS-39", "TC-SYS-40"])
def test_card_expiry_boundary(shop, months_back, accepted):
    units = with_items(shop)
    year, month = expiry(months_back)
    response = shop.checkout(credit_card_expiration_year=str(year), credit_card_expiration_month=str(month))
    if accepted:
        assert order_page(response.text) is not None
    else:
        assert_rejected(shop, response, units)
        assert "expired" in error_page(response)[1]


# ------------------------------------------------------------------ transición inválida del carrito
@pytest.mark.fr("FR-22")
def test_checkout_with_an_empty_cart_is_rejected(shop):                   # TC-SYS-41
    response = shop.checkout()
    assert order_page(response.text) is None and response.status_code >= 400


# ------------------------------------------------------------------ escenario encadenado (API): fallo y recuperación
@pytest.mark.fr("FR-04", "FR-10", "FR-14", "FR-17", "FR-18", "FR-20")
def test_scenario_failed_payment_keeps_cart_then_retry_succeeds(shop):    # TC-SYS-42
    shop.set_currency("GBP")
    shop.add(WATCH, 1)
    shop.add(MUG, 3)
    units = {WATCH: 1, MUG: 3}
    failed = shop.checkout(credit_card_number=AMEX)
    assert_rejected(shop, failed, units)
    cart = shop.view_cart()
    assert close(cart.total, expected_cart_total(units, "GBP"), units=5)
    order = order_page(shop.checkout().text)
    assert order and close(order["total_paid"], expected_cart_total(units, "GBP"), units=5)
    assert shop.view_cart().empty


# ------------------------------------------------------------------ presentación del formulario de pago
@pytest.mark.fr("FR-23")
def test_expiration_month_selector_names_match_their_values(shop):         # TC-SYS-43
    import calendar
    shop.add(MUG, 1)
    from conftest import soup
    options = {o["value"]: o.text.strip() for o in
               soup(shop.get("/cart").text).select("select#credit_card_expiration_month option")}
    assert options == {str(n): calendar.month_name[n] for n in range(1, 13)}

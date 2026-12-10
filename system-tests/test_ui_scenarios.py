"""End-to-end UI scenarios through Selenium using the Page Object Model."""

from datetime import datetime

import pytest

from conftest import BASE_URL
from pages import CartPage, HomePage


@pytest.mark.fr("FR-01", "FR-03", "FR-04", "FR-06", "FR-08")
def test_u1_multi_currency_checkout_main_course(browser):
    """[U1] Main course: switch to EUR, inspect product & recommendations, add 2, checkout."""
    home = HomePage(browser, BASE_URL).open()

    home.select_currency("EUR")
    assert home.currency_icon_text() == "€"
    prices = home.product_prices()
    assert prices and all(p.startswith("€") for p in prices)

    product = home.open_first_product()
    assert product.title()
    assert product.price().startswith("€")
    assert product.has_recommendations()
    assert product.recommendations_heading() == "You May Also Like"

    cart = product.add_to_cart(quantity=2)
    assert cart.cart_count() == 2
    assert cart.item_count() == 1

    future_year = str(datetime.now().year + 1)
    cart.fill_checkout_form(
        email="u1.buyer@example.com",
        street_address="1600 Amphitheatre Parkway",
        zip_code="94043",
        city="Mountain View",
        state="CA",
        country="United States",
        card_number="4432801561520454",
        exp_month="12",
        exp_year=future_year,
        cvv="672",
    )
    order = cart.submit_order_expecting_success()
    assert "Your order is complete!" in order.heading_text()
    assert "Confirmation #" in order.confirmation_text()
    assert order.cart_count() == 0


@pytest.mark.fr("FR-01", "FR-04", "FR-05", "FR-07")
def test_u2_invalid_checkout_and_empty_cart_exception_course(browser):
    """[U2] Exception course: add 1 item, fail checkout with expired card, then Empty Cart."""
    home = HomePage(browser, BASE_URL).open()
    product = home.open_first_product()

    cart = product.add_to_cart(quantity=1)
    assert cart.cart_count() == 1

    now = datetime.now()
    # Select current year + January (expired in months 2..12); in January use invalid card number.
    card_number = "4432801561520454" if now.month > 1 else "1111111111111111"
    cart.fill_checkout_form(
        email="u2.buyer@example.com",
        street_address="1600 Amphitheatre Parkway",
        zip_code="94043",
        city="Mountain View",
        state="CA",
        country="United States",
        card_number=card_number,
        exp_month="1",
        exp_year=str(now.year),
        cvv="672",
    )
    error_text = cart.submit_order_expecting_error()
    assert "Uh, oh!" in error_text

    cart = CartPage(browser, BASE_URL).open()
    assert not cart.is_empty()
    assert cart.cart_count() == 1

    home_after_empty = cart.empty_cart()
    assert home_after_empty.cart_count() == 0

    cart_after_empty = home_after_empty.open_cart()
    assert cart_after_empty.is_empty()
    assert "Your shopping cart is empty!" in cart_after_empty.empty_heading_text()


@pytest.mark.fr("FR-01", "FR-04", "FR-07")
def test_u3_unsupported_card_brand_shows_error_in_ui(browser):
    """[U3] Exception course: Discover card is rejected in UI without confirming an order."""
    home = HomePage(browser, BASE_URL).open()
    product = home.open_first_product()

    cart = product.add_to_cart(quantity=1)
    assert cart.cart_count() == 1

    future_year = str(datetime.now().year + 1)
    cart.fill_checkout_form(
        email="u3.buyer@example.com",
        street_address="1600 Amphitheatre Parkway",
        zip_code="94043",
        city="Mountain View",
        state="CA",
        country="United States",
        card_number="6011111111111117",
        exp_month="12",
        exp_year=future_year,
        cvv="672",
    )
    error_text = cart.submit_order_expecting_error()
    assert "Uh, oh!" in error_text
    assert "Your order is complete!" not in browser.page_source

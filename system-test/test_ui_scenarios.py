"""Escenarios de extremo a extremo por la interfaz de usuario (Selenium + Page Object). Pocos y
representativos: cada uno encadena varias funcionalidades; la amplitud la da la capa HTTP."""
import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

from conftest import (BASE_URL, MUG, PRODUCTS, SUNGLASSES, SYMBOL, TANK_TOP, WATCH, close, convert,
                      expected_cart_total, expiry)
from pages import HomePage, OrderPage, Page


@pytest.mark.ui
@pytest.mark.fr("FR-01", "FR-02", "FR-04", "FR-07", "FR-09", "FR-10", "FR-17", "FR-18", "FR-21")
def test_u1_a_visitor_buys_sunglasses(browser):                            # TC-SYS-44 (flujo principal)
    home = HomePage(browser).open()
    assert home.product_ids() == set(PRODUCTS)
    assert close(home.price_of(SUNGLASSES), PRODUCTS[SUNGLASSES][1])
    cart_page = home.open_product(SUNGLASSES).add_to_cart(2)
    cart = cart_page.cart()
    assert cart.units() == {SUNGLASSES: 2} and cart.indicator == 2
    assert close(cart.total, expected_cart_total({SUNGLASSES: 2}), units=3)
    order = cart_page.place_order().completed()                            # datos por defecto del formulario
    assert order and order["tracking"] and close(order["total_paid"], expected_cart_total({SUNGLASSES: 2}), units=3)
    browser.get(f"{BASE_URL}/")                                            # nueva visita: el carrito quedó vacío
    assert Page(browser).indicator() == 0


@pytest.mark.ui
@pytest.mark.fr("FR-04", "FR-13", "FR-14", "FR-15", "FR-17", "FR-18", "FR-20")
def test_u2_currency_cart_failed_payment_and_recovery(browser):            # TC-SYS-45 (encadenado, error y recuperación)
    year, month = expiry(1)                                                # mes anterior (vencida)
    if year != expiry(0)[0]:
        pytest.skip("INCONCLUSIVE: en enero la lista de años de la interfaz no ofrece el año anterior")
    home = HomePage(browser).open()
    home.select_currency("EUR")
    assert close(home.price_of(MUG), convert(PRODUCTS[MUG][1], "EUR"))
    home.open_product(MUG).add_to_cart(1)
    home = HomePage(browser).open()
    cart_page = home.open_product(WATCH).add_to_cart(1)
    cart = cart_page.cart()
    assert cart.units() == {MUG: 1, WATCH: 1}
    assert close(cart.total, expected_cart_total({MUG: 1, WATCH: 1}, "EUR"), units=3)
    home = cart_page.empty()                                               # Vaciar carrito
    assert Page(browser).indicator() == 0
    cart_page = home.open_product(TANK_TOP).add_to_cart(3)
    cart_page.fill(credit_card_expiration_year=year, credit_card_expiration_month=month)
    failed = cart_page.place_order()
    assert failed.completed() is None and "expired" in failed.error()
    cart_page = Page(browser).go_to_cart()                                 # el carrito sigue intacto, en EUR
    assert cart_page.cart().units() == {TANK_TOP: 3}
    assert browser.find_element(By.CSS_SELECTOR, ".currency-icon").text.strip() == SYMBOL["EUR"]
    cart_page.fill(credit_card_expiration_year=expiry(-12)[0], credit_card_expiration_month=1)
    order = cart_page.place_order().completed()
    assert order and close(order["total_paid"], expected_cart_total({TANK_TOP: 3}, "EUR"), units=4)


@pytest.mark.ui
@pytest.mark.fr("FR-20")
def test_u3_unaccepted_card_brand_shows_an_error(browser):                 # TC-SYS-46 (curso de excepción)
    cart_page = HomePage(browser).open().open_product(MUG).add_to_cart(1)
    cart_page.fill(credit_card_number="6011111111111117")
    result = cart_page.place_order()
    assert result.completed() is None and "VISA or MasterCard" in result.error()


@pytest.mark.ui
@pytest.mark.fr("FR-23")
def test_u4_expiration_month_twelve_is_labelled_december(browser):         # TC-SYS-47 (presentación, navegador)
    cart_page = HomePage(browser).open().open_product(MUG).add_to_cart(1)
    select = Select(cart_page.css("select#credit_card_expiration_month"))
    option = next(o for o in select.options if o.get_attribute("value") == "12")
    assert option.text.strip() == "December"

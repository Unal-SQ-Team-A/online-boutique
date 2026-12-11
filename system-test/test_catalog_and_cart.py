"""F1 Consultar catálogo y producto, F2 Agregar al carrito, F3 Ver carrito, F4 Vaciar carrito.
Ampliación por la interfaz HTTP del sistema (la misma que usa el navegador): rápida y estable.
Cada prueba usa una sesión nueva (cookie propia) y por tanto un carrito propio."""
import pytest

from conftest import (MUG, PRODUCTS, SHIPPING_USD, SUNGLASSES, TANK_TOP, WATCH, Cart, close, convert,
                      error_page, expected_cart_total, money, soup)


# ------------------------------------------------------------------ F1 catálogo y producto
@pytest.mark.fr("FR-01")
def test_home_lists_every_product_with_name_and_usd_price(shop):          # TC-SYS-01
    s = soup(shop.home().text)
    shown = {c.select_one("a")["href"].rsplit("/", 1)[-1]:
             (c.select_one(".hot-product-card-name").text.strip(), money(c.select_one(".hot-product-card-price").text))
             for c in s.select(".hot-product-card")}
    assert shown == PRODUCTS


@pytest.mark.fr("FR-02")
def test_every_product_page_shows_name_description_price_and_add_button(shop):  # TC-SYS-02
    problems = []
    for product_id, (name, price) in PRODUCTS.items():
        response = shop.get(f"/product/{product_id}")
        s = soup(response.text)
        shown_price = s.select_one(".product-price")
        if (response.status_code != 200 or s.select_one(".product-info h2").text.strip() != name
                or shown_price is None or money(shown_price.text) != price
                or not s.select_one(".product-info p:not(.product-price)").text.strip()
                or s.select_one("button.cymbal-button-primary") is None
                or s.select_one("select#quantity") is None):
            problems.append(product_id)
    assert not problems


@pytest.mark.fr("FR-03")
def test_unknown_product_shows_an_error_and_no_product(shop):             # TC-SYS-03
    response = shop.get("/product/UNKNOWN000")
    is_error, _ = error_page(response)
    assert is_error and response.status_code >= 400
    assert soup(response.text).select_one("select#quantity") is None


# ------------------------------------------------------------------ F2 agregar al carrito
@pytest.mark.fr("FR-04", "FR-07")
@pytest.mark.parametrize("quantity", [1, 10], ids=["TC-SYS-04", "TC-SYS-05"])
def test_valid_quantities_are_added_and_shown(shop, quantity):           # límites inferior y superior
    response = shop.add(SUNGLASSES, quantity)
    assert response.status_code == 302 and response.headers["Location"].endswith("/cart")
    cart = shop.view_cart()
    assert cart.units() == {SUNGLASSES: quantity} and cart.indicator == quantity


@pytest.mark.fr("FR-05")
@pytest.mark.parametrize("quantity", ["0", "11", "abc"], ids=["TC-SYS-06", "TC-SYS-07", "TC-SYS-08"])
def test_invalid_quantities_are_rejected_and_cart_is_unchanged(shop, quantity):
    response = shop.add(SUNGLASSES, quantity)
    assert response.status_code == 422 and error_page(response)[0]
    assert shop.view_cart().empty


@pytest.mark.fr("FR-06", "FR-07")
def test_adding_the_same_product_accumulates_quantity(shop):              # TC-SYS-09
    shop.add(SUNGLASSES, 2)
    shop.add(SUNGLASSES, 3)
    cart = shop.view_cart()
    assert cart.units() == {SUNGLASSES: 5} and cart.indicator == 5


@pytest.mark.fr("FR-06")
def test_accumulation_beyond_ten_units_is_accepted(shop):                 # TC-SYS-10 (adivinanza de errores)
    shop.add(MUG, 10)
    shop.add(MUG, 10)
    assert shop.view_cart().units() == {MUG: 20}


@pytest.mark.fr("FR-08")
def test_carts_are_independent_per_session(shop):                         # TC-SYS-11
    from conftest import Shop
    other = Shop()
    shop.add(WATCH, 1)
    assert shop.session_id != other.session_id
    assert other.view_cart().empty and shop.view_cart().units() == {WATCH: 1}


# ------------------------------------------------------------------ F3 ver carrito
@pytest.mark.fr("FR-09")
def test_cart_line_shows_name_sku_quantity_and_subtotal(shop):            # TC-SYS-12
    shop.add(TANK_TOP, 3)
    line = shop.view_cart().lines[TANK_TOP]
    assert line["name"] == "Tank Top" and line["qty"] == 3
    assert close(line["subtotal"], PRODUCTS[TANK_TOP][1] * 3, units=3)


@pytest.mark.fr("FR-10")
def test_cart_shipping_and_total(shop):                                   # TC-SYS-13
    shop.add(SUNGLASSES, 2)
    shop.add(WATCH, 1)
    cart = shop.view_cart()
    assert close(cart.shipping, SHIPPING_USD)
    assert close(cart.total, expected_cart_total({SUNGLASSES: 2, WATCH: 1}), units=4)


@pytest.mark.fr("FR-11")
def test_empty_cart_shows_message_and_no_checkout(shop):                  # TC-SYS-14
    response = shop.get("/cart")
    cart = Cart(response.text)
    assert "Your shopping cart is empty!" in response.text
    assert cart.empty and not cart.has_checkout_form and cart.total is None and cart.indicator == 0


@pytest.mark.fr("FR-12")
def test_cart_persists_across_visits_of_the_same_session(shop):           # TC-SYS-15
    shop.add(MUG, 4)
    shop.view_cart()
    assert shop.revisit().view_cart().units() == {MUG: 4}


@pytest.mark.fr("FR-09", "FR-10", "FR-14")
def test_cart_total_in_yen_after_changing_currency_with_items(shop):      # TC-SYS-16
    shop.add(MUG, 2)
    shop.add(SUNGLASSES, 1)
    shop.set_currency("JPY")
    cart = shop.view_cart()
    assert close(cart.shipping, convert(SHIPPING_USD, "JPY"))
    assert close(cart.total, expected_cart_total({MUG: 2, SUNGLASSES: 1}, "JPY"), units=4)


# ------------------------------------------------------------------ F4 vaciar carrito
@pytest.mark.fr("FR-13", "FR-07")
def test_empty_cart_removes_every_item_and_returns_home(shop):            # TC-SYS-17
    shop.add(SUNGLASSES, 2)
    shop.add(MUG, 1)
    response = shop.empty()
    assert response.status_code == 302 and response.headers["Location"] == "/"
    cart = shop.view_cart()
    assert cart.empty and cart.indicator == 0


@pytest.mark.fr("FR-13")
def test_emptying_an_empty_cart_is_harmless(shop):                        # TC-SYS-18
    response = shop.empty()
    assert response.status_code == 302 and shop.view_cart().empty

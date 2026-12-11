"""F5 Cambiar moneda: partición de equivalencia sobre el código (ofrecido / ISO válido no ofrecido /
inválido) y verificación de precios contra las tasas publicadas (oráculo independiente)."""
import pytest

from conftest import (MUG, OFFERED, PRODUCTS, SHIPPING_USD, SUNGLASSES, SYMBOL, close, convert,
                      error_page, money, soup)


def home_prices(shop):
    s = soup(shop.home().text)
    return {c.select_one("a")["href"].rsplit("/", 1)[-1]: c.select_one(".hot-product-card-price").text.strip()
            for c in s.select(".hot-product-card")}


@pytest.mark.fr("FR-14", "FR-15")
@pytest.mark.parametrize("currency", ["USD", "EUR", "JPY"], ids=["TC-SYS-19", "TC-SYS-20", "TC-SYS-21"])
def test_selected_currency_applies_to_every_price_and_persists(shop, currency):
    response = shop.set_currency(currency)
    assert response.status_code == 302
    # catálogo
    prices = home_prices(shop)
    for product_id, (_, usd) in PRODUCTS.items():
        assert prices[product_id].startswith(SYMBOL[currency])
        assert close(money(prices[product_id]), convert(usd, currency)), (currency, product_id)
    # producto y carrito en la misma sesión (persistencia de la elección)
    product = soup(shop.get(f"/product/{SUNGLASSES}").text).select_one(".product-price").text
    assert close(money(product), convert(PRODUCTS[SUNGLASSES][1], currency))
    shop.add(MUG, 2)
    cart = shop.view_cart()
    assert close(cart.lines[MUG]["subtotal"], convert(PRODUCTS[MUG][1], currency) * 2, units=2)
    assert close(cart.shipping, convert(SHIPPING_USD, currency))
    if currency != "USD":                      # la conversión debe cambiar el valor, no solo el símbolo
        assert money(product) != PRODUCTS[SUNGLASSES][1], f"{currency} muestra el mismo valor que USD"


@pytest.mark.fr("FR-16")
@pytest.mark.parametrize("code", ["XYZ", "", "AUD"], ids=["TC-SYS-22", "TC-SYS-23", "TC-SYS-24"])
def test_currency_not_offered_is_rejected_and_currency_is_unchanged(shop, code):
    response = shop.set_currency(code)
    assert response.status_code == 422 and error_page(response)[0]
    assert home_prices(shop)[SUNGLASSES].startswith("$") and money(home_prices(shop)[SUNGLASSES]) == PRODUCTS[SUNGLASSES][1]

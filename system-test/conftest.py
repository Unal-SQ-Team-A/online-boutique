"""Entorno, oráculos independientes, clientes y trazabilidad de las pruebas de sistema.

El sistema bajo prueba (Online Boutique) se trata como caja negra: el estímulo entra por el
frontend (HTTP en http://localhost:8080) y se observa en su frontera (páginas, códigos HTTP y
mensajes al sistema externo de correo). Nada aquí inspecciona el interior de los servicios.
"""
import csv
import os
import re
import subprocess
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
import requests
from bs4 import BeautifulSoup
from selenium import webdriver

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")          # punto de entrada
COMPOSE_FILE = os.environ.get("COMPOSE_FILE_PATH", str(Path(__file__).with_name("docker-compose.yml")))
READY_TIMEOUT = int(os.environ.get("READY_TIMEOUT", "120"))
REPORTS = Path(__file__).with_name("reports")

# ---------------------------------------------------------------------------------------------
# Datos de referencia (oráculo independiente del sistema): catálogo y tasas, copiados de los
# datos publicados del repositorio (productcatalogservice/products.json, currencyservice/data).
# ---------------------------------------------------------------------------------------------
PRODUCTS = {                       # id: (nombre, precio en USD)
    "OLJCESPC7Z": ("Sunglasses", Decimal("19.99")),
    "66VCHSJNUP": ("Tank Top", Decimal("18.99")),
    "1YMWWN1N4O": ("Watch", Decimal("109.99")),
    "L9ECAV7KIM": ("Loafers", Decimal("89.99")),
    "2ZYFJ3GM2N": ("Hairdryer", Decimal("24.99")),
    "0PUK6V6EV0": ("Candle Holder", Decimal("18.99")),
    "LS4PSXUNUM": ("Salt & Pepper Shakers", Decimal("18.49")),
    "9SIQT8TOJO": ("Bamboo Glass Jar", Decimal("5.49")),
    "6E92ZMYYFZ": ("Mug", Decimal("8.99")),
}
SUNGLASSES, TANK_TOP, WATCH, MUG = "OLJCESPC7Z", "66VCHSJNUP", "1YMWWN1N4O", "6E92ZMYYFZ"

RATES = {  # unidades de cada moneda por 1 EUR
    "EUR": Decimal("1.0"), "USD": Decimal("1.1305"), "JPY": Decimal("126.40"),
    "GBP": Decimal("0.85970"), "TRY": Decimal("6.1247"), "CAD": Decimal("1.5128"),
    "AUD": Decimal("1.6072"),
}
OFFERED = ["USD", "EUR", "JPY", "GBP", "TRY", "CAD"]
SYMBOL = {"USD": "$", "CAD": "$", "JPY": "¥", "EUR": "€", "TRY": "₺", "GBP": "£"}
SHIPPING_USD = Decimal("8.99")
TOLERANCE = Decimal("0.01")        # el redondeo no está especificado: se tolera 1 centavo por operación


def convert(usd, currency):
    """USD -> moneda, vía EUR (así lo describe el contrato de tasas del servicio de monedas)."""
    return usd / RATES["USD"] * RATES[currency]


def money(text):
    """'$1,19.99' / '¥2235.14' -> Decimal."""
    return Decimal(re.sub(r"[^\d.]", "", text))


def close(observed, expected, units=1):
    return abs(observed - expected) <= TOLERANCE * units


def now_utc():
    return datetime.now(timezone.utc)


def expiry(months_back):
    """(año, mes) relativo al mes actual en UTC (zona del contenedor de pago)."""
    now = now_utc()
    index = now.year * 12 + (now.month - 1) - months_back
    return index // 12, index % 12 + 1


def valid_order(**overrides):
    year, _ = expiry(-12)                      # un año adelante: nunca vencida
    data = {
        "email": f"cliente-{uuid.uuid4().hex[:8]}@example.com",   # único por prueba (oráculo del correo)
        "street_address": "1600 Amphitheatre Parkway", "zip_code": "94043", "city": "Mountain View",
        "state": "CA", "country": "United States", "credit_card_number": "4432801561520454",
        "credit_card_expiration_month": "1", "credit_card_expiration_year": str(year),
        "credit_card_cvv": "672",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------------------------
# Criterio de entrada: si el sistema no responde, el veredicto es INCONCLUSO (skip), no fallo.
# ---------------------------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def system_available():
    deadline, last = time.time() + READY_TIMEOUT, None
    while time.time() < deadline:
        try:
            reply = requests.get(f"{BASE_URL}/", timeout=5)
            if reply.status_code == 200 and "Online Boutique" in reply.text:   # no basta un 200 de otra aplicación
                return
            last = "respuesta de otra aplicación"
        except requests.RequestException as error:
            last = type(error).__name__
        time.sleep(3)                                  # espera por condición observable, con tope
    pytest.skip(f"INCONCLUSIVE: el sistema no está disponible en {BASE_URL} ({last or 'respuesta no 200'})")


# ---------------------------------------------------------------------------------------------
# Cliente de la interfaz HTTP del sistema (la misma que usa el navegador). Una sesión nueva por
# prueba = cookie shop_session-id nueva = carrito propio: las pruebas no comparten datos.
# ---------------------------------------------------------------------------------------------
class Shop:
    def __init__(self):
        self.http = requests.Session()
        self.http.get(f"{BASE_URL}/")                  # el sistema asigna la sesión en la primera visita

    def revisit(self):
        """Nueva visita del mismo navegador: otra conexión, misma cookie de sesión."""
        clone = Shop.__new__(Shop)
        clone.http = requests.Session()
        clone.http.cookies.update(self.http.cookies)
        return clone

    @property
    def session_id(self):
        return self.http.cookies.get("shop_session-id")

    def get(self, path):
        return self.http.get(f"{BASE_URL}{path}", allow_redirects=False)

    def post(self, path, data):
        return self.http.post(f"{BASE_URL}{path}", data=data, allow_redirects=False)

    def add(self, product_id, quantity):
        return self.post("/cart", {"product_id": product_id, "quantity": quantity})

    def empty(self):
        return self.post("/cart/empty", {})

    def set_currency(self, code):
        return self.post("/setCurrency", {"currency_code": code})

    def checkout(self, **overrides):
        return self.post("/cart/checkout", valid_order(**overrides))

    def view_cart(self):
        return Cart(self.get("/cart").text)

    def home(self):
        return self.get("/")


def soup(html):
    return BeautifulSoup(html, "html.parser")


class Cart:
    """Lo observable de la página del carrito."""
    def __init__(self, html):
        s = soup(html)
        self.empty = s.select_one(".empty-cart-section") is not None
        self.indicator = int(s.select_one(".cart-size-circle").text) if s.select_one(".cart-size-circle") else 0
        self.lines = {}
        for row in s.select(".cart-summary-item-row"):
            sku = re.search(r"SKU #(\S+)", row.get_text(" ", strip=True)).group(1)
            qty = int(re.search(r"Quantity:\s*(\d+)", row.get_text(" ", strip=True)).group(1))
            self.lines[sku] = {"name": row.select_one("h4").text.strip(), "qty": qty,
                               "subtotal": money(row.select_one("strong").text)}
        ship, total = s.select_one(".cart-summary-shipping-row .text-right"), s.select_one(".cart-summary-total-row .text-right")
        self.shipping = money(ship.text) if ship else None
        self.total = money(total.text) if total else None
        self.has_checkout_form = s.select_one("form.cart-checkout-form") is not None

    def units(self):
        return {sku: line["qty"] for sku, line in self.lines.items()}


def error_page(response):
    s = soup(response.text)
    pre = s.select_one("pre")
    return ("Uh, oh!" in response.text, pre.get_text(" ", strip=True) if pre else "")


def order_page(html):
    text = soup(html).get_text(" ", strip=True)
    if "Your order is complete!" not in text:
        return None
    return {"confirmation": re.search(r"Confirmation #\s*(\S+)", text).group(1),
            "tracking": re.search(r"Tracking #\s*(\S+)", text).group(1),
            "total_paid": money(re.search(r"Total Paid\s*(\S+)", text).group(1))}


def expected_cart_total(units, currency="USD"):
    subtotal = sum(convert(PRODUCTS[sku][1], currency) * qty for sku, qty in units.items())
    return subtotal + convert(SHIPPING_USD, currency)


# ---------------------------------------------------------------------------------------------
# Mensajes al sistema externo de correo (punto de observación): el servicio de correo del
# despliegue es un sustituto que registra cada solicitud recibida.
# ---------------------------------------------------------------------------------------------
@pytest.fixture
def confirmation_emails():
    def sent_to(address, wait=0):
        deadline = time.time() + wait
        while True:
            try:
                out = subprocess.run(
                    ["docker", "compose", "-f", COMPOSE_FILE, "logs", "--no-color", "--no-log-prefix", "emailservice"],
                    capture_output=True, text=True, timeout=30, check=True).stdout
            except (OSError, subprocess.SubprocessError):
                pytest.skip("INCONCLUSIVE: el registro del servicio de correo no es observable en este entorno")
            count = out.count(f"confirmation email to {address} has been received")
            if count or time.time() >= deadline:
                return count
            time.sleep(1)
    return sent_to


@pytest.fixture
def shop():
    return Shop()


@pytest.fixture
def browser():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1400,1200")
    options.page_load_strategy = "eager"               # no esperar fuentes/CSS externos (CDN)
    driver = webdriver.Chrome(options=options)         # Selenium Manager obtiene el driver
    yield driver
    driver.quit()


# ---------------------------------------------------------------------------------------------
# Trazabilidad: requisito -> pruebas -> veredictos (skipped = inconcluso).
# ---------------------------------------------------------------------------------------------
RESULTS = defaultdict(list)
VERDICT = {"passed": "PASS", "failed": "FAIL", "skipped": "INCONCLUSIVE"}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    marker = item.get_closest_marker("fr")
    if marker and (report.when == "call" or (report.when == "setup" and report.skipped)):
        for requirement in marker.args:
            RESULTS[requirement].append((item.nodeid.split("::", 1)[1], VERDICT[report.outcome]))


def pytest_terminal_summary(terminalreporter):
    REPORTS.mkdir(exist_ok=True)
    terminalreporter.section("traceability")
    with open(REPORTS / "traceability.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["requirement", "test", "verdict"])
        for requirement in sorted(RESULTS):
            outcomes = [v for _, v in RESULTS[requirement]]
            summary = ", ".join(f"{outcomes.count(v)} {v}" for v in ("PASS", "FAIL", "INCONCLUSIVE") if v in outcomes)
            terminalreporter.write_line(f"{requirement} {len(outcomes):>3} tests  {summary}")
            for test, verdict in RESULTS[requirement]:
                writer.writerow([requirement, test, verdict])

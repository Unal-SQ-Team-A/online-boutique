"""Page Objects: la mecánica de la interfaz (selectores y esperas) vive aquí; las pruebas hablan en
términos de intención (productos, carrito, pedido). Las esperas son por condición observable."""
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from conftest import BASE_URL, SYMBOL, Cart, money, order_page


class Page:
    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout=15)

    def css(self, selector):
        return self.driver.find_element(By.CSS_SELECTOR, selector)

    def indicator(self):
        found = self.driver.find_elements(By.CSS_SELECTOR, ".cart-size-circle")
        return int(found[0].text) if found else 0

    def select_currency(self, code):
        old_page = self.driver.find_element(By.TAG_NAME, "html")
        Select(self.css("select[name=currency_code]")).select_by_value(code)   # envía el formulario
        self.wait.until(EC.staleness_of(old_page))
        self.wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".currency-icon").text.strip() == SYMBOL[code])
        return self

    def go_to_cart(self):
        self.css("a.cart-link[href$='/cart']").click()
        self.wait.until(EC.url_contains("/cart"))
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".cart-summary-section, .empty-cart-section"))
        return CartPage(self.driver)


class HomePage(Page):
    def open(self):
        self.driver.get(f"{BASE_URL}/")
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".hot-product-card")))
        return self

    def product_ids(self):
        return {a.get_attribute("href").rsplit("/", 1)[-1]
                for a in self.driver.find_elements(By.CSS_SELECTOR, ".hot-product-card a")}

    def price_of(self, product_id):
        card = self.css(f".hot-product-card a[href$='/product/{product_id}']").find_element(By.XPATH, "./ancestor::div[contains(@class,'hot-product-card')][1]")
        return money(card.find_element(By.CSS_SELECTOR, ".hot-product-card-price").text)

    def open_product(self, product_id):
        self.css(f".hot-product-card a[href$='/product/{product_id}']").click()
        self.wait.until(EC.presence_of_element_located((By.ID, "quantity")))
        return ProductPage(self.driver)


class ProductPage(Page):
    def add_to_cart(self, quantity):
        Select(self.css("select#quantity")).select_by_visible_text(str(quantity))
        self.css(".product-wrapper form button[type=submit]").click()
        self.wait.until(EC.url_contains("/cart"))
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".cart-summary-section, .empty-cart-section"))
        return CartPage(self.driver)

    def open_home(self):
        self.css("a.navbar-brand").click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".hot-product-card")))
        return HomePage(self.driver)


class CartPage(Page):
    def cart(self):
        return Cart(self.driver.page_source)

    def empty(self):
        self.css(".cart-summary-empty-cart-button").click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".hot-product-card")))
        return HomePage(self.driver)

    def fill(self, **fields):
        for name, value in fields.items():
            element = self.driver.find_element(By.ID, name)
            if element.tag_name == "select":
                Select(element).select_by_value(str(value))
            else:
                element.clear()
                element.send_keys(value)
        return self

    def place_order(self):
        self.css(".cart-checkout-form button[type=submit]").click()
        self.wait.until(lambda d: d.find_elements(By.CSS_SELECTOR, ".order-complete-section")
                        or d.find_elements(By.XPATH, "//h1[text()='Uh, oh!']"))
        return OrderPage(self.driver)


class OrderPage(Page):
    def completed(self):
        return order_page(self.driver.page_source)

    def error(self):
        found = self.driver.find_elements(By.CSS_SELECTOR, "pre")
        return found[0].text if found else None

    def continue_shopping(self):
        self.css(".order-complete-section a.cymbal-button-primary").click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".hot-product-card")))
        return HomePage(self.driver)

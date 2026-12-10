"""Page Object Model for Online Boutique UI (mechanics isolated from test intent)."""

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


class BasePage:
    """Shared header navigation and synchronization primitives."""

    CURRENCY_SELECT = (By.CSS_SELECTOR, "#currency_form select[name='currency_code']")
    CURRENCY_ICON = (By.CSS_SELECTOR, "span.currency-icon")
    CART_LINK = (By.CSS_SELECTOR, "a.cart-link[href$='/cart']")
    CART_SIZE_BADGE = (By.CSS_SELECTOR, "a.cart-link span.cart-size-circle")
    ERROR_HEADING = (By.CSS_SELECTOR, "main h1")
    ERROR_DETAILS = (By.CSS_SELECTOR, "main pre")

    def __init__(self, driver, base_url: str, timeout: int = 10):
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.wait = WebDriverWait(driver, timeout=timeout)

    def cart_count(self) -> int:
        """Return the visible cart badge count, or 0 when the badge is absent."""
        badges = self.driver.find_elements(*self.CART_SIZE_BADGE)
        if not badges:
            return 0
        text = badges[0].text.strip()
        return int(text) if text.isdigit() else 0

    def open_cart(self) -> "CartPage":
        """Click the header cart link and wait for the cart page to load."""
        self.wait.until(EC.element_to_be_clickable(self.CART_LINK)).click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "main.cart-sections")))
        return CartPage(self.driver, self.base_url)

    def select_currency(self, currency_code: str) -> None:
        """Change the active currency via the header selector and wait for reload."""
        old_html = self.driver.find_element(By.TAG_NAME, "html")
        dropdown = self.wait.until(EC.presence_of_element_located(self.CURRENCY_SELECT))
        Select(dropdown).select_by_value(currency_code)
        self.wait.until(EC.staleness_of(old_html))
        self.wait.until(
            lambda d: Select(d.find_element(*self.CURRENCY_SELECT))
            .first_selected_option.get_attribute("value")
            == currency_code
        )

    def currency_icon_text(self) -> str:
        """Return the active currency symbol shown in the header."""
        return self.wait.until(EC.visibility_of_element_located(self.CURRENCY_ICON)).text.strip()

    def error_message(self) -> str:
        """Wait for and return the visible error page message."""
        heading = self.wait.until(EC.visibility_of_element_located(self.ERROR_HEADING)).text.strip()
        details = self.wait.until(EC.visibility_of_element_located(self.ERROR_DETAILS)).text.strip()
        return f"{heading}: {details}"


class HomePage(BasePage):
    """Home catalog page (/)."""

    PRODUCT_CARDS = (By.CSS_SELECTOR, ".hot-product-card")
    PRODUCT_LINK = (By.CSS_SELECTOR, ".hot-product-card a[href*='/product/']")
    PRODUCT_PRICE = (By.CSS_SELECTOR, ".hot-product-card-price")

    def open(self) -> "HomePage":
        self.driver.get(f"{self.base_url}/")
        self.wait.until(EC.presence_of_element_located(self.PRODUCT_CARDS))
        return self

    def product_prices(self) -> list[str]:
        """Return all displayed product price strings on the home catalog."""
        return [el.text.strip() for el in self.driver.find_elements(*self.PRODUCT_PRICE)]

    def open_first_product(self) -> "ProductPage":
        """Open the first product card from the catalog."""
        self.wait.until(EC.element_to_be_clickable(self.PRODUCT_LINK)).click()
        self.wait.until(EC.presence_of_element_located(ProductPage.QUANTITY_SELECT))
        return ProductPage(self.driver, self.base_url)


class ProductPage(BasePage):
    """Product detail page (/product/<id>)."""

    TITLE = (By.CSS_SELECTOR, ".product-wrapper h2")
    PRICE = (By.CSS_SELECTOR, ".product-price")
    QUANTITY_SELECT = (By.ID, "quantity")
    ADD_TO_CART_BUTTON = (By.CSS_SELECTOR, "form[action$='/cart'] button[type='submit']")
    RECOMMENDATIONS_SECTION = (By.CSS_SELECTOR, "section.recommendations")
    RECOMMENDATIONS_HEADING = (By.CSS_SELECTOR, "section.recommendations h2")
    RECOMMENDED_ITEMS = (By.CSS_SELECTOR, "section.recommendations a[href*='/product/']")

    def title(self) -> str:
        return self.wait.until(EC.visibility_of_element_located(self.TITLE)).text.strip()

    def price(self) -> str:
        return self.wait.until(EC.visibility_of_element_located(self.PRICE)).text.strip()

    def has_recommendations(self) -> bool:
        """Return True when the recommendations section is visible with at least one item."""
        try:
            section = self.wait.until(
                EC.visibility_of_element_located(self.RECOMMENDATIONS_SECTION)
            )
            items = section.find_elements(By.CSS_SELECTOR, "a[href*='/product/']")
            return len(items) > 0
        except NoSuchElementException:
            return False

    def recommendations_heading(self) -> str:
        return self.wait.until(
            EC.visibility_of_element_located(self.RECOMMENDATIONS_HEADING)
        ).text.strip()

    def add_to_cart(self, quantity: int = 1) -> "CartPage":
        """Select quantity, submit Add To Cart, and wait for the cart page."""
        dropdown = self.wait.until(EC.presence_of_element_located(self.QUANTITY_SELECT))
        Select(dropdown).select_by_visible_text(str(quantity))
        self.wait.until(EC.element_to_be_clickable(self.ADD_TO_CART_BUTTON)).click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "main.cart-sections")))
        return CartPage(self.driver, self.base_url)


class CartPage(BasePage):
    """Shopping cart and checkout page (/cart)."""

    EMPTY_SECTION = (By.CSS_SELECTOR, "section.empty-cart-section")
    EMPTY_HEADING = (By.CSS_SELECTOR, "section.empty-cart-section h3")
    ITEM_ROWS = (By.CSS_SELECTOR, ".cart-summary-item-row")
    EMPTY_CART_BUTTON = (By.CSS_SELECTOR, "button.cart-summary-empty-cart-button")
    CHECKOUT_FORM = (By.CSS_SELECTOR, "form.cart-checkout-form")
    PLACE_ORDER_BUTTON = (By.CSS_SELECTOR, "form.cart-checkout-form button[type='submit']")

    def open(self) -> "CartPage":
        self.driver.get(f"{self.base_url}/cart")
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "main.cart-sections")))
        return self

    def is_empty(self) -> bool:
        return bool(self.driver.find_elements(*self.EMPTY_SECTION))

    def empty_heading_text(self) -> str:
        return self.wait.until(EC.visibility_of_element_located(self.EMPTY_HEADING)).text.strip()

    def item_count(self) -> int:
        return len(self.driver.find_elements(*self.ITEM_ROWS))

    def empty_cart(self) -> "HomePage":
        """Click Empty Cart and wait for the redirect to the home page."""
        self.wait.until(EC.element_to_be_clickable(self.EMPTY_CART_BUTTON)).click()
        self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "main.home")))
        return HomePage(self.driver, self.base_url)

    def fill_checkout_form(
        self,
        email: str,
        street_address: str,
        zip_code: str,
        city: str,
        state: str,
        country: str,
        card_number: str,
        exp_month: str,
        exp_year: str,
        cvv: str,
    ) -> None:
        """Populate every checkout form input and dropdown."""
        self.wait.until(EC.presence_of_element_located(self.CHECKOUT_FORM))
        text_fields = {
            "email": email,
            "street_address": street_address,
            "zip_code": zip_code,
            "city": city,
            "state": state,
            "country": country,
            "credit_card_number": card_number,
            "credit_card_cvv": cvv,
        }
        for field_id, value in text_fields.items():
            element = self.driver.find_element(By.ID, field_id)
            element.clear()
            element.send_keys(value)

        Select(self.driver.find_element(By.ID, "credit_card_expiration_month")).select_by_value(
            str(exp_month)
        )
        Select(self.driver.find_element(By.ID, "credit_card_expiration_year")).select_by_value(
            str(exp_year)
        )

    def submit_order_expecting_success(self) -> "OrderConfirmationPage":
        """Submit checkout and wait for the order confirmation view."""
        self.wait.until(EC.element_to_be_clickable(self.PLACE_ORDER_BUTTON)).click()
        self.wait.until(
            EC.visibility_of_element_located(OrderConfirmationPage.COMPLETE_SECTION)
        )
        return OrderConfirmationPage(self.driver, self.base_url)

    def submit_order_expecting_error(self) -> str:
        """Submit checkout and wait for the error boundary view."""
        self.wait.until(EC.element_to_be_clickable(self.PLACE_ORDER_BUTTON)).click()
        return self.error_message()


class OrderConfirmationPage(BasePage):
    """Order confirmation page rendered after POST /cart/checkout."""

    COMPLETE_SECTION = (By.CSS_SELECTOR, "section.order-complete-section")
    HEADING = (By.CSS_SELECTOR, "section.order-complete-section h3")

    def heading_text(self) -> str:
        return self.wait.until(EC.visibility_of_element_located(self.HEADING)).text.strip()

    def confirmation_text(self) -> str:
        return self.wait.until(
            EC.visibility_of_element_located(self.COMPLETE_SECTION)
        ).text.strip()

"""System-level test configuration, entry criterion, isolated clients, and traceability."""

import os
import re
from collections import defaultdict
from urllib.parse import urljoin

import pytest
import requests
from bs4 import BeautifulSoup
from selenium import webdriver

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080").rstrip("/")


def url_for(path: str) -> str:
    """Build an absolute URL against the system entry point."""
    return urljoin(f"{BASE_URL}/", path.lstrip("/"))


@pytest.fixture(scope="session", autouse=True)
def system_available():
    """Entry criterion: if the deployed system is unreachable, report INCONCLUSIVE (skipped)."""
    try:
        requests.get(url_for("/"), timeout=5).raise_for_status()
    except requests.RequestException as error:
        pytest.skip(
            f"INCONCLUSIVE: the system is not available at {BASE_URL} ({type(error).__name__})"
        )


@pytest.fixture
def http_session():
    """Isolated HTTP client per test case with clean cookies and session state."""
    with requests.Session() as session:
        yield session


@pytest.fixture
def catalog_product_ids(http_session):
    """Discover valid product IDs from the home catalog page (black-box)."""
    response = http_session.get(url_for("/"), timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    ids = []
    for link in soup.select(".hot-product-card a[href*='/product/']"):
        match = re.search(r"/product/([^/?#]+)", link["href"])
        if match and match.group(1) not in ids:
            ids.append(match.group(1))
    assert ids, "Expected at least one product link on the home catalog page"
    return ids


@pytest.fixture
def valid_product_id(catalog_product_ids):
    """Return a valid product ID observed on the home page."""
    return catalog_product_ids[0]


@pytest.fixture
def browser():
    """Isolated headless Chrome browser per UI scenario via Selenium Manager."""
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    driver = webdriver.Chrome(options=options)
    try:
        yield driver
    finally:
        driver.quit()


# --- Traceability matrix: requirement -> tests -> verdicts ------------------

VERDICTS = defaultdict(list)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Record the verdict of each test against every FR marker it declares."""
    report = (yield).get_result()
    marker = item.get_closest_marker("fr")
    if marker and (report.when == "call" or (report.when == "setup" and report.skipped)):
        for requirement in marker.args:
            VERDICTS[requirement].append(report.outcome)


def pytest_terminal_summary(terminalreporter):
    """Print the FR traceability matrix at the end of the pytest run."""
    terminalreporter.section("traceability")
    for requirement in sorted(VERDICTS):
        outcomes = VERDICTS[requirement]
        counts = ", ".join(
            f"{outcomes.count(o)} {o}"
            for o in ("passed", "failed", "skipped")
            if o in outcomes
        )
        terminalreporter.write_line(f"{requirement}  {len(outcomes):>2} tests  {counts}")

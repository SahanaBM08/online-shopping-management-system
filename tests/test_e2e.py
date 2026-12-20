"""Real-browser end-to-end tests for ShopSphere."""
import re
import time

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture
def browser_page():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        yield page
        browser.close()


def _login_customer(page, base):
    page.goto(base + "/auth/login")
    page.wait_for_load_state("networkidle")
    page.fill("input[name='email']", "customer@shopsphere.com")
    page.fill("input[name='password']", "Customer@123")
    page.click("button:has-text('Sign in')")
    page.wait_for_load_state("networkidle")
    time.sleep(0.5)


def _login_admin(page, base):
    page.goto(base + "/auth/admin/login")
    page.wait_for_load_state("networkidle")
    page.fill("input[name='email']", "admin@shopsphere.com")
    page.fill("input[name='password']", "Admin@123")
    page.click("button:has-text('Sign in to admin panel')")
    page.wait_for_load_state("networkidle")
    time.sleep(0.5)


def test_e2e_customer_adds_to_cart_and_checks_out(live_server, browser_page):
    page = browser_page
    base = live_server
    _login_customer(page, base)

    page.goto(base + "/products")
    page.wait_for_load_state("networkidle")
    page.locator("button", has_text="Add to cart").first.click()
    page.wait_for_load_state("networkidle")

    page.goto(base + "/cart")
    page.wait_for_load_state("networkidle")
    assert "cart" in page.url

    page.goto(base + "/checkout")
    page.wait_for_load_state("networkidle")
    page.fill("#address_line", "12 E2E Test Street")
    page.fill("#city", "TestCity")
    page.fill("#state", "TestState")
    page.fill("#pin_code", "560001")
    page.fill("#phone", "9876543210")
    page.click("button:has-text('Place order')")
    page.wait_for_load_state("networkidle")
    time.sleep(0.5)
    assert "confirmation" in page.url, page.url
    assert "Order placed" in page.content() or "Order" in page.content()


def test_e2e_admin_updates_order_status(live_server, browser_page):
    page = browser_page
    base = live_server
    _login_customer(page, base)

    page.goto(base + "/products")
    page.wait_for_load_state("networkidle")
    page.locator("button", has_text="Add to cart").first.click()
    page.wait_for_load_state("networkidle")

    page.goto(base + "/checkout")
    page.wait_for_load_state("networkidle")
    page.fill("#address_line", "99 Admin Test Street")
    page.fill("#city", "AdminCity")
    page.fill("#state", "AdminState")
    page.fill("#pin_code", "560002")
    page.fill("#phone", "9123456789")
    page.click("button:has-text('Place order')")
    page.wait_for_load_state("networkidle")
    time.sleep(0.5)
    m = re.search(r"/order/confirmation/(\d+)", page.url)
    assert m, page.url
    order_id = m.group(1)

    page.goto(base + "/auth/logout")
    page.wait_for_load_state("networkidle")

    _login_admin(page, base)
    assert "/admin" in page.url, page.url

    page.goto(base + "/admin/order/" + order_id)
    page.wait_for_load_state("networkidle")
    page.select_option("#nextStatus", "Confirmed")
    page.click("button:has-text('Update status')")
    # confirm modal
    page.click("#confirmModalBtn")
    page.wait_for_load_state("networkidle")
    time.sleep(0.5)
    assert "Confirmed" in page.content()

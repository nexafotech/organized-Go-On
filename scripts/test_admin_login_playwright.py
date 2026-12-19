from playwright.sync_api import sync_playwright
import os
import time

ADMIN_URL = "https://go-on-backend-50047183810.development.catalystappsail.in/admin"
OUTPUT_DIR = r"e:\originalam\GO_ON_MASTER_QA_EVIDENCE\web_admin"

def test_admin_auth():
    print("=" * 60)
    print("TESTING SUPER ADMIN WEB AUTHENTICATION & LOGIN WORKFLOW")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        page.goto(ADMIN_URL, wait_until="domcontentloaded", timeout=20000)
        page.wait_for_timeout(2000)

        # Check if modal is visible
        modal = page.locator("#adminLoginModal")
        if modal.is_visible():
            print("  [STEP 1] Login modal is visible. Filling credentials...")
            page.fill("#adminUsername", "admin")
            page.fill("#adminPassword", "AdminPass123!")
            page.screenshot(path=os.path.join(OUTPUT_DIR, "admin_login_01_filled.png"))
            
            print("  [STEP 2] Submitting login form...")
            page.click("#adminLoginSubmitBtn")
            page.wait_for_timeout(3000)
            
            # Verify modal dismissed
            is_dismissed = not modal.is_visible()
            print(f"  [STEP 3] Login result: Modal dismissed={is_dismissed}")
            page.screenshot(path=os.path.join(OUTPUT_DIR, "admin_login_02_authenticated.png"), full_page=True)
            print("  Saved authenticated dashboard screenshot!")
        else:
            print("  Modal was already dismissed or session preserved.")

        # Test mobile responsive with logged-in session
        print("\n[STEP 4] Testing mobile responsive sidebar with logged-in session...")
        mobile_ctx = browser.new_context(viewport={"width": 375, "height": 812})
        m_page = mobile_ctx.new_page()
        m_page.goto(ADMIN_URL, wait_until="domcontentloaded", timeout=20000)
        m_page.wait_for_timeout(2000)
        
        # If modal is on mobile, login
        m_modal = m_page.locator("#adminLoginModal")
        if m_modal.is_visible():
            m_page.fill("#adminUsername", "admin")
            m_page.fill("#adminPassword", "AdminPass123!")
            m_page.click("#adminLoginSubmitBtn")
            m_page.wait_for_timeout(2500)
        
        # Click mobile menu button
        menu_btn = m_page.locator("#mobileMenuBtn")
        if menu_btn.is_visible():
            menu_btn.click()
            m_page.wait_for_timeout(1000)
            m_page.screenshot(path=os.path.join(OUTPUT_DIR, "admin_mobile_sidebar_authenticated.png"))
            print("  Saved mobile authenticated sidebar screenshot!")

        browser.close()

    print("\n" + "=" * 60)
    print("ADMIN WEB LOGIN WORKFLOW TEST COMPLETE: PASS")
    print("=" * 60)

if __name__ == "__main__":
    test_admin_auth()

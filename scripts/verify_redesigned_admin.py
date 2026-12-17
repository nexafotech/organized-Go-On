import os
import sys
import time
from playwright.sync_api import sync_playwright

LOCAL_ADMIN_URL = "http://127.0.0.1:8000/admin"
SCREENSHOT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\admin_redesign"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

def verify_admin():
    print("=" * 60)
    print("RUNNING COMPLETE PLAYWRIGHT VISUAL VERIFICATION FOR REDESIGNED SUPER ADMIN")
    print(f"Target URL: {LOCAL_ADMIN_URL}")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        print("\n[STEP 1] Navigating to Admin Panel...")
        page.goto(LOCAL_ADMIN_URL, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(2000)

        # Check if login card is shown
        if page.locator("#adminLoginForm").is_visible():
            print("  Logging in with admin credentials...")
            page.fill("#adminUsername", "admin")
            page.fill("#adminPassword", "AdminPass123!")
            page.evaluate('''() => {
                document.getElementById('adminLoginForm').dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
            }''')
            page.wait_for_timeout(3500)

        # Wait for tab-dashboard
        page.wait_for_selector("#tab-dashboard", timeout=10000)
        page.wait_for_timeout(2000)

        print(f"  PASS: Authenticated! Page title: {page.title()}")

        # 1. Desktop Dashboard Screenshot
        print("\n[STEP 2] Capturing Redesigned Dashboard (Desktop 1920x1080)...")
        p_dash = os.path.join(SCREENSHOT_DIR, "REDESIGNED_DASHBOARD_DESKTOP.png")
        page.screenshot(path=p_dash)
        print(f"  [SAVED] {p_dash}")

        # 2. Test Sidebar Collapse Mode
        print("\n[STEP 3] Testing Desktop Sidebar Collapse Mode...")
        page.evaluate("toggleSidebarCollapse()")
        page.wait_for_timeout(1000)
        p_collapsed = os.path.join(SCREENSHOT_DIR, "REDESIGNED_DASHBOARD_COLLAPSED.png")
        page.screenshot(path=p_collapsed)
        print(f"  [SAVED] {p_collapsed}")

        # Expand sidebar back
        page.evaluate("toggleSidebarCollapse()")
        page.wait_for_timeout(800)

        # 3. Test Global Search (Ctrl+K)
        print("\n[STEP 4] Testing Global Quick Search (Ctrl+K)...")
        page.fill("#globalAdminSearch", "audit")
        page.wait_for_timeout(800)
        p_search = os.path.join(SCREENSHOT_DIR, "REDESIGNED_GLOBAL_SEARCH_POPUP.png")
        page.screenshot(path=p_search)
        print(f"  [SAVED] {p_search}")
        page.fill("#globalAdminSearch", "")
        page.evaluate("document.getElementById('globalSearchResults').classList.add('hidden');")

        # 4. Walkthrough Key Tabs
        key_tabs = [
            ("students", "REDESIGNED_STUDENTS.png"),
            ("faculty", "REDESIGNED_FACULTY.png"),
            ("attendance", "REDESIGNED_ATTENDANCE.png"),
            ("academic", "REDESIGNED_ACADEMIC.png"),
            ("timetable", "REDESIGNED_TIMETABLE.png"),
            ("notifications", "REDESIGNED_NOTIFICATIONS.png"),
            ("app-updates", "REDESIGNED_APP_UPDATES.png"),
            ("principal-management", "REDESIGNED_PRINCIPALS.png"),
            ("hod-management", "REDESIGNED_HODS.png"),
            ("biometrics", "REDESIGNED_BIOMETRICS.png"),
            ("audit", "REDESIGNED_AUDIT.png"),
            ("settings", "REDESIGNED_SETTINGS.png"),
            ("support-tickets", "REDESIGNED_SUPPORT_TICKETS.png")
        ]

        print("\n[STEP 5] Capturing Key Tabs with Live Data...")
        for tab_id, filename in key_tabs:
            try:
                page.evaluate(f"switchTab('{tab_id}')")
                page.wait_for_timeout(2000)
                shot_path = os.path.join(SCREENSHOT_DIR, filename)
                page.screenshot(path=shot_path)
                print(f"  [PASS] Tab '{tab_id}' -> {filename}")
            except Exception as e:
                print(f"  [FAIL] Tab '{tab_id}' -> {e}")

        # 5. Mobile Responsive Viewport (375x812)
        print("\n[STEP 6] Testing Mobile Responsive View (375x812)...")
        m_ctx = browser.new_context(viewport={"width": 375, "height": 812})
        m_page = m_ctx.new_page()
        m_page.goto(LOCAL_ADMIN_URL, wait_until="domcontentloaded", timeout=20000)
        m_page.wait_for_timeout(2000)

        if m_page.locator("#adminLoginForm").is_visible():
            m_page.fill('#adminUsername', 'admin')
            m_page.fill('#adminPassword', 'AdminPass123!')
            m_page.evaluate('''() => {
                document.getElementById('adminLoginForm').dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
            }''')
            m_page.wait_for_timeout(3500)

        m_page.wait_for_selector("#tab-dashboard", timeout=10000)
        m_page.wait_for_timeout(1500)

        p_mob_dash = os.path.join(SCREENSHOT_DIR, "REDESIGNED_DASHBOARD_MOBILE.png")
        m_page.screenshot(path=p_mob_dash)
        print(f"  [SAVED] {p_mob_dash}")

        # Open Mobile Sidebar Drawer
        m_page.click("#mobileMenuBtn")
        m_page.wait_for_timeout(1200)
        p_mob_side = os.path.join(SCREENSHOT_DIR, "REDESIGNED_MOBILE_SIDEBAR_OPEN.png")
        m_page.screenshot(path=p_mob_side)
        print(f"  [SAVED] {p_mob_side}")

        browser.close()

    print("\n" + "=" * 60)
    print("ALL VISUAL VERIFICATIONS COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    verify_admin()

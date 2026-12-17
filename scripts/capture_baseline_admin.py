import os
import sys
import time
from playwright.sync_api import sync_playwright

ADMIN_URL = "http://127.0.0.1:8000/admin"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\admin_baseline"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

def capture_baseline():
    print("Capturing baseline Super Admin interface from", ADMIN_URL)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        page.goto(ADMIN_URL, wait_until="networkidle", timeout=30000)
        page.wait_for_timeout(2000)

        # Check if login modal is visible
        login_modal = page.locator('#adminLoginModal')
        if login_modal.is_visible():
            print("Login modal is visible, submitting credentials...")
            page.fill('#adminUsername', 'admin')
            page.fill('#adminPassword', 'AdminPass123!')
            page.evaluate('''() => {
                const form = document.getElementById('adminLoginForm');
                if (form) form.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
            }''')
            page.wait_for_timeout(4000)

        # Take desktop baseline of dashboard
        dash_shot = os.path.join(ARTIFACTS_DIR, "BASELINE_DASHBOARD_DESKTOP.png")
        page.screenshot(path=dash_shot, full_page=True)
        print("Captured baseline dashboard:", dash_shot)

        # Walk through top 5 representative tabs for baseline
        test_tabs = [
            ("students", "BASELINE_STUDENTS.png"),
            ("faculty", "BASELINE_FACULTY.png"),
            ("attendance", "BASELINE_ATTENDANCE.png"),
            ("academic", "BASELINE_ACADEMIC.png"),
            ("notifications", "BASELINE_NOTIFICATIONS.png"),
            ("app-updates", "BASELINE_APP_UPDATES.png"),
        ]

        for tab_id, filename in test_tabs:
            try:
                page.evaluate(f"() => switchTab('{tab_id}')")
                page.wait_for_timeout(2000)
                shot = os.path.join(ARTIFACTS_DIR, filename)
                page.screenshot(path=shot, full_page=True)
                print(f"Captured {tab_id}: {shot}")
            except Exception as e:
                print(f"Failed to capture tab {tab_id}: {e}")

        browser.close()
        print("Baseline capture finished!")

if __name__ == "__main__":
    capture_baseline()

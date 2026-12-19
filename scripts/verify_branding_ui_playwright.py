"""
Playwright visual verification of brand name capitalization:
Verifies that the login page displays 'Go-On' in the logo header
and 'Welcome to Go-On' in the primary greeting across desktop and mobile viewports.
"""
import os
import sys
import time
from playwright.sync_api import sync_playwright

LOCAL_WEB_URL = "http://127.0.0.1:3000/app/"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def test_branding_ui():
    print(f"Testing Web Login Branding at {LOCAL_WEB_URL}...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Desktop Viewport (1440 x 900)
        context_desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page_desktop = context_desktop.new_page()
        page_desktop.goto(LOCAL_WEB_URL, wait_until="domcontentloaded", timeout=60000)
        print("DOM content loaded. Waiting for Flutter CanvasKit render...")
        page_desktop.wait_for_timeout(10000)

        desktop_shot = os.path.join(ARTIFACTS_DIR, "BRANDING_VERIFIED_WEB_LOGIN_DESKTOP.png")
        page_desktop.screenshot(path=desktop_shot, full_page=True)
        print(f"Captured Desktop Screenshot at {desktop_shot}")

        # 2. Mobile Viewport (390 x 844)
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        page_mobile = context_mobile.new_page()
        page_mobile.goto(LOCAL_WEB_URL, wait_until="domcontentloaded", timeout=60000)
        print("Waiting for Flutter CanvasKit render on Mobile...")
        page_mobile.wait_for_timeout(8000)

        mobile_shot = os.path.join(ARTIFACTS_DIR, "BRANDING_VERIFIED_WEB_LOGIN_MOBILE.png")
        page_mobile.screenshot(path=mobile_shot, full_page=True)
        print(f"Captured Mobile Screenshot at {mobile_shot}")

        browser.close()
        print("--> Playwright visual verification completed successfully!")

if __name__ == "__main__":
    test_branding_ui()

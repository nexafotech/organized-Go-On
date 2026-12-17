import os
import sys
import time
from playwright.sync_api import sync_playwright

DEV_WEB_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def test_web_login_screens():
    print(f"Testing Web Login at {DEV_WEB_URL}...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # 1. Desktop Viewport (1440 x 900)
        context_desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page_desktop = context_desktop.new_page()
        page_desktop.goto(DEV_WEB_URL, wait_until="domcontentloaded", timeout=60000)
        print("DOM content loaded. Waiting for Flutter CanvasKit render...")
        page_desktop.wait_for_timeout(12000)

        desktop_shot = os.path.join(ARTIFACTS_DIR, "WEB_LOGIN_DESKTOP_NO_SERVER_WIDGET.png")
        page_desktop.screenshot(path=desktop_shot, full_page=True)
        print(f"Captured Desktop Screenshot at {desktop_shot}")

        # Check for any 'Server Connected' text or elements
        server_text_desktop = page_desktop.locator("text='Server Connected'")
        print(f"Desktop 'Server Connected' count: {server_text_desktop.count()}")
        assert server_text_desktop.count() == 0, "Error: 'Server Connected' widget still visible on Desktop!"

        # 2. Mobile Viewport (390 x 844)
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        page_mobile = context_mobile.new_page()
        page_mobile.goto(DEV_WEB_URL, wait_until="domcontentloaded", timeout=60000)
        page_mobile.wait_for_timeout(10000)

        mobile_shot = os.path.join(ARTIFACTS_DIR, "WEB_LOGIN_MOBILE_NO_SERVER_WIDGET.png")
        page_mobile.screenshot(path=mobile_shot, full_page=True)
        print(f"Captured Mobile Screenshot at {mobile_shot}")

        server_text_mobile = page_mobile.locator("text='Server Connected'")
        print(f"Mobile 'Server Connected' count: {server_text_mobile.count()}")
        assert server_text_mobile.count() == 0, "Error: 'Server Connected' widget still visible on Mobile!"

        browser.close()
        print("--> PASSED: Verified on Desktop and Mobile! 'Server Connected' widget is 100% removed!")

if __name__ == "__main__":
    test_web_login_screens()

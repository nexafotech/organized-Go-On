import os
import time
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"

def audit_mobile_role(username, password, role_name):
    print(f"\n--- Testing Mobile Layout for {role_name} ({username}) ---")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Standard mobile viewport (iPhone 14 / modern Android: 390 x 844)
        context = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2.0
        )
        page = context.new_page()
        page.goto(BASE_URL, wait_until="commit", timeout=60000)
        page.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        time.sleep(3)
        page.keyboard.press("Escape")

        # Focus Username
        page.mouse.click(195, 454)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(username, delay=50)

        # Focus Password
        page.mouse.click(195, 537)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type(password, delay=50)

        # Click Sign In button
        page.mouse.click(195, 620)
        print(f"Clicked Sign In for {role_name} (195, 620). Waiting 12s for dashboard...")
        time.sleep(12)

        out_path = os.path.join(ARTIFACT_DIR, f"mobile_audit_{role_name.lower()}_dashboard.png")
        page.screenshot(path=out_path)
        print(f"Captured: {out_path}")
        browser.close()

if __name__ == "__main__":
    audit_mobile_role("principal", "12345678", "Principal")
    audit_mobile_role("mathu", "12345678", "HOD")

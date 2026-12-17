import os
import sys
import time
import hashlib
from playwright.sync_api import sync_playwright

ADMIN_URL = "https://go-on-backend-50047183810.development.catalystappsail.in/admin"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def test_admin_download():
    print(f"Opening browser to test Admin UI download at {ADMIN_URL}...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            accept_downloads=True
        )
        page = context.new_page()

        # 1. Navigate to Admin
        page.goto(ADMIN_URL, wait_until="networkidle", timeout=60000)
        page.wait_for_timeout(2000)

        # 2. Check if login modal is visible
        modal = page.locator("#adminLoginModal")
        if modal.is_visible() or page.locator("#adminUsername").is_visible():
            print("Logging in as admin with admin@123...")
            page.fill("#adminUsername", "admin")
            page.fill("#adminPassword", "admin@123")
            page.click("#adminLoginSubmitBtn")
            page.wait_for_timeout(3000)

        # 3. Navigate to APK Updates tab
        print("Navigating to APK Updates tab...")
        page.click("a[data-tab='app-updates']")
        page.wait_for_timeout(3000)

        # Capture screenshot of APK Updates tab
        admin_shot = os.path.join(ARTIFACTS_DIR, "SUPER_ADMIN_APK_UPDATES_VERIFIED.png")
        page.screenshot(path=admin_shot, full_page=True)
        print(f"Captured screenshot at {admin_shot}")

        # 4. Find the green "Download APK" button
        btn = page.locator("a:has-text('Download APK')")
        assert btn.is_visible(), "Download APK button not found on page!"
        href = btn.get_attribute("href")
        print(f"Download APK button href: {href}")

        # 5. Intercept download
        print("Clicking Download APK button and intercepting download event...")
        with page.expect_download(timeout=60000) as download_info:
            btn.click()
        download = download_info.value

        downloaded_path = os.path.join(ARTIFACTS_DIR, "DOWNLOADED_VIA_ADMIN_UI.apk")
        download.save_as(downloaded_path)
        file_size = os.path.getsize(downloaded_path)
        suggested_name = download.suggested_filename
        print(f"Download completed successfully: {downloaded_path}")
        print(f"Suggested Filename: {suggested_name}")
        print(f"File Size: {file_size} bytes ({file_size / (1024*1024):.2f} MB)")

        h = hashlib.sha256(open(downloaded_path, "rb").read()).hexdigest()
        print(f"Downloaded File SHA-256: {h}")

        assert file_size == 75339229, f"Expected 75339229 bytes, got {file_size}"
        assert h == "de0683bc93fc230da29b8372cc62704eae8e4050ea7e762ad594f7b0b720d9dc", f"Hash mismatch: {h}"
        print("--> PASSED: Browser UI download works flawlessly without any broken Cloudflare tunnels!")

        browser.close()

if __name__ == "__main__":
    test_admin_download()

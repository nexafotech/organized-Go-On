import time
from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        page.goto('https://go-on-backend-50047183810.development.catalystappsail.in/admin', wait_until='networkidle')
        modal = page.locator('#adminLoginModal')
        if modal.is_visible():
            page.fill('#adminUsername', 'admin')
            page.fill('#adminPassword', 'admin@123')
            page.click('#adminLoginSubmitBtn')
            page.wait_for_timeout(3000)

        # Click on APK Updates menu item
        page.click('a[data-tab="app-updates"]')
        page.wait_for_timeout(2000)

        # Click Use Latest Workspace Build
        stage_btn = page.locator("button:has-text('Use Latest Workspace Build')")
        if stage_btn.is_visible():
            stage_btn.click()
            page.wait_for_timeout(4000)

        page.screenshot(path='C:/Users/rethi/.gemini/antigravity/brain/a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8/ADMIN_PORTAL_APP_UPDATES_SUCCESS.png')
        print("SUCCESS: Screenshot captured at ADMIN_PORTAL_APP_UPDATES_SUCCESS.png")
        browser.close()

if __name__ == '__main__':
    run()

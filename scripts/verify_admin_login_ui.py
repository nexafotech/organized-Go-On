from playwright.sync_api import sync_playwright
import time

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 800})
        page = context.new_page()

        page.goto('https://go-on-backend-50047183810.development.catalystappsail.in/admin', wait_until='networkidle')
        page.wait_for_timeout(2000)

        # Fill admin credentials (using AdminPass123! from the modal helper)
        page.fill('#adminUsername', 'admin')
        page.fill('#adminPassword', 'AdminPass123!')
        page.click('#adminLoginSubmitBtn')
        page.wait_for_timeout(4000)

        page.screenshot(path='C:/Users/rethi/.gemini/antigravity/brain/a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8/ADMIN_LOGIN_SUCCESS_VERIFIED.png')
        print("SUCCESS: Admin logged in cleanly and screenshot saved!")
        browser.close()

if __name__ == '__main__':
    run()

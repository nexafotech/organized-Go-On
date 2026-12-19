from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={'width': 1280, 'height': 850})
    page.goto('https://go-on-backend-50047183810.development.catalystappsail.in/admin', wait_until='networkidle')
    
    # Fill login form if login modal is visible
    if page.is_visible('#adminLoginModal'):
        page.fill("#adminUsername", "admin")
        page.fill("#adminPassword", "AdminPass123!")
        page.click("#adminLoginSubmitBtn")
        page.wait_for_timeout(3000)
    
    # Navigate to app-updates hash
    page.evaluate("window.location.hash = '#app-updates'")
    page.wait_for_timeout(3000)
    page.screenshot(path='C:/Users/rethi/.gemini/antigravity/brain/fbed05d6-f141-46d9-97ce-3aace19c6b2d/super_admin_app_updates_v224.png')
    print('App Updates Screenshot saved successfully!')
    browser.close()

import os
import asyncio
from playwright.async_api import async_playwright

SCREENSHOT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\security_evidence"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        print("1. Navigating to Admin Panel...")
        await page.goto("http://127.0.0.1:8000/admin#dashboard", wait_until="networkidle")
        await page.wait_for_timeout(2000)

        # Check if login modal appears or if already logged in
        modal = page.locator("#adminAuthModal")
        if await modal.is_visible():
            print("Modal visible. Filling login credentials...")
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_ADMIN_AUTH_MODAL.png"))
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_timeout(3000)

        print("2. Capturing Super Admin Dashboard...")
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "02_SUPER_ADMIN_DASHBOARD.png"))

        print("3. Navigating to Security Audit Trail tab...")
        await page.evaluate("switchTab('audit')")
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "03_SECURITY_AUDIT_TRAIL.png"))

        print("4. Navigating to Password & Access Control tab...")
        await page.evaluate("switchTab('password-control')")
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "04_PASSWORD_SECURITY_CONTROL.png"))

        print("5. Testing Unauthorized Browser Access without credentials...")
        # Clear cookies & storage in a fresh context
        fresh_ctx = await browser.new_context(viewport={"width": 1440, "height": 900})
        fresh_page = await fresh_ctx.new_page()
        await fresh_page.goto("http://127.0.0.1:8000/admin#users", wait_until="networkidle")
        await fresh_page.wait_for_timeout(2000)
        await fresh_page.screenshot(path=os.path.join(SCREENSHOT_DIR, "05_UNAUTHORIZED_ACCESS_BLOCKED.png"))

        await browser.close()
        print("All screenshots captured successfully in:", SCREENSHOT_DIR)

if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        print("1. Opening live web portal...")
        await page.goto("https://go-on-60091639007.development.catalystserverless.in/app/", wait_until="networkidle")
        await page.wait_for_timeout(8000)

        print("2. Clicking username field...")
        await page.mouse.click(678, 353)
        await page.wait_for_timeout(500)
        await page.keyboard.type("721025149007", delay=40)
        await page.wait_for_timeout(500)

        print("3. Tabbing to password field...")
        await page.keyboard.press("Tab")
        await page.wait_for_timeout(500)
        await page.keyboard.type("student@123", delay=40)
        await page.wait_for_timeout(500)

        # Take screenshot of filled form
        screen_filled = os.path.join(ARTIFACT_DIR, "PORTAL_FORM_FILLED.png")
        await page.screenshot(path=screen_filled)
        print(f"4. Form filled screenshot saved: {screen_filled}")

        print("5. Pressing Enter to submit...")
        await page.keyboard.press("Enter")
        # Also click the Sign In button to be completely certain
        await page.mouse.click(678, 556)
        
        print("6. Waiting 10s for authentication and dashboard transition...")
        await page.wait_for_timeout(10000)

        screen_dash = os.path.join(ARTIFACT_DIR, "PORTAL_STUDENT_DASHBOARD_VERIFIED.png")
        await page.screenshot(path=screen_dash)
        print(f"7. Dashboard screenshot saved: {screen_dash}")

        await browser.close()
        print("Done!")

if __name__ == "__main__":
    asyncio.run(run())

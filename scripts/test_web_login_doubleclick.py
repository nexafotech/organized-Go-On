import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        await page.goto("https://go-on-60091639007.development.catalystserverless.in/app/", wait_until="networkidle")
        await page.wait_for_timeout(8000)

        # Focus window
        await page.mouse.click(600, 352)
        await page.wait_for_timeout(400)
        await page.mouse.click(600, 352)
        await page.wait_for_timeout(400)

        # Type username
        await page.keyboard.type("721025149007", delay=50)
        await page.wait_for_timeout(400)

        # Click password field
        await page.mouse.click(600, 436)
        await page.wait_for_timeout(400)
        await page.mouse.click(600, 436)
        await page.wait_for_timeout(400)

        # Type password
        await page.keyboard.type("student@123", delay=50)
        await page.wait_for_timeout(400)

        # Screenshot filled
        screen_filled = os.path.join(ARTIFACT_DIR, "PORTAL_FORM_FILLED_2.png")
        await page.screenshot(path=screen_filled)
        print("Saved filled screenshot")

        # Click Sign In button
        await page.mouse.click(678, 556)
        await page.wait_for_timeout(8000)

        screen_dash = os.path.join(ARTIFACT_DIR, "PORTAL_STUDENT_DASHBOARD_LIVE_2.png")
        await page.screenshot(path=screen_dash)
        print("Saved dashboard screenshot")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(run())

import asyncio
import os
import sys
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        page = await context.new_page()

        print("Navigating to http://127.0.0.1:3000...")
        await page.goto("http://127.0.0.1:3000", wait_until="networkidle")
        await page.wait_for_timeout(3000)

        # Take screenshot of login screen
        os.makedirs("reports/screenshots_hod", exist_ok=True)
        await page.screenshot(path="reports/screenshots_hod/00_initial_web.png")
        print("Initial screen screenshot captured.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())

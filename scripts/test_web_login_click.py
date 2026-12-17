import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        print("1. Opening live web portal...")
        await page.goto("https://go-on-60091639007.development.catalystserverless.in/app/", wait_until="networkidle")

        print("2. Waiting for Flutter Web to mount...")
        await page.wait_for_timeout(8000)

        # In Flutter Web CanvasKit, click on the textfield to focus it
        print("3. Focusing username field...")
        await page.mouse.click(678, 352)
        await page.wait_for_timeout(500)
        await page.keyboard.type("721025149007", delay=50)

        print("4. Focusing password field...")
        await page.mouse.click(678, 427)
        await page.wait_for_timeout(500)
        await page.keyboard.type("student@123", delay=50)

        print("5. Clicking Sign In button...")
        await page.mouse.click(678, 548)

        print("6. Waiting for transition to student dashboard...")
        await page.wait_for_timeout(8000)

        dash_screen = os.path.join(ARTIFACT_DIR, "PORTAL_STUDENT_DASHBOARD_LIVE.png")
        await page.screenshot(path=dash_screen)
        print(f"7. Dashboard screenshot saved: {dash_screen}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())

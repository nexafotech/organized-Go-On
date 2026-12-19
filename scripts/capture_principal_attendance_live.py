import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def capture_principal_attendance():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})

        print("Navigating to http://localhost:3000/ ...")
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)

        # Login
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.type("principal")
        await page.wait_for_timeout(300)

        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.type("12345678")
        await page.wait_for_timeout(300)

        await page.click("body", position={"x": 709, "y": 455})

        print("Waiting for Principal dashboard to render...")
        await page.wait_for_timeout(7000)

        # Click Attendance tab at (205, 114)
        print("Clicking Attendance tab at (205, 114)...")
        await page.click("body", position={"x": 205, "y": 114})
        await page.wait_for_timeout(4500)

        ss_path = os.path.join(ARTIFACT_DIR, "live_principal_attendance_current.png")
        await page.screenshot(path=ss_path)
        print(f"Captured: {ss_path}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(capture_principal_attendance())

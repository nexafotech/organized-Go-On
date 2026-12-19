import asyncio
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def test_monday_timetable():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)
        
        # Login
        await page.click("body", position={"x": 709, "y": 291})
        await page.keyboard.type("hod_cse")
        await page.click("body", position={"x": 709, "y": 353})
        await page.keyboard.type("HodPass123!")
        await page.click("body", position={"x": 709, "y": 455})
        await page.wait_for_timeout(5000)
        
        # Click Timetable tab
        await page.click("body", position={"x": 640, "y": 760})
        await page.wait_for_timeout(3000)
        
        # Click "View Monday Timetable" button (center at ~500, 665)
        print("Clicking View Monday Timetable button...")
        await page.click("body", position={"x": 500, "y": 665})
        await page.wait_for_timeout(3500)
        
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_2_timetable_monday.png")
        print("Captured hod_tab_2_timetable_monday.png")
        
        # Click Export button in top right of AppBar (x=877, y=36)
        print("Clicking Export button in AppBar...")
        await page.click("body", position={"x": 877, "y": 36})
        await page.wait_for_timeout(2000)
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_export_dialog.png")
        print("Captured hod_export_dialog.png")
        
        await browser.close()

asyncio.run(test_monday_timetable())

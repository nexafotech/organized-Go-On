import asyncio
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def test_tabs():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        print("Navigating to http://localhost:3000/ ...")
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)
        
        # Login as hod_cse
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(200)
        await page.keyboard.type("hod_cse")
        await page.wait_for_timeout(200)
        
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(200)
        await page.keyboard.type("HodPass123!")
        await page.wait_for_timeout(200)
        
        # Click Sign In button at (709, 455)
        print("Clicking Sign In button at (709, 455)...")
        await page.click("body", position={"x": 709, "y": 455})
        print("Waiting for dashboard...")
        await page.wait_for_timeout(6000)
        
        # Capture Overview
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_0_overview.png")
        print("Captured hod_tab_0_overview.png")
        
        # Tabs at bottom (height 800, bottom bar is at y ~760):
        # 1. Students tab (~385, 760)
        print("Clicking Students tab...")
        await page.click("body", position={"x": 385, "y": 760})
        await page.wait_for_timeout(3500)
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_1_students.png")
        print("Captured hod_tab_1_students.png")
        
        # 2. Timetable tab (~640, 760)
        print("Clicking Timetable tab...")
        await page.click("body", position={"x": 640, "y": 760})
        await page.wait_for_timeout(3500)
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_2_timetable.png")
        print("Captured hod_tab_2_timetable.png")
        
        # 3. Substitute tab (~895, 760)
        print("Clicking Substitute tab...")
        await page.click("body", position={"x": 895, "y": 760})
        await page.wait_for_timeout(3500)
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_3_substitute.png")
        print("Captured hod_tab_3_substitute.png")
        
        # 4. Support tab (~1180, 760)
        print("Clicking Support tab...")
        await page.click("body", position={"x": 1180, "y": 760})
        await page.wait_for_timeout(3500)
        await page.screenshot(path=f"{ARTIFACT_DIR}/hod_tab_4_support.png")
        print("Captured hod_tab_4_support.png")
        
        await browser.close()

asyncio.run(test_tabs())

import asyncio
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def test_mathu_login():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        print("Navigating to http://localhost:3000/ ...")
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3500)
        
        # 1. Click username field at (709, 291)
        print("Clicking username field at (709, 291)...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.type("mathu")
        await page.wait_for_timeout(300)
        
        # 2. Click password field at (709, 353)
        print("Clicking password field at (709, 353)...")
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.type("12345678")
        await page.wait_for_timeout(300)
        
        # 3. Click Sign In button at (709, 455)
        print("Clicking Sign In button at (709, 455)...")
        await page.click("body", position={"x": 709, "y": 455})
        
        print("Waiting for mathu HOD Dashboard to render...")
        await page.wait_for_timeout(8000)
        
        await page.screenshot(path=f"{ARTIFACT_DIR}/mathu_portal_live_verified.png")
        print("Saved screenshot mathu_portal_live_verified.png")
        
        await browser.close()

asyncio.run(test_mathu_login())

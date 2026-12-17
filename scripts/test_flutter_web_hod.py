import asyncio
from playwright.async_api import async_playwright

async def test_flutter_web_hod():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        
        errors = []
        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda e: errors.append(str(e)))
        
        print("Navigating to http://localhost:3000/ ...")
        await page.goto("http://localhost:3000/", wait_until="networkidle")
        await page.wait_for_timeout(5000)
        
        await page.screenshot(path="C:/Users/rethi/.gemini/antigravity/brain/fbed05d6-f141-46d9-97ce-3aace19c6b2d/flutter_web_initial.png")
        print("Captured flutter_web_initial.png")
        
        # Check title and elements
        title = await page.title()
        print("Page title:", title)
        print("Page errors:", errors)
        await browser.close()

asyncio.run(test_flutter_web_hod())

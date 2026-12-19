import asyncio
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def test_hod_account(username, password, prefix):
    print(f"\n==================================================")
    print(f"TESTING HOD PORTAL LOGIN: {username}")
    print(f"==================================================")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()
        
        console_logs = []
        page.on("console", lambda m: console_logs.append(f"[{m.type}]: {m.text}"))
        page.on("pageerror", lambda e: console_logs.append(f"[UNCAUGHT]: {e}"))
        
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)
        
        # Click and fill username
        # Flutter text fields in html renderer or canvaskit
        # We can type using keyboard or fill if semantic elements exist
        print("Looking for input fields...")
        inputs = await page.locator("input").all()
        print(f"Found {len(inputs)} HTML inputs")
        
        if len(inputs) >= 2:
            await inputs[0].fill(username)
            await inputs[1].fill(password)
            await page.wait_for_timeout(500)
            # Find and click Sign In button
            sign_in_btn = page.locator("flt-semantics:has-text('Sign In'), button:has-text('Sign In'), [role='button']:has-text('Sign In')")
            if await sign_in_btn.count() > 0:
                await sign_in_btn.first.click()
            else:
                await page.keyboard.press("Enter")
        else:
            # Click by coordinates or semantics
            print("Interacting via keyboard/click...")
            await page.click("body", position={"x": 650, "y": 380}) # username box
            await page.keyboard.type(username)
            await page.wait_for_timeout(300)
            await page.click("body", position={"x": 650, "y": 450}) # password box
            await page.keyboard.type(password)
            await page.wait_for_timeout(300)
            await page.click("body", position={"x": 677, "y": 575}) # Sign In button
            
        print("Submitted credentials, waiting for HOD Dashboard...")
        await page.wait_for_timeout(6000)
        
        ss_path = f"{ARTIFACT_DIR}/{prefix}_dashboard.png"
        await page.screenshot(path=ss_path)
        print(f"Saved screenshot: {ss_path}")
        
        # Check logs for API responses
        api_logs = [l for l in console_logs if "api" in l.lower() or "error" in l.lower()]
        for l in api_logs[:10]:
            print("  Log:", l)
            
        await browser.close()

async def main():
    await test_hod_account("hod_cse", "HodPass123!", "hod_cse")
    await test_hod_account("mathu", "12345678", "mathu")

asyncio.run(main())

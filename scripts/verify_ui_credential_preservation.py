import asyncio
import os
import sys
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

async def test_ui_logins():
    print("=== Testing UI Logins and Profile Access ===")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME_PATH if os.path.exists(CHROME_PATH) else None,
            headless=True
        )

        # -------------------------------------------------------------
        # 1. Principal UI Login & Dashboard Verification
        # -------------------------------------------------------------
        context_prin = await browser.new_context(viewport={"width": 1440, "height": 900})
        page_prin = await context_prin.new_page()

        print("Navigating to http://localhost:3000/ for Principal...")
        await page_prin.goto("http://localhost:3000/", wait_until="networkidle", timeout=30000)
        await page_prin.wait_for_timeout(3000)

        # Clear any stored tokens
        await page_prin.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        await page_prin.reload(wait_until="networkidle")
        await page_prin.wait_for_timeout(2500)

        # Type credentials
        print("Typing credentials for principal...")
        inputs = await page_prin.locator("input").all()
        if len(inputs) >= 2:
            await inputs[0].fill("principal")
            await inputs[1].fill("12345678")
            await page_prin.wait_for_timeout(500)
            sign_in_btn = page_prin.locator("button:has-text('Sign In'), [role='button']:has-text('Sign In'), flt-semantics:has-text('Sign In')")
            if await sign_in_btn.count() > 0:
                await sign_in_btn.first.click()
            else:
                await page_prin.keyboard.press("Enter")
        else:
            await page_prin.click("body", position={"x": 650, "y": 380})
            await page_prin.keyboard.type("principal")
            await page_prin.wait_for_timeout(300)
            await page_prin.click("body", position={"x": 650, "y": 450})
            await page_prin.keyboard.type("12345678")
            await page_prin.wait_for_timeout(300)
            await page_prin.click("body", position={"x": 677, "y": 575})

        print("Waiting for Principal dashboard to render...")
        await page_prin.wait_for_timeout(6000)

        ss_prin_dash = os.path.join(ARTIFACT_DIR, "ui_principal_login_verified.png")
        await page_prin.screenshot(path=ss_prin_dash)
        print(f"Captured: {ss_prin_dash}")
        await context_prin.close()

        # -------------------------------------------------------------
        # 2. HOD Mathu UI Login & Dashboard Verification
        # -------------------------------------------------------------
        context_hod = await browser.new_context(viewport={"width": 1440, "height": 900})
        page_hod = await context_hod.new_page()

        print("Navigating to http://localhost:3000/ for HOD Mathu...")
        await page_hod.goto("http://localhost:3000/", wait_until="networkidle", timeout=30000)
        await page_hod.wait_for_timeout(3000)

        await page_hod.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        await page_hod.reload(wait_until="networkidle")
        await page_hod.wait_for_timeout(2500)

        print("Typing credentials for mathu...")
        inputs_hod = await page_hod.locator("input").all()
        if len(inputs_hod) >= 2:
            await inputs_hod[0].fill("mathu")
            await inputs_hod[1].fill("12345678")
            await page_hod.wait_for_timeout(500)
            sign_in_btn = page_hod.locator("button:has-text('Sign In'), [role='button']:has-text('Sign In'), flt-semantics:has-text('Sign In')")
            if await sign_in_btn.count() > 0:
                await sign_in_btn.first.click()
            else:
                await page_hod.keyboard.press("Enter")
        else:
            await page_hod.click("body", position={"x": 650, "y": 380})
            await page_hod.keyboard.type("mathu")
            await page_hod.wait_for_timeout(300)
            await page_hod.click("body", position={"x": 650, "y": 450})
            await page_hod.keyboard.type("12345678")
            await page_hod.wait_for_timeout(300)
            await page_hod.click("body", position={"x": 677, "y": 575})

        print("Waiting for HOD dashboard to render...")
        await page_hod.wait_for_timeout(6000)

        ss_hod_dash = os.path.join(ARTIFACT_DIR, "ui_hod_mathu_login_verified.png")
        await page_hod.screenshot(path=ss_hod_dash)
        print(f"Captured: {ss_hod_dash}")
        await context_hod.close()

        await browser.close()
        print("=== UI Login Verification Complete ===")

if __name__ == "__main__":
    asyncio.run(test_ui_logins())

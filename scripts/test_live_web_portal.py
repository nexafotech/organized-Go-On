import asyncio
import os
import sys
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

async def test_portal():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        print("[1/5] Navigating to https://go-on-60091639007.development.catalystserverless.in/app/ ...")
        await page.goto("https://go-on-60091639007.development.catalystserverless.in/app/", wait_until="networkidle")

        print("[2/5] Waiting for Flutter app to mount and render...")
        page.on("console", lambda msg: print(f"PAGE CONSOLE [{msg.type}]:", msg.text))
        page.on("pageerror", lambda err: print(f"PAGE ERROR:", err))

        # Wait up to 30 seconds for the Flutter engine to mount
        for i in range(30):
            await page.wait_for_timeout(1000)
            # Check if canvas exists
            canvas = await page.query_selector("canvas")
            flt_glass = await page.query_selector("flt-glass-pane")
            if i % 5 == 0:
                print(f"Elapsed {i}s... canvas={bool(canvas)}, flt-glass-pane={bool(flt_glass)}")

        await page.wait_for_timeout(5000)

        screen1 = os.path.join(ARTIFACT_DIR, "PORTAL_UPDATED_LOGIN_SCREEN.png")
        await page.screenshot(path=screen1)
        print(f"[3/5] Saved updated login screen screenshot: {screen1}")

        # Check console logs or network
        page.on("console", lambda msg: print("PAGE CONSOLE:", msg.text))

        # Click and fill input fields
        # In Flutter Web CanvasKit/HTML, input elements are rendered in flt-glass-pane
        inputs = await page.query_selector_all("input")
        print(f"Found {len(inputs)} input fields.")
        
        if len(inputs) >= 2:
            print("Typing credentials for student 721025149007...")
            await inputs[0].click()
            await inputs[0].fill("721025149007")
            await page.wait_for_timeout(500)
            await inputs[1].click()
            await inputs[1].fill("student@123")
            await page.wait_for_timeout(500)

            # Press Enter or find Sign In button
            print("Submitting login...")
            await inputs[1].press("Enter")
            await page.wait_for_timeout(6000)

            screen2 = os.path.join(ARTIFACT_DIR, "PORTAL_POST_LOGIN_SCREEN.png")
            await page.screenshot(path=screen2)
            print(f"[4/5] Saved post-login screen screenshot: {screen2}")

        await browser.close()
        print("[5/5] Test completed successfully.")

if __name__ == "__main__":
    asyncio.run(test_portal())

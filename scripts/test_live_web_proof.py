import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

WEB_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"
SCREENSHOT_PATH = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\WEB_STUDENT_DASHBOARD_LIVE_PROOF.png"
STUDENT_ID = "721025149001"
STUDENT_PW = "StudentPass123!"

async def test_live_web():
    print(f"Launching Chrome to test deployed Web Portal with {STUDENT_ID}...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 850})
        page = await context.new_page()

        page.on("response", lambda res: print(f"[NET RES] {res.status} {res.url[:80]}") if "catalystappsail.in" in res.url else None)

        print(f"1. Loading {WEB_URL} ...")
        t0 = time.time()
        await page.goto(WEB_URL, wait_until="domcontentloaded", timeout=60000)

        # Wait for splash
        await page.wait_for_function("() => document.getElementById('splash-loading') === null", timeout=90000)
        print(f"Mounted in {time.time()-t0:.1f}s. Waiting 4s...")
        await page.wait_for_timeout(4000)

        # Type credentials using Tab navigation
        print(f"2. Typing student credentials ({STUDENT_ID})...")
        await page.keyboard.press("Tab")
        await page.wait_for_timeout(200)
        await page.keyboard.type(STUDENT_ID, delay=30)
        await page.wait_for_timeout(200)

        await page.keyboard.press("Tab")
        await page.wait_for_timeout(200)
        await page.keyboard.type(STUDENT_PW, delay=30)
        await page.wait_for_timeout(300)

        print("3. Submitting login via Enter...")
        await page.keyboard.press("Enter")

        print("4. Waiting 15s for student dashboard...")
        await page.wait_for_timeout(15000)

        await page.screenshot(path=SCREENSHOT_PATH)
        print(f"Screenshot saved to: {SCREENSHOT_PATH}")

        await browser.close()
        print("=== PROOF COMPLETE ===")

if __name__ == "__main__":
    asyncio.run(test_live_web())

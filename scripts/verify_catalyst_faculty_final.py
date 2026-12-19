import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

FACULTY_ID = "fac01"
FACULTY_PW = "FacultyPass123!"

async def run_faculty_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 850})

        def handle_response(res):
            if any(k in res.url for k in ["catalystappsail.in", "faculty"]):
                print(f"[NET RES] {res.status} {res.url[:85]}")

        page.on("response", handle_response)

        print(f"1. Navigating to {CATALYST_WEB} ...")
        t0 = time.time()
        await page.goto(CATALYST_WEB, wait_until="load")

        await page.wait_for_function("() => document.getElementById('splash-loading') === null", timeout=90000)
        print(f"Splash screen completely dismissed after {time.time()-t0:.1f}s!")
        await page.wait_for_timeout(3000)

        # 2. Enter Credentials
        print(f"2. Typing faculty credentials: {FACULTY_ID}...")
        await page.click("body", position={"x": 832, "y": 325})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(FACULTY_ID, delay=30)

        await page.click("body", position={"x": 832, "y": 395})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(FACULTY_PW, delay=30)

        # 3. Click Sign In
        print("3. Clicking 'Sign In' at (832, 480)...")
        await page.click("body", position={"x": 832, "y": 480})

        print("4. Waiting 12s for faculty dashboard...")
        await page.wait_for_timeout(12000)

        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_faculty_dashboard_clean_verified.png")
        await page.screenshot(path=dash_png)
        print(f"Captured clean faculty dashboard at {dash_png}")

        dom_text = await page.evaluate("() => document.body.innerText || ''")
        has_push = "Stay updated with Go-On" in dom_text or "Enable Notifications" in dom_text
        print(f"\nPush Notification Card in DOM: {has_push}")

        await browser.close()
        print("\n=== FACULTY VERIFICATION COMPLETE! ===")

if __name__ == "__main__":
    asyncio.run(run_faculty_test())

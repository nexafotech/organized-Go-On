import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

STUDENT_ID = "721025149002"
STUDENT_PW = "StudentPass123!"

async def run_final_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 850})

        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_response(res):
            if any(k in res.url for k in ["catalystappsail.in", "main.dart.js", "canvaskit"]):
                print(f"[NET RES] {res.status} {res.url[:85]}")

        page.on("response", handle_response)

        print(f"1. Navigating to {CATALYST_WEB} ...")
        t0 = time.time()
        await page.goto(CATALYST_WEB, wait_until="load")
        print(f"Index loaded in {time.time()-t0:.1f}s. Waiting for Flutter to mount and splash to dismiss...")

        await page.wait_for_function("() => document.getElementById('splash-loading') === null", timeout=90000)
        print(f"Splash screen completely dismissed after {time.time()-t0:.1f}s!")
        await page.wait_for_timeout(3000)

        # 2. Enter Credentials
        print(f"2. Clicking Register Number field at (832, 325) and typing {STUDENT_ID}...")
        await page.click("body", position={"x": 832, "y": 325})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_ID, delay=30)

        print(f"3. Clicking Password field at (832, 395) and typing password...")
        await page.click("body", position={"x": 832, "y": 395})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_PW, delay=30)

        creds_png = os.path.join(ARTIFACT_DIR, "catalyst_student_creds_filled_verified.png")
        await page.screenshot(path=creds_png)
        print(f"Captured credentials filled at {creds_png}")

        # 3. Click Sign In Button
        print("4. Clicking 'Sign In' button at (832, 480)...")
        await page.click("body", position={"x": 832, "y": 480})

        print("5. Waiting 12s for authenticated student dashboard to load...")
        await page.wait_for_timeout(12000)

        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_student_dashboard_clean_verified.png")
        await page.screenshot(path=dash_png)
        print(f"Captured clean student dashboard at {dash_png}")

        # 6. Verify absence of push notification card
        dom_text = await page.evaluate("() => document.body.innerText || ''")
        has_push = "Stay updated with Go-On" in dom_text or "Enable Notifications" in dom_text
        print(f"\n==========================================")
        print(f"Push Notification Card In DOM: {has_push}")
        print(f"==========================================")

        await browser.close()
        print("\n=== FINAL VERIFICATION COMPLETE! ===")

if __name__ == "__main__":
    asyncio.run(run_final_test())

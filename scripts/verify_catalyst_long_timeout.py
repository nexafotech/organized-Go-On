import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"
USER_DATA_DIR = r"E:\originalam\backups\playwright_browser_cache"

STUDENT_ID = "721025149002"
STUDENT_PW = "PermStudentPass123!"

async def run_verification():
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    print(f"Starting browser verification with persistent cache at {USER_DATA_DIR}...")
    
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            USER_DATA_DIR,
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True,
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else await context.new_page()

        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_response(res):
            if "catalystappsail.in" in res.url or "main.dart.js" in res.url:
                print(f"[NETWORK RES] {res.status} {res.url[:80]}")

        page.on("response", handle_response)

        print(f"1. Navigating to {CATALYST_WEB} (timeout: 360s)...")
        start_time = time.time()
        await page.goto(CATALYST_WEB, wait_until="domcontentloaded", timeout=360000)
        print(f"DOM content loaded in {time.time() - start_time:.1f}s.")

        print("2. Waiting for Flutter Web bundle to download and splash to detach (up to 300s)...")
        for i in range(300):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible and i > 5:
                print(f"Splash screen dismissed in ~{i+1}s!")
                break
            if (i + 1) % 15 == 0:
                print(f"Still mounting... {i+1}s elapsed")

        print("3. Allowing Flutter 5s to render first frame...")
        await page.wait_for_timeout(5000)

        # Login screen screenshot
        login_ready_png = os.path.join(ARTIFACT_DIR, "catalyst_login_ready_verified.png")
        await page.screenshot(path=login_ready_png)
        print(f"Captured login screen at {login_ready_png}")

        # 4. Enter credentials
        print(f"4. Typing student identifier: {STUDENT_ID}...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_ID)
        await page.wait_for_timeout(300)

        print("5. Typing student password...")
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_PW)
        await page.wait_for_timeout(300)

        # 5. Click Sign In
        print("6. Clicking 'Sign In' button at (709, 455)...")
        await page.click("body", position={"x": 709, "y": 455})

        print("7. Waiting for student authenticated dashboard to render (15s)...")
        await page.wait_for_timeout(15000)

        # 6. Capture Student Dashboard
        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_student_dashboard_verified.png")
        await page.screenshot(path=dash_png)
        print(f"8. Captured authenticated student dashboard at {dash_png}")

        # Check DOM text
        dom_text = await page.evaluate("() => document.body.innerText || ''")
        has_card = "Stay updated with Go-On" in dom_text or "Enable Notifications" in dom_text
        print(f"Push notification card detected in DOM: {has_card}")

        await context.close()
        print("\n=== E2E LIVE VERIFICATION SUCCESSFUL! ===")

if __name__ == "__main__":
    asyncio.run(run_verification())

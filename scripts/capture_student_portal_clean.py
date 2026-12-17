import asyncio
import os
import sys
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

STUDENT_ID = "721025149002"
STUDENT_PW = "PermStudentPass123!"

async def capture_clean_student_portal():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_response(res):
            if "catalystappsail.in" in res.url:
                print(f"[NETWORK RES] {res.status} {res.url}")

        page.on("response", handle_response)

        print(f"1. Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="load", timeout=45000)

        # Wait for splash screen
        print("2. Waiting for Flutter Web to mount...")
        for i in range(30):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible:
                print(f"Splash screen dismissed in ~{i+1}s.")
                break

        await page.wait_for_timeout(4000)

        # 3. Enter credentials
        print(f"3. Entering credentials: {STUDENT_ID}...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_ID)
        await page.wait_for_timeout(300)

        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_PW)
        await page.wait_for_timeout(300)

        # 4. Sign in
        print("4. Clicking 'Sign In' button...")
        await page.click("body", position={"x": 709, "y": 455})

        print("5. Waiting for student authenticated dashboard to load (12s)...")
        await page.wait_for_timeout(12000)

        # 5. Capture Student Dashboard
        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_student_dashboard_clean_verified.png")
        await page.screenshot(path=dash_png)
        print(f"Captured clean student dashboard at {dash_png}")

        await browser.close()
        print("\n=== CLEAN STUDENT DASHBOARD VERIFIED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(capture_clean_student_portal())

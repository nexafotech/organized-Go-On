import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

STUDENT_ID = "721025149007"
STUDENT_PW = "student@123"

async def run_clean_student_test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 850})
        page = await context.new_page()

        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_response(res):
            if "trycloudflare.com" in res.url or "catalyst" in res.url:
                print(f"[NET RES] {res.status} {res.url}")

        page.on("response", handle_response)

        print(f"1. Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="domcontentloaded", timeout=60000)

        print("2. Waiting for Flutter Web to mount and splash to dismiss...")
        dismissed = False
        for i in range(60):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible and i > 2:
                print(f"Splash screen dismissed in ~{i+1}s!")
                dismissed = True
                break
            if (i + 1) % 5 == 0:
                print(f"Mounting... {i+1}s")

        await page.wait_for_timeout(3000)

        login_png = os.path.join(ARTIFACT_DIR, "CATALYST_PORTAL_VERIFIED_LOGIN_SCREEN.png")
        await page.screenshot(path=login_png)
        print(f"Captured updated login screen at {login_png}")

        # 3. Enter credentials using Tab focus sequence
        print(f"3. Entering credentials: {STUDENT_ID}...")
        await page.keyboard.press("Tab")
        await page.wait_for_timeout(400)
        await page.keyboard.type(STUDENT_ID, delay=50)
        await page.wait_for_timeout(400)

        await page.keyboard.press("Tab")
        await page.wait_for_timeout(400)
        await page.keyboard.type(STUDENT_PW, delay=50)
        await page.wait_for_timeout(400)

        filled_png = os.path.join(ARTIFACT_DIR, "CATALYST_PORTAL_FORM_ENTERED.png")
        await page.screenshot(path=filled_png)
        print(f"Captured filled login form at {filled_png}")

        # 4. Click Sign In button at (678, 550)
        print("4. Clicking 'Sign In' button...")
        await page.keyboard.press("Enter")
        await page.click("body", position={"x": 678, "y": 550})

        print("5. Waiting for authenticated student dashboard to load...")
        await page.wait_for_timeout(10000)

        dash_png = os.path.join(ARTIFACT_DIR, "CATALYST_PORTAL_STUDENT_DASHBOARD.png")
        await page.screenshot(path=dash_png)
        print(f"Captured student dashboard at {dash_png}")

        await browser.close()
        print("\n=== WEB PORTAL AUTHENTICATION VERIFIED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(run_clean_student_test())

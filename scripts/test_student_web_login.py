import asyncio
import os
import sys
import time
from playwright.async_api import async_playwright

WEB_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"
SCREENSHOT_PATH = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\WEB_STUDENT_LOGIN_SUCCESS.png"
STUDENT_ID = "721025149007"
STUDENT_PW = "Student@123"

async def test_web_login():
    print(f"Launching browser to test Web Portal login for {STUDENT_ID}...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 850})

        page.on("console", lambda m: print(f"[CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_request(req):
            if "auth/login" in req.url:
                print(f"[NET REQ] {req.method} {req.url} -> Body: {req.post_data}")

        def handle_response(res):
            if "auth/login" in res.url or "catalystappsail.in" in res.url:
                print(f"[NET RES] {res.status} {res.url[:85]}")

        page.on("request", handle_request)
        page.on("response", handle_response)

        print(f"1. Navigating to {WEB_URL} ...")
        t0 = time.time()
        await page.goto(WEB_URL, wait_until="load", timeout=45000)
        print(f"Page loaded in {time.time()-t0:.1f}s. Waiting for Flutter splash...")

        # Wait for splash-loading to disappear
        await page.wait_for_function("() => document.getElementById('splash-loading') === null", timeout=90000)
        print(f"Splash screen dismissed in {time.time()-t0:.1f}s!")
        await page.wait_for_timeout(3000)

        # In 1280x850 desktop layout, let's find the inputs.
        # Since Flutter web uses canvas/semantics, let's click or type.
        # Flutter text fields are also represented in the semantic DOM or we can click coordinates.
        # Coordinates in desktop 1280x850:
        # The login card is on the right side:
        # Username field: (832, 325)
        # Password field: (832, 395)
        # Sign In button: (832, 480)
        print(f"2. Typing student ID {STUDENT_ID}...")
        await page.click("body", position={"x": 832, "y": 325})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_ID, delay=40)

        print(f"3. Typing password {STUDENT_PW}...")
        await page.click("body", position={"x": 832, "y": 395})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_PW, delay=40)

        await page.wait_for_timeout(500)
        print("4. Clicking 'Sign In' button...")
        async with page.expect_response(lambda res: "auth/login" in res.url, timeout=45000) as response_info:
            await page.click("body", position={"x": 832, "y": 480})

        response = await response_info.value
        print(f"Auth response received: HTTP {response.status}")
        resp_json = await response.json()
        print(f"Auth response body: {resp_json}")

        print("5. Waiting for student dashboard to render...")
        await page.wait_for_timeout(12000)

        # Capture screenshot of authenticated student dashboard
        await page.screenshot(path=SCREENSHOT_PATH)
        print(f"Screenshot saved at: {SCREENSHOT_PATH}")

        # Check DOM or text
        inner_text = await page.evaluate("() => document.body.innerText || ''")
        print(f"DOM Text excerpt: {inner_text[:200]}")

        await browser.close()
        print("=== WEB LOGIN TEST COMPLETE ===")

if __name__ == "__main__":
    asyncio.run(test_web_login())

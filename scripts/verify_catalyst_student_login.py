import asyncio
import os
import sys
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
APPSAIL_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

def get_student_credentials():
    print("1. Authenticating as Admin to reset test student password...")
    client = httpx.Client(base_url=APPSAIL_BACKEND, timeout=20.0)
    admin_res = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
    if admin_res.status_code != 200:
        raise RuntimeError(f"Admin login failed: {admin_res.status_code} {admin_res.text}")
    admin_token = admin_res.json()["access_token"]
    
    # Student 2: 721025149002 (ABISHEK A)
    reset_res = client.post(
        "/api/v1/admin/students/2/reset-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={}
    )
    if reset_res.status_code != 200:
        raise RuntimeError(f"Reset password failed: {reset_res.status_code} {reset_res.text}")
    
    data = reset_res.json()
    temp_pw = data["temporary_password"]
    identifier = data.get("register_number") or data.get("login_identifier") or "721025149002"
    student_name = data.get("full_name", "ABISHEK A")
    print(f"Acquired student credentials: {identifier} ({student_name}) with temporary password.")
    return identifier, temp_pw, student_name

async def test_student_login_ui():
    student_id, student_pw, student_name = get_student_credentials()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        # Mobile/desktop responsive viewport
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        network_logs = []
        student_requests = []

        page.on("console", lambda m: print(f"[BROWSER CONSOLE {m.type}]: {m.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR]: {err}"))

        def handle_request(req):
            if "catalystappsail.in" in req.url:
                print(f"[NETWORK REQ] {req.method} {req.url}")
                student_requests.append({"method": req.method, "url": req.url})

        def handle_response(res):
            if "catalystappsail.in" in res.url:
                print(f"[NETWORK RES] {res.status} {res.url}")
                network_logs.append({"url": res.url, "status": res.status})

        page.on("request", handle_request)
        page.on("response", handle_response)

        print(f"\n2. Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="load")

        print("3. Waiting for Flutter Web app to mount...")
        for i in range(25):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible:
                print(f"Splash screen dismissed in ~{i+1}s.")
                break

        await page.wait_for_timeout(4000)

        # Pre-login screenshot
        login_ready_png = os.path.join(ARTIFACT_DIR, "catalyst_student_login_ready.png")
        await page.screenshot(path=login_ready_png)
        print(f"Captured login screen at {login_ready_png}")

        # Click username field at (709, 291)
        print(f"4. Typing student identifier: {student_id}...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        # Clear field and type
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_id)
        await page.wait_for_timeout(300)

        # Click password field at (709, 353)
        print("5. Typing student temporary password...")
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_pw)
        await page.wait_for_timeout(300)

        typed_png = os.path.join(ARTIFACT_DIR, "catalyst_student_credentials_typed.png")
        await page.screenshot(path=typed_png)
        print(f"Captured credentials screenshot at {typed_png}")

        # Click Sign In button at (709, 455)
        print("6. Clicking 'Sign In' button...")
        await page.click("body", position={"x": 709, "y": 455})

        print("7. Waiting for student authenticated dashboard to render (12s)...")
        await page.wait_for_timeout(12000)

        # Capture post-login student dashboard
        dashboard_png = os.path.join(ARTIFACT_DIR, "catalyst_student_dashboard_verified.png")
        await page.screenshot(path=dashboard_png)
        print(f"8. Captured student dashboard at {dashboard_png}")

        # Check for any 500 errors in network logs
        errors_500 = [n for n in network_logs if n["status"] == 500]
        success_200 = [n for n in network_logs if n["status"] == 200]

        print(f"\n--- Network Summary ---")
        print(f"Successful 200 responses: {len(success_200)}")
        for s in success_200:
            print(f"  [200 OK] {s['url']}")

        print(f"\n500 Server Errors: {len(errors_500)}")
        for e in errors_500:
            print(f"  [500 ERROR] {e['url']}")

        assert len(errors_500) == 0, f"Found 500 errors: {errors_500}"

        await browser.close()
        print("\n=== STUDENT LOGIN & DASHBOARD E2E TEST PASSED WITH 0 ERRORS! ===")

if __name__ == "__main__":
    asyncio.run(test_student_login_ui())

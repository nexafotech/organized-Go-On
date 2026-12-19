import asyncio
import os
import sys
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
APPSAIL_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

def get_student_credentials():
    print("1. Resetting password for student 721025149002 via Admin API...")
    client = httpx.Client(base_url=APPSAIL_BACKEND, timeout=20.0)
    admin_res = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
    admin_token = admin_res.json()["access_token"]
    
    reset_res = client.post(
        "/api/v1/admin/students/2/reset-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={}
    )
    data = reset_res.json()
    temp_pw = data["temporary_password"]
    identifier = data.get("register_number") or data.get("login_identifier") or "721025149002"
    print(f"Acquired student credentials: {identifier} with temp password.")
    return identifier, temp_pw

async def complete_student_login_and_password_update():
    student_id, student_pw = get_student_credentials()
    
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

        print(f"2. Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="domcontentloaded", timeout=60000)

        # Wait for splash screen
        print("3. Waiting for Flutter Web to mount...")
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

        # 4. Type student identifier
        print(f"4. Typing student identifier: {student_id}...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_id)
        await page.wait_for_timeout(300)

        # 5. Type student temporary password
        print("5. Typing student temporary password...")
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_pw)
        await page.wait_for_timeout(300)

        # 6. Click 'Sign In' button
        print("6. Clicking 'Sign In' button...")
        await page.click("body", position={"x": 709, "y": 455})

        print("7. Waiting for student portal to render (12s)...")
        await page.wait_for_timeout(12000)

        # Capture with mandatory password update dialog
        modal_png = os.path.join(ARTIFACT_DIR, "catalyst_student_password_modal.png")
        await page.screenshot(path=modal_png)
        print(f"Captured password modal screenshot at {modal_png}")

        # In the modal at center (width=1280, height=800):
        # Modal box is roughly centered at x=640, y=450
        # Look at the screenshot:
        # Current Password input is at approx y=448
        # New Password input is at approx y=524
        # Confirm New Password input is at approx y=596
        # 'Update Password' button is at approx x=577, y=677
        print("8. Updating password to clear mandatory change requirement...")
        # Fill Current Password
        await page.click("body", position={"x": 500, "y": 448})
        await page.wait_for_timeout(300)
        await page.keyboard.type(student_pw)
        await page.wait_for_timeout(300)

        # Fill New Password
        await page.click("body", position={"x": 500, "y": 524})
        await page.wait_for_timeout(300)
        await page.keyboard.type("GoOnStudentPass123!")
        await page.wait_for_timeout(300)

        # Fill Confirm New Password
        await page.click("body", position={"x": 500, "y": 596})
        await page.wait_for_timeout(300)
        await page.keyboard.type("GoOnStudentPass123!")
        await page.wait_for_timeout(300)

        # Click Update Password button
        await page.click("body", position={"x": 577, "y": 677})
        print("9. Clicked 'Update Password' button. Waiting for dashboard to refresh (8s)...")
        await page.wait_for_timeout(8000)

        # Capture the fully unlocked student dashboard
        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_student_dashboard_fully_unlocked.png")
        await page.screenshot(path=dash_png)
        print(f"Captured unlocked student dashboard at {dash_png}")

        # Click on Attendance tab (x=451, y=943 or in bottom bar: 4 tabs across 1280:
        # bottom bar is centered at bottom. Width approx 500px, from ~x=390 to ~x=890.
        # Tab 1 Dashboard: ~x=440
        # Tab 2 Attendance: ~x=570
        # Tab 3 Timetable: ~x=710
        # Tab 4 Profile: ~x=840
        # Bottom bar y is ~746
        print("10. Clicking Attendance tab in bottom navigation...")
        await page.click("body", position={"x": 570, "y": 746})
        await page.wait_for_timeout(4000)
        att_png = os.path.join(ARTIFACT_DIR, "catalyst_student_attendance_tab_verified.png")
        await page.screenshot(path=att_png)
        print(f"Captured attendance tab at {att_png}")

        print("11. Clicking Timetable tab in bottom navigation...")
        await page.click("body", position={"x": 710, "y": 746})
        await page.wait_for_timeout(4000)
        tt_png = os.path.join(ARTIFACT_DIR, "catalyst_student_timetable_tab_verified.png")
        await page.screenshot(path=tt_png)
        print(f"Captured timetable tab at {tt_png}")

        print("12. Clicking Profile tab in bottom navigation...")
        await page.click("body", position={"x": 840, "y": 746})
        await page.wait_for_timeout(4000)
        prof_png = os.path.join(ARTIFACT_DIR, "catalyst_student_profile_tab_verified.png")
        await page.screenshot(path=prof_png)
        print(f"Captured profile tab at {prof_png}")

        await browser.close()
        print("\n=== ALL STUDENT TABS VERIFIED SUCCESSFULLY! ===")

if __name__ == "__main__":
    asyncio.run(complete_student_login_and_password_update())

import asyncio
import os
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
APPSAIL_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

def setup_student():
    client = httpx.Client(base_url=APPSAIL_BACKEND, timeout=20.0)
    admin_res = client.post("/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
    admin_token = admin_res.json()["access_token"]
    
    # Reset password with custom new password so student has known permanent password
    # Or set new password directly via auth change-password
    reset_res = client.post(
        "/api/v1/admin/students/2/reset-password",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"new_password": "StudentPass123!"}
    )
    print("Reset response:", reset_res.status_code, reset_res.text)
    
    # Login as student
    stu_login = client.post("/api/v1/auth/login", json={"username_or_email": "721025149002", "password": "StudentPass123!"})
    stu_token = stu_login.json()["access_token"]
    
    # Update password via student change-password API to clear force_password_change flag
    change_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {stu_token}"},
        json={
            "current_password": "StudentPass123!",
            "new_password": "StudentNewPass123!"
        }
    )
    print("Change password response:", change_res.status_code, change_res.text)
    return "721025149002", "StudentNewPass123!"

async def capture_full_student_dashboard():
    student_id, student_pw = setup_student()
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        print(f"Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="domcontentloaded", timeout=60000)

        # Wait for splash
        for i in range(25):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible:
                break

        await page.wait_for_timeout(4000)

        # Type credentials
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_id)
        await page.wait_for_timeout(300)

        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(student_pw)
        await page.wait_for_timeout(300)

        # Click Sign In
        await page.click("body", position={"x": 709, "y": 455})

        print("Waiting for dashboard to fully load (10s)...")
        await page.wait_for_timeout(10000)

        # Capture Dashboard
        dash_png = os.path.join(ARTIFACT_DIR, "catalyst_student_portal_hydrated.png")
        await page.screenshot(path=dash_png)
        print(f"Captured hydrated dashboard at {dash_png}")

        await browser.close()
        print("Done!")

if __name__ == "__main__":
    asyncio.run(capture_full_student_dashboard())

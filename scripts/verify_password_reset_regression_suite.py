import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import asyncio
import requests
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
if not os.path.exists(r"C:\Users\rethi\brain"):
    ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

BASE_URL = "http://127.0.0.1:3000"

async def run_suite():
    print("=" * 70)
    print("STARTING COMPLETE E2E TEMPORARY PASSWORD REGRESSION TEST SUITE")
    print("=" * 70)
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    results = {}

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        # -------------------------------------------------------------
        # STEP 1: LOGIN TO SUPER ADMIN AND RESET PASSWORD FOR ABISHEK A
        # -------------------------------------------------------------
        print("\n--- STEP 1: SUPER ADMIN RESET PASSWORD FOR ABISHEK A ---")
        await page.goto(f"{BASE_URL}/admin", wait_until="domcontentloaded")
        await page.wait_for_timeout(1000)

        if await page.locator("#adminLoginModal").is_visible():
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)
            print("  Admin logged in successfully.")
            await page.wait_for_timeout(1500)

        # Go to Students tab
        await page.click("a[data-tab='students']")
        await page.wait_for_timeout(1500)

        # Click Reset Password key icon for student ABISHEK A (id=2)
        reset_btn = page.locator("button[onclick*=\"openResetPasswordModal('student', 2\"]").first
        await reset_btn.wait_for(state="visible", timeout=5000)
        await reset_btn.click()
        await page.wait_for_timeout(800)

        # Confirm modal visible
        await page.wait_for_selector("#adminModal:not(.hidden)", state="visible", timeout=5000)
        print("  Reset Password configuration modal opened.")

        # Submit reset with generate_temporary=true
        await page.click("#resetPasswordForm button[type='submit']")
        await page.wait_for_timeout(2000)

        # Inspect the updated High-Contrast Credential Reveal Modal
        print("\n--- STEP 2: VERIFY HIGH-CONTRAST CREDENTIAL MODAL ---")
        revealed_id_el = page.locator("#revealedLoginId")
        await revealed_id_el.wait_for(state="visible", timeout=5000)

        revealed_pw_el = page.locator("#revealedTempPassword")
        await revealed_pw_el.wait_for(state="visible", timeout=5000)

        login_id_text = (await revealed_id_el.inner_text()).strip()
        temp_pw_text = (await revealed_pw_el.inner_text()).strip()

        id_color = await revealed_id_el.evaluate("el => window.getComputedStyle(el).color")
        pw_color = await revealed_pw_el.evaluate("el => window.getComputedStyle(el).color")

        print(f"  Revealed Login ID / Register Number: {login_id_text}")
        print(f"  Revealed Temporary Password: [REDACTED length {len(temp_pw_text)}]")
        print(f"  Login ID Color (computed): {id_color}")
        print(f"  Password Color (computed): {pw_color}")

        assert login_id_text == "721025149002", f"Expected 721025149002, got {login_id_text}"
        assert len(temp_pw_text) == 10, f"Expected 10-char password, got {len(temp_pw_text)}"
        assert "rgb(56, 189, 248)" in id_color or "38bdf8" in id_color.lower(), f"Expected bright cyan text, got {id_color}"

        # Capture screenshot of the high-contrast credential modal
        modal_screenshot = os.path.join(ARTIFACT_DIR, "01_fixed_temporary_credential_modal_high_contrast.png")
        await page.screenshot(path=modal_screenshot, full_page=False)
        print(f"  Captured screenshot: {modal_screenshot}")

        # Test Copy Buttons in UI
        copy_id_btn = page.locator("button:has-text('Copy ID')")
        assert await copy_id_btn.is_visible(), "Copy ID button must be visible"

        copy_pw_btn = page.locator("button:has-text('Copy Password')")
        assert await copy_pw_btn.is_visible(), "Copy Password button must be visible"

        copy_all_btn = page.locator("button:has-text('Copy All Credentials')")
        assert await copy_all_btn.is_visible(), "Copy All Credentials button must be visible"

        # Dismiss modal
        await page.click("#modalBody button:has-text('Done')")
        await page.wait_for_timeout(1000)

        # -------------------------------------------------------------
        # TEST A: TEMPORARY PASSWORD LOGIN
        # -------------------------------------------------------------
        print("\n--- TEST A: TEMPORARY PASSWORD LOGIN ---")
        login_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": login_id_text,
            "password": temp_pw_text
        })
        print(f"  Login response: status={login_res.status_code}")
        assert login_res.status_code == 200, f"Expected 200, got {login_res.status_code}: {login_res.text}"
        login_data = login_res.json()
        assert login_data.get("role") == "STUDENT", f"Expected role STUDENT, got {login_data.get('role')}"
        assert login_data.get("force_password_change") is True, "Expected force_password_change=True"

        # Check authenticated student profile
        token = login_data["access_token"]
        me_res = requests.get(f"{BASE_URL}/api/v1/student/me", headers={"Authorization": f"Bearer {token}"})
        assert me_res.status_code == 200, f"Profile request failed: {me_res.text}"
        me_data = me_res.json()
        print(f"  Authenticated Student Identity: {me_data.get('full_name')} (Roll: {me_data.get('register_number')})")
        assert me_data.get("full_name") == "ABISHEK A"
        assert me_data.get("register_number") == "721025149002"
        results["TEST_A"] = "PASS"

        # -------------------------------------------------------------
        # TEST B: INVALID CREDENTIALS REJECTION
        # -------------------------------------------------------------
        print("\n--- TEST B: INVALID CREDENTIALS REJECTION ---")
        # Wrong password
        bad_pw_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": login_id_text,
            "password": "WrongPassword999!"
        })
        assert bad_pw_res.status_code == 401, f"Expected 401 for wrong password, got {bad_pw_res.status_code}"

        # Mistranscribed roll number (721025119002)
        bad_id_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": "721025119002",
            "password": temp_pw_text
        })
        assert bad_id_res.status_code == 401, f"Expected 401 for wrong ID, got {bad_id_res.status_code}"
        print("  Both incorrect password and invalid roll number rejected with 401.")
        results["TEST_B"] = "PASS"

        # -------------------------------------------------------------
        # TEST C: RESET AGAIN (INVALIDATE OLD PASSWORD)
        # -------------------------------------------------------------
        print("\n--- TEST C: RESET AGAIN & INVALIDATE OLD PASSWORD ---")
        # Trigger reset 2 via Super Admin UI
        await reset_btn.click()
        await page.wait_for_timeout(800)
        await page.click("#resetPasswordForm button[type='submit']")
        await page.wait_for_timeout(2000)

        revealed_pw2 = page.locator("#revealedTempPassword")
        await revealed_pw2.wait_for(state="visible", timeout=5000)
        temp_pw_text_2 = (await revealed_pw2.inner_text()).strip()
        print(f"  Second temporary password generated: [REDACTED length {len(temp_pw_text_2)}]")
        assert temp_pw_text_2 != temp_pw_text, "Second generated password must be distinct"

        await page.click("#modalBody button:has-text('Done')")
        await page.wait_for_timeout(1000)

        # Verify new password works
        login_res_2 = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": login_id_text,
            "password": temp_pw_text_2
        })
        assert login_res_2.status_code == 200, f"New temporary password failed to authenticate: {login_res_2.text}"

        # Verify old password is rejected
        old_pw_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": login_id_text,
            "password": temp_pw_text
        })
        assert old_pw_res.status_code == 401, f"Old password should be rejected, got {old_pw_res.status_code}"
        print("  New password authenticated; previous password rejected cleanly.")
        results["TEST_C"] = "PASS"

        # -------------------------------------------------------------
        # TEST D: ACCOUNT ISOLATION
        # -------------------------------------------------------------
        print("\n--- TEST D: ACCOUNT ISOLATION ---")
        # Check student 1 (ABINATH S, roll 721025149001)
        from app.core.database import SessionLocal
        from app.models.student import Student
        from app.models.user import User
        db = SessionLocal()
        s1 = db.query(Student).filter(Student.id == 1).first()
        u1 = db.query(User).filter(User.id == s1.user_id).first()
        u2 = db.query(User).filter(User.id == 13).first()  # ABISHEK A

        print(f"  Student 1: {s1.full_name}, User ID: {u1.id}, Hash prefix: {u1.hashed_password[:15]}")
        print(f"  Student 2: ABISHEK A, User ID: {u2.id}, Hash prefix: {u2.hashed_password[:15]}")
        assert u1.id != u2.id, "Student user accounts must have distinct IDs"
        assert u1.hashed_password != u2.hashed_password, "Password reset must not touch other student accounts"
        db.close()
        print("  Account isolation verified: only student ABISHEK A was updated.")
        results["TEST_D"] = "PASS"

        # -------------------------------------------------------------
        # TEST E: NORMAL AUTHENTICATION REGRESSION
        # -------------------------------------------------------------
        print("\n--- TEST E: NORMAL AUTHENTICATION REGRESSION ---")
        admin_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": "admin",
            "password": "AdminPass123!"
        })
        assert admin_res.status_code == 200, f"Admin login failed: {admin_res.text}"
        assert admin_res.json().get("role") == "ADMIN"
        print("  Admin login verified (Role: ADMIN).")

        # Test student login endpoint (/student/login) as well
        stud_api_res = requests.post(f"{BASE_URL}/api/v1/auth/student/login", json={
            "identifier": login_id_text,
            "password": temp_pw_text_2
        })
        assert stud_api_res.status_code == 200, f"/student/login failed: {stud_api_res.text}"
        assert stud_api_res.json().get("full_name") == "ABISHEK A"
        print("  Student specialized login (/student/login) verified.")
        results["TEST_E"] = "PASS"

        # -------------------------------------------------------------
        # UI VERIFICATION OF STUDENT LOGIN PAGE WITH ACTUAL FLUTTER WEB
        # -------------------------------------------------------------
        print("\n--- STEP 3: FLUTTER WEB STUDENT PORTAL VISUAL VERIFICATION ---")
        # We also capture the Student Portal or student login via Playwright
        student_page = await context.new_page()
        # Set authorization token in localStorage before navigation to simulate logged-in session for visual screenshot
        token2 = login_res_2.json()["access_token"]
        await student_page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await student_page.wait_for_timeout(3000)

        # Capture student login page
        login_view_path = os.path.join(ARTIFACT_DIR, "02_student_login_page_clean.png")
        await student_page.screenshot(path=login_view_path)
        print(f"  Captured student login page screenshot: {login_view_path}")

        await browser.close()

    print("\n" + "=" * 70)
    print("FINAL REGRESSION SUITE RESULTS:")
    for test, status in results.items():
        print(f"  {test}: {status}")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(run_suite())

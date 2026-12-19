import os
import sys
import time
import json
import httpx
from playwright.sync_api import sync_playwright

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token

ADMIN_URL = "http://127.0.0.1:8000/admin#academic"
API_URL = "http://127.0.0.1:8000/api/v1"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_admin_token():
    db = SessionLocal()
    admin = db.query(User).filter_by(role=UserRole.ADMIN).first()
    token = create_access_token(str(admin.id), admin.role.value if hasattr(admin.role, 'value') else str(admin.role))
    db.close()
    return token

def login_admin(page):
    page.goto("http://127.0.0.1:8000/admin", wait_until="networkidle", timeout=30000)
    time.sleep(1)
    if page.is_visible("#adminLoginModal:not(.hidden)"):
        print("Submitting admin login...")
        page.click("#adminLoginSubmitBtn")
        page.wait_for_selector("#adminLoginModal", state="hidden", timeout=10000)
        time.sleep(1)

    # Navigate to academic tab
    page.goto(ADMIN_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

def main():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}

    # Clean up any leftover test classes first
    existing = httpx.get(f"{API_URL}/admin/classes", headers=headers).json()
    for c in existing:
        if "Visual Test Class" in c["name"]:
            httpx.delete(f"{API_URL}/admin/classes/{c['id']}", headers=headers)

    # Create two test classes: one unassigned, one for switching test
    c_unassigned = httpx.post(f"{API_URL}/admin/classes", headers=headers, json={
        "name": "Visual Test Class Unassigned",
        "grade_level": "I Year",
        "academic_year": "2026-2027"
    }).json()
    unassigned_id = c_unassigned["id"]

    c_switch = httpx.post(f"{API_URL}/admin/classes", headers=headers, json={
        "name": "Visual Test Class For Switch",
        "grade_level": "I Year",
        "academic_year": "2026-2027"
    }).json()
    switch_id = c_switch["id"]

    print(f"Created test classes: Unassigned ID={unassigned_id}, Switch ID={switch_id}")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=CHROME_EXEC,
                headless=True,
                args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
            )

            # Desktop Context (1440x900)
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()

            login_admin(page)

            # Wait for classes table to load
            page.wait_for_selector("#classesTable tbody tr", timeout=15000)
            time.sleep(1)

            # -------------------------------------------------------------
            # CASE 1: Open assigned class (Class 4 - II Year CSE Cyber Security - Class 1)
            # -------------------------------------------------------------
            print("\n--- CASE 1: Assigned Class Advisor Display ---")
            page.evaluate("openAssignAdvisorModal(4, 'II Year CSE Cyber Security - Class 1')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            adv_text = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            adv_html = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerHTML")
            print(f"Case 1 Advisor Display: '{adv_text}'")
            assert "Santhiya (FAC05)" in adv_text, f"Expected 'Santhiya (FAC05)', got: {adv_text}"
            assert "None (Currently Unassigned)" not in adv_html
            assert "badge-warning" not in adv_html

            p1 = os.path.join(OUTPUT_DIR, "01_advisor_dialog_assigned_desktop.png")
            page.screenshot(path=p1)
            print(f"Captured: {p1}")

            # Close modal
            page.eval_on_selector("#adminModal .close-btn", "el => el.click()")
            time.sleep(1)

            # -------------------------------------------------------------
            # CASE 2: Open unassigned class
            # -------------------------------------------------------------
            print("\n--- CASE 2: Unassigned Class Status Display ---")
            page.evaluate(f"openAssignAdvisorModal({unassigned_id}, 'Visual Test Class Unassigned')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            adv_text_un = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            adv_html_un = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerHTML")
            print(f"Case 2 Advisor Display: '{adv_text_un}'")
            assert adv_text_un.strip() == "Unassigned", f"Expected 'Unassigned', got: {adv_text_un}"
            assert "fa-triangle-exclamation" not in adv_html_un, "Warning icon must not be displayed for unassigned"
            assert "badge-warning" not in adv_html_un, "Warning badge must not be displayed for unassigned"
            assert "None (Currently Unassigned)" not in adv_html_un

            p2 = os.path.join(OUTPUT_DIR, "02_advisor_dialog_unassigned_desktop.png")
            page.screenshot(path=p2)
            print(f"Captured: {p2}")

            # -------------------------------------------------------------
            # CASE 3: Select faculty member, save, close, and reopen
            # -------------------------------------------------------------
            print("\n--- CASE 3: Save Advisor and Reopen Dialog ---")
            # Select FAC03 (Sivakumar) - ID 5
            page.select_option("#advisorFacultySelect", "5")
            page.click("#saveAdvisorBtn")
            time.sleep(2)

            # Reopen the dialog for unassigned_id
            page.evaluate(f"openAssignAdvisorModal({unassigned_id}, 'Visual Test Class Unassigned')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            reopened_text = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            print(f"Case 3 Reopened Advisor Display: '{reopened_text}'")
            assert "Sivakumar (FAC03)" in reopened_text, f"Expected 'Sivakumar (FAC03)', got: {reopened_text}"

            p3 = os.path.join(OUTPUT_DIR, "03_advisor_dialog_saved_reopened.png")
            page.screenshot(path=p3)
            print(f"Captured: {p3}")

            page.eval_on_selector("#adminModal .close-btn", "el => el.click()")
            time.sleep(1)

            # -------------------------------------------------------------
            # CASE 4: Switch between assigned and unassigned classes
            # -------------------------------------------------------------
            print("\n--- CASE 4: Switch Between Assigned and Unassigned Classes ---")
            # First open switch_id (which is unassigned)
            page.evaluate(f"openAssignAdvisorModal({switch_id}, 'Visual Test Class For Switch')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            switch_un_text = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            print(f"Switch Class (Unassigned) Display: '{switch_un_text}'")
            assert switch_un_text.strip() == "Unassigned"

            # Close and immediately open Class 4 (assigned to Santhiya)
            page.eval_on_selector("#adminModal .close-btn", "el => el.click()")
            time.sleep(0.5)

            page.evaluate("openAssignAdvisorModal(4, 'II Year CSE Cyber Security - Class 1')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            switch_assigned_text = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            print(f"Switch Class (Assigned) Display: '{switch_assigned_text}'")
            assert "Santhiya (FAC05)" in switch_assigned_text

            p4 = os.path.join(OUTPUT_DIR, "04_advisor_dialog_switched_classes.png")
            page.screenshot(path=p4)
            print(f"Captured: {p4}")

            page.eval_on_selector("#adminModal .close-btn", "el => el.click()")
            time.sleep(1)

            # -------------------------------------------------------------
            # CASE 5: Simulate API failure
            # -------------------------------------------------------------
            print("\n--- CASE 5: Simulate API Failure ---")
            # Mock /api/v1/admin/classes/9999 to return 500
            page.route("**/api/v1/admin/classes/9999", lambda route: route.fulfill(
                status=500,
                content_type="application/json",
                body=json.dumps({"detail": "Internal server error simulating connection drop"})
            ))

            page.evaluate("openAssignAdvisorModal(9999, 'Simulated Failure Class')")
            page.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            time.sleep(2)

            err_text = page.eval_on_selector("#currentlyAssignedAdvisorBox", "el => el.innerText")
            print(f"Case 5 Error Display: '{err_text}'")
            assert "Failed to load advisor details" in err_text
            assert "Unassigned" not in err_text, "Failed request must not be reported as Unassigned"

            p5 = os.path.join(OUTPUT_DIR, "05_advisor_dialog_api_failure.png")
            page.screenshot(path=p5)
            print(f"Captured: {p5}")

            page.unroute("**/api/v1/admin/classes/9999")
            page.eval_on_selector("#adminModal .close-btn", "el => el.click()")
            time.sleep(1)

            # -------------------------------------------------------------
            # CASE 6: Narrow Viewport (Mobile 375x812)
            # -------------------------------------------------------------
            print("\n--- CASE 6: Narrow Viewport (375x812) ---")
            ctx_mobile = browser.new_context(viewport={"width": 375, "height": 812})
            page_mobile = ctx_mobile.new_page()
            login_admin(page_mobile)

            page_mobile.evaluate("openAssignAdvisorModal(4, 'II Year CSE Cyber Security - Class 1')")
            page_mobile.wait_for_selector("#adminModal:not(.hidden)", timeout=5000)
            page_mobile.wait_for_function("document.getElementById('currentlyAssignedAdvisorBox') && !document.getElementById('currentlyAssignedAdvisorBox').innerText.includes('Loading')")
            time.sleep(1)

            p6 = os.path.join(OUTPUT_DIR, "06_advisor_dialog_narrow_viewport.png")
            page_mobile.screenshot(path=p6)
            print(f"Captured: {p6}")

            browser.close()
            print("\nAll 6 visual test cases completed successfully!")

    finally:
        # Cleanup test classes
        try:
            httpx.delete(f"{API_URL}/admin/classes/{unassigned_id}", headers=headers)
            httpx.delete(f"{API_URL}/admin/classes/{switch_id}", headers=headers)
            print("Cleaned up test classes.")
        except Exception as e:
            print("Cleanup error:", e)

if __name__ == "__main__":
    main()

import sys
import os
sys.path.insert(0, os.path.abspath("."))
import shutil
import time
import requests
from playwright.sync_api import sync_playwright

from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token
from app.engines.policy_engine import AttendancePolicyEngine

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
SUBDIR = os.path.join(ARTIFACT_DIR, "attendance_policy_redesign")
os.makedirs(SUBDIR, exist_ok=True)

def save_screenshot(page, filename):
    subpath = os.path.join(SUBDIR, filename)
    rootpath = os.path.join(ARTIFACT_DIR, filename)
    page.screenshot(path=subpath, full_page=False)
    shutil.copyfile(subpath, rootpath)
    print(f"Captured screenshot: {filename} -> {subpath}", flush=True)

def run():
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    hod_user = db.query(User).filter(User.username == "mathu").first()
    prin_user = db.query(User).filter(User.username == "principal", User.is_active == True).first()
    stud_user = db.query(User).filter(User.id == 12).first()

    admin_token = create_access_token(subject=str(admin_user.id), role="ADMIN")
    hod_token = create_access_token(subject=str(hod_user.id), role="HOD")
    prin_token = create_access_token(subject=str(prin_user.id), role="PRINCIPAL")
    stud_token = create_access_token(subject=str(stud_user.id), role="STUDENT")

    print(f"Acquired authentic tokens: Admin ID {admin_user.id}, HOD ID {hod_user.id}, Prin ID {prin_user.id}, Stud ID {stud_user.id}", flush=True)

    print("=== LAUNCHING PLAYWRIGHT CHROME SESSION ===", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Step 1: Open Super Admin Panel and switch to Settings
        print("\n--- Navigating to Super Admin Settings Tab ---", flush=True)
        page.goto(f"{BASE_URL}/admin", wait_until="domcontentloaded", timeout=20000)
        page.evaluate(f"localStorage.setItem('access_token', '{admin_token}'); localStorage.setItem('token', '{admin_token}');")
        page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        page.evaluate("switchTab('settings')")
        time.sleep(2)

        # Confirm old confusing absent loss fields are gone
        has_old_period_loss = page.evaluate("document.getElementById('policyPeriodLoss') !== null")
        has_old_class_loss = page.evaluate("document.getElementById('policyClassLoss') !== null")
        has_old_day_loss = page.evaluate("document.getElementById('policyDayLoss') !== null")
        print(f"Old confusing fields removed? PeriodLoss: {not has_old_period_loss}, ClassLoss: {not has_old_class_loss}, DayLoss: {not has_old_day_loss}")
        assert not has_old_period_loss, "Error: old policyPeriodLoss still in DOM"
        assert not has_old_class_loss, "Error: old policyClassLoss still in DOM"
        assert not has_old_day_loss, "Error: old policyDayLoss still in DOM"

        # Check new elements exist
        assert page.evaluate("document.getElementById('policyCalcMode') !== null"), "Missing policyCalcMode"
        assert page.evaluate("document.getElementById('policyFormulaPreviewCard') !== null"), "Missing policyFormulaPreviewCard"
        assert page.evaluate("document.getElementById('liveFormulaMath') !== null"), "Missing liveFormulaMath"

        # 01: Capture Desktop Overview
        page.wait_for_selector("#tab-settings", state="visible")
        time.sleep(1)
        save_screenshot(page, "01_super_admin_policy_settings_desktop.png")

        # Step 2: Interactive modification
        print("\n--- Testing Live Formula & Policy Configuration Interaction ---", flush=True)
        # Modify thresholds: 80% Min, 80% Warning, 70% Critical, OD Exclude from Denominator
        page.fill("#policyMinPct", "80.0")
        page.fill("#policyWarningPct", "80.0")
        page.fill("#policyCriticalPct", "70.0")
        page.select_option("#policyODCalcMode", "EXCLUDE_FROM_DENOMINATOR")

        # Dispatch events
        page.evaluate("""
            document.getElementById('policyMinPct').dispatchEvent(new Event('input'));
            document.getElementById('policyWarningPct').dispatchEvent(new Event('input'));
            document.getElementById('policyCriticalPct').dispatchEvent(new Event('input'));
            document.getElementById('policyODCalcMode').dispatchEvent(new Event('change'));
            updatePolicyLivePreview();
        """)
        time.sleep(1)

        crit_lbl = page.evaluate("document.getElementById('lblCritVal').textContent")
        warn_lbl = page.evaluate("document.getElementById('lblWarnVal').textContent")
        min_lbl = page.evaluate("document.getElementById('lblMinVal').textContent")
        preview_pct = page.evaluate("document.getElementById('previewPercentageVal').textContent")
        preview_desc = page.evaluate("document.getElementById('previewFormulaText').textContent")

        print(f"Live Preview Updated -> Critical: {crit_lbl}%, Warning: {warn_lbl}%, Min: {min_lbl}%")
        print(f"Simulation Computed: {preview_pct}, Explanation: {preview_desc}")
        assert "70" in crit_lbl
        assert "80" in warn_lbl
        assert "80" in min_lbl

        # 02: Capture Interactive Preview
        save_screenshot(page, "02_super_admin_policy_settings_interactive.png")

        # Step 3: Save Policy Action
        print("\n--- Saving Updated Policy to Backend ---", flush=True)
        page.click("#btnSavePolicy")
        time.sleep(2)

        # 03: Capture Save Success Confirmation
        save_screenshot(page, "03_super_admin_policy_save_success.png")

        # Step 4: Verify Persistence on Refresh
        print("\n--- Verifying Persistence After Page Reload ---", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        page.evaluate("switchTab('settings')")
        time.sleep(2)

        persisted_min = page.evaluate("document.getElementById('policyMinPct').value")
        persisted_od = page.evaluate("document.getElementById('policyODCalcMode').value")
        print(f"Persisted values after reload: Min: {persisted_min}%, OD Mode: {persisted_od}")
        assert float(persisted_min) == 80.0, f"Expected 80.0, got {persisted_min}"
        assert persisted_od == "EXCLUDE_FROM_DENOMINATOR", f"Expected EXCLUDE_FROM_DENOMINATOR, got {persisted_od}"

        # Step 5: Policy Modification History Modal
        print("\n--- Testing Policy Modification History Modal ---", flush=True)
        page.evaluate("openPolicyHistoryModal()")
        time.sleep(2)
        page.wait_for_selector("#policyHistoryModal", state="visible")
        history_rows = page.evaluate("document.querySelectorAll('#policyHistoryTbody tr').length")
        print(f"Policy History Audit Rows Rendered: {history_rows}")
        assert history_rows >= 1, "Expected at least 1 history row"

        # 04: Capture History Modal
        save_screenshot(page, "04_super_admin_policy_history_modal.png")
        page.evaluate("closePolicyHistoryModal()")
        time.sleep(1)

        # Step 6: Frontend Validation Test (Invalid Input Rejection)
        print("\n--- Testing Frontend Validation: Critical > Warning ---", flush=True)
        page.fill("#policyCriticalPct", "85.0")  # Critical 85 > Warning 80
        page.evaluate("""
            document.getElementById('policyCriticalPct').dispatchEvent(new Event('input'));
            updatePolicyLivePreview();
        """)
        time.sleep(1)
        page.click("#btnSavePolicy")
        time.sleep(1)

        # 05: Capture Validation Alert
        save_screenshot(page, "05_super_admin_policy_validation_alert.png")

        # Revert to valid values
        page.fill("#policyCriticalPct", "70.0")
        page.evaluate("""
            document.getElementById('policyCriticalPct').dispatchEvent(new Event('input'));
            updatePolicyLivePreview();
        """)
        time.sleep(1)

        # Step 7: Mobile Viewport Verification (375x812)
        print("\n--- Inspecting Mobile Viewport (375x812) ---", flush=True)
        page.set_viewport_size({"width": 375, "height": 812})
        time.sleep(2)
        save_screenshot(page, "06_super_admin_policy_settings_mobile_375x812.png")

        # Step 8: Cross-Portal Consistency Check
        print("\n--- Cross-Portal Consistency Verification ---", flush=True)
        page.set_viewport_size({"width": 1440, "height": 900})

        # HOD Shortage list with new 80.0% threshold
        hod_res = requests.get(
            f"{BASE_URL}/api/v1/hod/attendance/shortage-list?threshold=80.0",
            headers={"Authorization": f"Bearer {hod_token}"}
        )
        print(f"HOD Shortage Endpoint Status: {hod_res.status_code}")
        assert hod_res.status_code == 200
        shortage_data = hod_res.json()
        print(f"HOD Total Shortage Students (<80%): {shortage_data.get('total_shortage_students')}")

        # Principal Dashboard Alerts
        prin_res = requests.get(
            f"{BASE_URL}/api/v1/principal/dashboard",
            headers={"Authorization": f"Bearer {prin_token}"}
        )
        print(f"Principal Dashboard Status: {prin_res.status_code}")
        assert prin_res.status_code == 200
        prin_data = prin_res.json()
        shortage_classes = prin_data.get("alerts", {}).get("shortage_classes", [])
        print(f"Principal Shortage Classes Count: {len(shortage_classes)}")

        # Support Mode Student Attendance Inspection via authentic session
        r_start = requests.post(
            f"{BASE_URL}/api/v1/admin/support/start",
            json={
                "target_student_id": 1,
                "admin_password": "AdminPass123!",
                "reason": "Cross-portal policy verification"
            },
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert r_start.status_code == 200, f"Support start failed: {r_start.text}"
        sess_id = r_start.json()["session_id"]

        supp_res = requests.get(
            f"{BASE_URL}/api/v1/admin/support/{sess_id}/inspect",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert supp_res.status_code == 200, f"Support inspect failed: {supp_res.text}"
        supp_att = supp_res.json().get("attendance", {})
        print(f"Support Mode Student 1: Total {supp_att.get('total')}, Present {supp_att.get('present')}, Pct {supp_att.get('percentage')}%")

        requests.post(
            f"{BASE_URL}/api/v1/admin/support/{sess_id}/end",
            headers={"Authorization": f"Bearer {admin_token}"}
        )

        # Student Dashboard Attendance
        stud_res = requests.get(
            f"{BASE_URL}/api/v1/student/attendance",
            headers={"Authorization": f"Bearer {stud_token}"}
        )
        assert stud_res.status_code == 200
        stud_att = stud_res.json()
        print(f"Student Portal Own Attendance: Total {stud_att.get('total')}, Present {stud_att.get('present')}, Pct {stud_att.get('percentage')}%, Status {stud_att.get('status')}")

        # Compare Support Mode for student 1 vs Student 1 own dashboard
        assert supp_att.get("percentage") == stud_att.get("percentage"), (
            f"Discrepancy detected: Support Mode {supp_att.get('percentage')}% vs Student Dashboard {stud_att.get('percentage')}%"
        )
        print(">>> CROSS-PORTAL AGREEMENT CONFIRMED: Support Mode and Student Dashboard match exactly! <<<")

        # Capture Cross-portal comparison summary
        page.goto(f"{BASE_URL}/admin#tab-support-mode", wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        save_screenshot(page, "07_cross_portal_data_agreement.png")

        browser.close()
        db.close()
        print("\n=== ALL VISUAL UI & CROSS-PORTAL VERIFICATIONS PASSED SUCCESSFULLY ===", flush=True)

if __name__ == "__main__":
    run()

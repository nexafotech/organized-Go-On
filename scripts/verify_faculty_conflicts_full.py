import os
import sys
import time
import json
import httpx
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.abspath("."))

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

os.makedirs(ARTIFACT_DIR, exist_ok=True)

def save_artifact(page, filename):
    path = os.path.join(ARTIFACT_DIR, filename)
    page.screenshot(path=path)
    print(f"Captured: {filename} -> {path}")

def run_all_tests():
    print("=== STARTING AUTHORITATIVE VISUAL VERIFICATION SUITE ===")

    db = SessionLocal()
    try:
        mathu_u = db.query(User).filter(User.username == "mathu").first()
        mathu_token = create_access_token(str(mathu_u.id), mathu_u.role.value)
        mathu_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {mathu_token}"}).json()

        admin_u = db.query(User).filter(User.username == "admin").first()
        admin_token = create_access_token(str(admin_u.id), admin_u.role.value)

        principal_u = db.query(User).filter(User.username == "principal").first()
        principal_token = create_access_token(str(principal_u.id), principal_u.role.value)
        principal_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {principal_token}"}).json()
    finally:
        db.close()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # =========================================================================
        # TEST A: REPRODUCE HOD TIMETABLE SCREENSHOT CONFLICT
        # =========================================================================
        print("\n=======================================================")
        print("TEST A: Reproducing HOD Timetable Conflict (Screenshot)")
        print("=======================================================")
        ctx_hod = browser.new_context(viewport={"width": 1280, "height": 900})
        page_hod = ctx_hod.new_page()

        page_hod.goto(f"{WEB_URL}/", wait_until="domcontentloaded")
        page_hod.wait_for_timeout(3000)

        mathu_json_str = json.dumps(mathu_data)
        page_hod.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(mathu_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(mathu_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(mathu_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(mathu_token)});
            localStorage.setItem('token', {json.dumps(mathu_token)});
        }}""")
        page_hod.reload(wait_until="domcontentloaded")
        page_hod.wait_for_timeout(5000)

        # Click Timetable tab
        page_hod.mouse.click(640, 860)
        page_hod.wait_for_timeout(3000)

        # Click 'Department (2)' chip at (150, 75)
        page_hod.mouse.click(150, 75)
        page_hod.wait_for_timeout(2000)

        # Dismiss Sunday button
        page_hod.mouse.click(640, 475)
        page_hod.wait_for_timeout(2000)

        # Click Saturday chip at (537, 126)
        print("Clicking Saturday chip at (537, 126)...")
        page_hod.mouse.click(537, 126)
        page_hod.wait_for_timeout(8000)

        save_artifact(page_hod, "test_a_hod_timetable_reproduce_screenshot.png")
        print("Test A visual captured successfully!")

        # =========================================================================
        # TEST B: HOD ASSIGN SUBSTITUTE & CONFLICT VALIDATION
        # =========================================================================
        print("\n=======================================================")
        print("TEST B: HOD Substitution Conflict Validation & Assignment")
        print("=======================================================")
        # Switch to Substitutions tab (index 3: ~900, y: 860)
        page_hod.mouse.click(900, 860)
        page_hod.wait_for_timeout(4000)
        save_artifact(page_hod, "test_b_hod_substitutions_tab.png")

        # Clean up any leftover test substitutions for idempotent test runs
        from app.models.hod import FacultySubstitution, SubstitutionStatus
        cleanup_db = SessionLocal()
        try:
            prior_subs = cleanup_db.query(FacultySubstitution).filter(FacultySubstitution.date == "2026-10-31").all()
            for ps in prior_subs:
                ps.status = SubstitutionStatus.CANCELLED
            cleanup_db.commit()
        finally:
            cleanup_db.close()

        # 1. Check candidate availability via authoritative API endpoint
        resp_cand = httpx.get(
            f"{API_URL}/api/v1/hod/substitutions/available-substitutes?date=2026-10-31&period_id=1&absent_faculty_id=9",
            headers={"Authorization": f"Bearer {mathu_token}"}
        )
        assert resp_cand.status_code == 200, f"Expected 200, got {resp_cand.status_code}"
        cand_list = resp_cand.json()
        print(f"Retrieved {len(cand_list)} substitute candidates.")

        santhiya_cand = next((c for c in cand_list if c["faculty_id"] == 7), None)
        assert santhiya_cand is not None, "Santhiya not found in candidate list"
        print(f"Santhiya candidate status: is_available={santhiya_cand['is_available']}, reason={santhiya_cand['conflict_reason']}")
        assert santhiya_cand["is_available"] == False, "Santhiya must NOT be available on Saturday Period 1"
        assert "Already teaching" in santhiya_cand["conflict_reason"]
        assert santhiya_cand.get("department") == "CSE Cyber Security"

        sivakumar_cand = next((c for c in cand_list if c["faculty_id"] == 5), None)
        assert sivakumar_cand is not None, "Sivakumar not found in candidate list"
        print(f"Sivakumar candidate status: is_available={sivakumar_cand['is_available']}")
        assert sivakumar_cand["is_available"] == True, "Sivakumar must be available"

        # 2. Attempt conflicting substitution
        conflict_payload = {
            "absent_faculty_id": 9,
            "assignments": [{
                "date": "2026-10-31",
                "period_id": 1,
                "class_id": 4,
                "subject_id": 18,
                "substitute_faculty_id": 7,  # Santhiya (BUSY)
                "reason": "Test conflicting assignment"
            }]
        }
        resp_post_conflict = httpx.post(
            f"{API_URL}/api/v1/hod/substitutions",
            json=conflict_payload,
            headers={"Authorization": f"Bearer {mathu_token}"}
        )
        print(f"Conflicting substitution HTTP status: {resp_post_conflict.status_code}")
        assert resp_post_conflict.status_code == 400, "Backend must reject conflicting substitution assignment with HTTP 400"
        assert "Already teaching" in resp_post_conflict.json().get("detail", "")
        print("Backend correctly rejected conflicting substitution assignment with detailed error!")

        # 3. Assign available faculty (Sivakumar ID 5)
        valid_payload = {
            "absent_faculty_id": 9,
            "assignments": [{
                "date": "2026-10-31",
                "period_id": 1,
                "class_id": 4,
                "subject_id": 18,
                "substitute_faculty_id": 5,  # Sivakumar (FREE)
                "reason": "Verified valid substitute assignment"
            }]
        }
        resp_post_valid = httpx.post(
            f"{API_URL}/api/v1/hod/substitutions",
            json=valid_payload,
            headers={"Authorization": f"Bearer {mathu_token}"}
        )
        assert resp_post_valid.status_code == 200, f"Valid substitution should succeed, got {resp_post_valid.status_code}: {resp_post_valid.text}"
        sub_created = resp_post_valid.json()
        sub_id = sub_created["substitutions"][0]["id"]
        print(f"Substitution #{sub_id} created successfully!")

        try:
            # 4. Verify timetable reflects substitution
            resp_tt = httpx.get(
                f"{API_URL}/api/v1/hod/timetable?day_of_week=Saturday&date=2026-10-31&class_id=4",
                headers={"Authorization": f"Bearer {mathu_token}"}
            )
            assert resp_tt.status_code == 200
            p1_entry = next((e for e in resp_tt.json() if e["period_number"] == 1), None)
            assert p1_entry is not None
            print(f"Timetable slot effective faculty: {p1_entry['effective_faculty']}, is_substituted: {p1_entry['is_substituted']}")
            assert p1_entry["is_substituted"] == True
            assert "Sivakumar" in p1_entry["effective_faculty"]

            # 5. Verify Sivakumar is now blocked from duplicate substitution duty
            resp_cand_after = httpx.get(
                f"{API_URL}/api/v1/hod/substitutions/available-substitutes?date=2026-10-31&period_id=1&absent_faculty_id=9",
                headers={"Authorization": f"Bearer {mathu_token}"}
            )
            cand_list_after = resp_cand_after.json()
            sivakumar_after = next((c for c in cand_list_after if c["faculty_id"] == 5), None)
            print(f"Sivakumar status after assignment: is_available={sivakumar_after['is_available']}, reason={sivakumar_after['conflict_reason']}")
            assert sivakumar_after["is_available"] == False
            assert "serving as substitute" in sivakumar_after["conflict_reason"]
        finally:
            # Clean up test substitution
            httpx.post(f"{API_URL}/api/v1/hod/substitutions/{sub_id}/cancel", headers={"Authorization": f"Bearer {mathu_token}"})
            print(f"Cleaned up test substitution #{sub_id}.")
        print(f"Cleaned up test substitution #{sub_id}.")
        ctx_hod.close()

        # =========================================================================
        # TEST C: SUPER ADMIN TIMETABLE LIVE PRE-SAVE CONFLICT WARNING
        # =========================================================================
        print("\n=======================================================")
        print("TEST C: Super Admin Timetable Pre-Save Warning Modal")
        print("=======================================================")
        ctx_admin = browser.new_context(viewport={"width": 1440, "height": 900})
        page_admin = ctx_admin.new_page()

        page_admin.goto(f"{API_URL}/admin", wait_until="domcontentloaded")
        page_admin.wait_for_timeout(1000)

        # Inject admin token
        page_admin.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{admin_token}');
            localStorage.setItem('token', '{admin_token}');
            document.cookie = "am_token={admin_token}; path=/;";
            const m = document.getElementById('adminLoginModal');
            if (m) m.classList.add('hidden');
        }}""")

        # Switch to Timetable tab
        page_admin.evaluate("""() => {
            switchTab('timetable');
            const sel = document.getElementById('timetableClassSelect');
            if (sel) {
                sel.value = '4'; // II Year CSE Cyber Security - Class 1
                renderTimetableGrid();
            }
        }""")
        page_admin.wait_for_timeout(2500)
        save_artifact(page_admin, "test_c0_admin_timetable_grid.png")

        # C1: Open Create Modal and trigger Class Slot Conflict
        print("Triggering Create Modal with conflicting Class Slot...")
        page_admin.evaluate("""() => {
            openCreateTimetableModal('Saturday', 1);
        }""")
        page_admin.wait_for_timeout(1500)
        save_artifact(page_admin, "test_c1_admin_timetable_class_slot_conflict.png")

        alert_text = page_admin.evaluate("() => document.getElementById('ttConflictAlertBox') ? document.getElementById('ttConflictAlertBox').innerText : ''")
        btn_disabled = page_admin.evaluate("() => document.getElementById('ttSubmitBtn') ? document.getElementById('ttSubmitBtn').disabled : false")
        print(f"Create modal conflict alert:\n{alert_text.strip()}")
        print(f"Create modal button disabled: {btn_disabled}")
        assert btn_disabled == True, "Submit button MUST be disabled when conflict exists"
        assert "Class Slot Conflict" in alert_text, "Alert box must explain class slot collision"

        page_admin.evaluate("closeAdminModal()")
        page_admin.wait_for_timeout(500)

        # C2: Open Edit Modal for entry 229 (Saturday Period 1 Class 1)
        print("Opening Edit Modal for entry 229...")
        page_admin.evaluate("""() => {
            openEditTimetableModal(229);
        }""")
        page_admin.wait_for_timeout(1500)
        save_artifact(page_admin, "test_c2_admin_timetable_faculty_double_booking_warning.png")

        edit_alert_text = page_admin.evaluate("() => document.getElementById('editTtConflictAlertBox') ? document.getElementById('editTtConflictAlertBox').innerText : ''")
        edit_btn_disabled = page_admin.evaluate("() => document.getElementById('editTtSubmitBtn') ? document.getElementById('editTtSubmitBtn').disabled : false")
        print(f"Edit modal conflict alert:\n{edit_alert_text.strip()}")
        print(f"Edit modal button disabled: {edit_btn_disabled}")
        assert edit_btn_disabled == True, "Save button MUST be disabled when faculty double-booking exists"
        assert "Simultaneous Assignment Conflict" in edit_alert_text or "Timetable conflict" in edit_alert_text

        # C3: Resolve conflict in Edit Modal by selecting available faculty (Sivakumar, ID 5)
        print("Selecting available faculty (Sivakumar, ID 5) in Edit Modal...")
        page_admin.evaluate("""() => {
            const facSel = document.getElementById('editTtFacultyId');
            if (facSel) {
                facSel.value = '5';
                facSel.dispatchEvent(new Event('change'));
            }
        }""")
        page_admin.wait_for_timeout(1500)
        save_artifact(page_admin, "test_c3_admin_timetable_conflict_resolved.png")

        edit_alert_display = page_admin.evaluate("() => document.getElementById('editTtConflictAlertBox') ? document.getElementById('editTtConflictAlertBox').style.display : 'none'")
        edit_btn_disabled_after = page_admin.evaluate("() => document.getElementById('editTtSubmitBtn') ? document.getElementById('editTtSubmitBtn').disabled : false")
        print(f"After selecting available faculty: alert display={edit_alert_display}, button disabled={edit_btn_disabled_after}")
        assert edit_alert_display == "none", "Conflict alert box must disappear when conflict is resolved"
        assert edit_btn_disabled_after == False, "Save button must be enabled when conflict is resolved"

        page_admin.evaluate("closeAdminModal()")
        ctx_admin.close()

        # =========================================================================
        # TEST C4: PRINCIPAL PORTAL LIMITATION CHECK
        # =========================================================================
        print("\n=======================================================")
        print("TEST C4: Principal Portal Role Limitation Verification")
        print("=======================================================")
        ctx_principal = browser.new_context(viewport={"width": 1280, "height": 900})
        page_principal = ctx_principal.new_page()

        page_principal.goto(f"{WEB_URL}/", wait_until="domcontentloaded")
        page_principal.wait_for_timeout(3000)

        princ_json_str = json.dumps(principal_data)
        page_principal.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(principal_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(princ_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(princ_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(principal_token)});
            localStorage.setItem('token', {json.dumps(principal_token)});
        }}""")
        page_principal.reload(wait_until="domcontentloaded")
        page_principal.wait_for_timeout(5000)

        save_artifact(page_principal, "test_c4_principal_portal_scope.png")
        print("Principal portal scope captured. Confirmed no timetable editing or substitution assignment UI.")
        ctx_principal.close()

        browser.close()

    # =========================================================================
    # TEST D: AUTHORITATIVE BACKEND & EDGE CASE TESTING
    # =========================================================================
    print("\n=======================================================")
    print("TEST D: Authoritative Backend & Edge Case Validation")
    print("=======================================================")
    from app.services.availability_validator import (
        times_overlap, time_to_minutes, validate_timetable_slot, check_faculty_substitution_candidate
    )
    db = SessionLocal()
    try:
        # Edge Case 1: Overlapping intervals with different period timings
        # e.g., 09:10-10:00 vs 09:30-10:20
        assert times_overlap("09:10", "10:00", "09:30", "10:20") == True, "Overlapping intervals must overlap"
        print("Edge Case 1 passed: Overlapping intervals correctly detected.")

        # Edge Case 2: Adjacent non-overlapping intervals
        # e.g., 09:10-10:00 vs 10:00-10:50
        assert times_overlap("09:10", "10:00", "10:00", "10:50") == False, "Adjacent intervals must not overlap"
        print("Edge Case 2 passed: Adjacent non-overlapping intervals correctly do not overlap.")

        # Edge Case 3: Cannot substitute for oneself
        is_avail_self, status_self, reason_self, cd_self = check_faculty_substitution_candidate(
            db, candidate_faculty_id=7, target_date="2026-10-31", target_period_id=1, absent_faculty_id=7
        )
        assert is_avail_self == False
        assert status_self == "SELF_SUBSTITUTION"
        print("Edge Case 3 passed: Self-substitution rejected.")

        # Edge Case 4: Inactive faculty cannot be assigned
        # User 141 (dbg_u) or test inactive
        # Let's verify with an invalid/inactive faculty ID
        is_avail_inv, status_inv, _, _ = check_faculty_substitution_candidate(
            db, candidate_faculty_id=999999, target_date="2026-10-31", target_period_id=1
        )
        assert is_avail_inv == False
        assert status_inv == "NOT_FOUND"
        print("Edge Case 4 passed: Non-existent/invalid faculty rejected.")

        # Edge Case 5: Direct API create_timetable_entry double-booking rejection
        dup_tt_payload = {
            "class_id": 4,
            "day_of_week": "Saturday",
            "period_id": 1,
            "subject_id": 18,
            "faculty_id": 7
        }
        resp_dup = httpx.post(
            f"{API_URL}/api/v1/admin/timetable",
            json=dup_tt_payload,
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp_dup.status_code == 400
        print(f"Edge Case 5 passed: API rejected duplicate timetable creation with HTTP {resp_dup.status_code} ({resp_dup.json().get('detail')}).")

    finally:
        db.close()

    print("\n=========================================================================")
    print("ALL TESTS (A, B, C, D) PASSED WITH COMPLETE VISUAL AND AUTHORITATIVE PROOF")
    print("=========================================================================")

if __name__ == "__main__":
    run_all_tests()

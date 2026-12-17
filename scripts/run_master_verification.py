import sys
import os
import time
import json
import httpx
import requests
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models import User, Faculty, Student, ClassSection, Subject, Period

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

CHROME_EXEC = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"

def get_auth_data():
    # 1. Admin
    r_admin = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "admin@college.edu", "password": "AdminPass123!"})
    assert r_admin.status_code == 200, f"Admin login failed: {r_admin.text}"
    admin_token = r_admin.json()["access_token"]

    # 2. Principal
    r_prin = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
    assert r_prin.status_code == 200, f"Principal login failed: {r_prin.text}"
    prin_token = r_prin.json()["access_token"]
    r_prin_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {prin_token}"})
    prin_user_str = json.dumps(r_prin_me.json())

    # 3. HOD
    r_hod = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "hod_cse", "password": "HodPass123!"})
    assert r_hod.status_code == 200, f"HOD login failed: {r_hod.text}"
    hod_token = r_hod.json()["access_token"]
    r_hod_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {hod_token}"})
    hod_user_str = json.dumps(r_hod_me.json())

    return {
        "admin_token": admin_token,
        "prin_token": prin_token,
        "prin_user_str": prin_user_str,
        "hod_token": hod_token,
        "hod_user_str": hod_user_str
    }

def main():
    print("=" * 80, flush=True)
    print("GO-ON MASTER TASK: REAL-TIME PORTAL SYNCHRONIZATION & E2E VERIFICATION", flush=True)
    print("=" * 80, flush=True)

    auth = get_auth_data()
    admin_token = auth["admin_token"]
    prin_token = auth["prin_token"]
    prin_user_str = auth["prin_user_str"]
    hod_token = auth["hod_token"]
    hod_user_str = auth["hod_user_str"]

    headers_admin = {"Authorization": f"Bearer {admin_token}"}
    headers_prin = {"Authorization": f"Bearer {prin_token}"}
    headers_hod = {"Authorization": f"Bearer {hod_token}"}

    # ─────────────────────────────────────────────────────────────
    # STEP 1: DATABASE RECONCILIATION & METRIC AUDIT
    # ─────────────────────────────────────────────────────────────
    print("\n[STEP 1] DATABASE RECONCILIATION & RECONCILED METRICS AUDIT", flush=True)
    with SessionLocal() as db:
        db_students = db.query(Student).filter(Student.is_deleted == False).count()
        db_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(User.is_active == True).count()
        db_classes = db.query(ClassSection).count()
        db_subjects = db.query(Subject).count()
        db_periods = db.query(Period).count()

        cse_students = db.query(Student).filter(Student.is_active == True, Student.department == "CSE Cyber Security").count()
        cse_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(User.is_active == True, Faculty.is_deleted == False, Faculty.department == "CSE Cyber Security").count()
        cse_classes = db.query(ClassSection).join(Student, Student.class_id == ClassSection.id).filter(Student.department == "CSE Cyber Security", Student.is_active == True).distinct().count()

    print(f"  • DB Total Active Students:   {db_students}")
    print(f"  • DB Total Active Faculty:    {db_faculty}")
    print(f"  • DB Total Classes:           {db_classes}")
    print(f"  • DB Total Subjects:          {db_subjects}")
    print(f"  • DB Total Periods:           {db_periods}")
    print(f"  • CSE Cyber Security Students:{cse_students}")
    print(f"  • CSE Cyber Security Faculty: {cse_faculty}")
    print(f"  • CSE Cyber Security Classes: {cse_classes}")

    # Verify Super Admin API counts
    r_adm_stud = requests.get(f"{API_URL}/api/v1/admin/students", headers=headers_admin)
    assert r_adm_stud.status_code == 200, f"Super Admin students API failed: {r_adm_stud.status_code}"
    adm_stud_count = len(r_adm_stud.json())
    print(f"  ✓ Super Admin Students Count: {adm_stud_count} (matches DB: {adm_stud_count == db_students})")
    assert adm_stud_count == db_students, f"Mismatch: Admin={adm_stud_count} vs DB={db_students}"

    # Verify Principal Dashboard API counts
    r_prin_dash = requests.get(f"{API_URL}/api/v1/principal/dashboard", headers=headers_prin)
    assert r_prin_dash.status_code == 200, f"Principal dashboard API failed: {r_prin_dash.status_code}"
    prin_data = r_prin_dash.json()
    prin_metrics = prin_data.get("metrics", {})
    print(f"  ✓ Principal Metrics: Students={prin_metrics.get('total_students')}, Faculty={prin_metrics.get('total_faculty')}, Classes={prin_metrics.get('total_class_sections')}")
    assert prin_metrics.get("total_students") == db_students, f"Principal student mismatch: {prin_metrics.get('total_students')} vs {db_students}"
    assert prin_metrics.get("overall_attendance_rate") == 0.0, f"Fake 99.5% attendance detected in Principal! Found {prin_metrics.get('overall_attendance_rate')}%"
    assert prin_metrics.get("pending_approvals_count") == 0, f"Approvals feature not removed! Found {prin_metrics.get('pending_approvals_count')}"

    # Verify HOD Dashboard API counts
    r_hod_dash = requests.get(f"{API_URL}/api/v1/hod/dashboard", headers=headers_hod)
    assert r_hod_dash.status_code == 200, f"HOD dashboard API failed: {r_hod_dash.status_code}"
    hod_data = r_hod_dash.json()
    hod_metrics = hod_data.get("metrics", {})
    print(f"  ✓ HOD Metrics (CSE Cyber Security): Students={hod_metrics.get('total_students')}, Faculty={hod_metrics.get('total_faculty')}, Classes={hod_metrics.get('total_classes')}")
    assert hod_metrics.get("total_students") == cse_students, f"HOD student mismatch: {hod_metrics.get('total_students')} vs {cse_students}"
    assert hod_metrics.get("total_faculty") == cse_faculty, f"HOD faculty mismatch: {hod_metrics.get('total_faculty')} vs {cse_faculty}"
    assert hod_data.get("today_attendance", {}).get("attendance_percentage") == 0.0, f"Fake 99.5% attendance detected in HOD! Found {hod_data.get('today_attendance', {}).get('attendance_percentage')}%"

    # Verify HOD students list scoping (no cross-department leakage)
    r_hod_stud = requests.get(f"{API_URL}/api/v1/hod/students?page_size=100", headers=headers_hod)
    assert r_hod_stud.status_code == 200, f"HOD students API failed: {r_hod_stud.status_code}"
    hod_stud_data = r_hod_stud.json()
    hod_stud_items = hod_stud_data.get("items", [])
    hod_stud_total = hod_stud_data.get("total", len(hod_stud_items))
    print(f"  ✓ HOD Students Total: {hod_stud_total} (matches CSE DB: {hod_stud_total == cse_students})")
    assert hod_stud_total == cse_students, f"HOD students list mismatch: {hod_stud_total} vs {cse_students}"
    non_cse = [s for s in hod_stud_items if s.get("department") != "CSE Cyber Security"]
    assert len(non_cse) == 0, f"Cross-department leakage detected! Found {len(non_cse)} non-CSE students"
    print("  ✓ Zero cross-department leakage verified! All students belong to CSE Cyber Security.")

    # ─────────────────────────────────────────────────────────────
    # STEP 2: REPORTS & EXPORTS VERIFICATION
    # ─────────────────────────────────────────────────────────────
    print("\n[STEP 2] REPORTS & EXPORT DOWNLOAD VERIFICATION", flush=True)
    # Principal Attendance Excel
    r_prin_att_xls = requests.get(f"{API_URL}/api/v1/principal/reports/attendance/excel", headers=headers_prin)
    assert r_prin_att_xls.status_code == 200, f"Principal Attendance Excel failed: {r_prin_att_xls.status_code}"
    assert len(r_prin_att_xls.content) > 1000, "Principal Attendance Excel empty!"
    print(f"  ✓ Principal Attendance Excel: {len(r_prin_att_xls.content)} bytes generated successfully.")

    # Principal Attendance PDF
    r_prin_att_pdf = requests.get(f"{API_URL}/api/v1/principal/reports/attendance/pdf", headers=headers_prin)
    assert r_prin_att_pdf.status_code == 200, f"Principal Attendance PDF failed: {r_prin_att_pdf.status_code}"
    assert r_prin_att_pdf.content.startswith(b"%PDF"), "Principal Attendance PDF not a valid PDF!"
    print(f"  ✓ Principal Attendance PDF: {len(r_prin_att_pdf.content)} bytes valid PDF generated successfully.")

    # Principal Department Performance Excel & PDF
    r_prin_dept_xls = requests.get(f"{API_URL}/api/v1/principal/reports/departments/excel", headers=headers_prin)
    assert r_prin_dept_xls.status_code == 200, f"Principal Dept Excel failed: {r_prin_dept_xls.status_code}"
    r_prin_dept_pdf = requests.get(f"{API_URL}/api/v1/principal/reports/departments/pdf", headers=headers_prin)
    assert r_prin_dept_pdf.status_code == 200, f"Principal Dept PDF failed: {r_prin_dept_pdf.status_code}"
    assert r_prin_dept_pdf.content.startswith(b"%PDF"), "Principal Dept PDF not a valid PDF!"
    print(f"  ✓ Principal Department Performance Reports: Excel ({len(r_prin_dept_xls.content)} bytes), PDF ({len(r_prin_dept_pdf.content)} bytes) verified.")

    # HOD Attendance Excel & PDF
    r_hod_att_xls = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/excel", headers=headers_hod)
    assert r_hod_att_xls.status_code == 200, f"HOD Attendance Excel failed: {r_hod_att_xls.status_code}"
    r_hod_att_pdf = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/pdf", headers=headers_hod)
    assert r_hod_att_pdf.status_code == 200, f"HOD Attendance PDF failed: {r_hod_att_pdf.status_code}"
    assert r_hod_att_pdf.content.startswith(b"%PDF"), "HOD Attendance PDF not a valid PDF!"
    print(f"  ✓ HOD Attendance Reports: Excel ({len(r_hod_att_xls.content)} bytes), PDF ({len(r_hod_att_pdf.content)} bytes) verified.")

    # HOD Substitutions Excel & PDF
    r_hod_sub_xls = requests.get(f"{API_URL}/api/v1/hod/reports/substitutions/excel", headers=headers_hod)
    assert r_hod_sub_xls.status_code == 200, f"HOD Substitutions Excel failed: {r_hod_sub_xls.status_code}"
    r_hod_sub_pdf = requests.get(f"{API_URL}/api/v1/hod/reports/substitutions/pdf", headers=headers_hod)
    assert r_hod_sub_pdf.status_code == 200, f"HOD Substitutions PDF failed: {r_hod_sub_pdf.status_code}"
    assert r_hod_sub_pdf.content.startswith(b"%PDF"), "HOD Substitutions PDF not a valid PDF!"
    print(f"  ✓ HOD Substitutions Reports: Excel ({len(r_hod_sub_xls.content)} bytes), PDF ({len(r_hod_sub_pdf.content)} bytes) verified.")

    # ─────────────────────────────────────────────────────────────
    # STEP 3: REAL-TIME DATA SYNCHRONIZATION LATENCY
    # ─────────────────────────────────────────────────────────────
    print("\n[STEP 3] REAL-TIME DATA SYNCHRONIZATION LATENCY MEASUREMENT", flush=True)
    sync_status_before = requests.get(f"{API_URL}/api/v1/sync/status").json()
    ver_before = sync_status_before["global_version"]
    print(f"  [*] Initial SyncBus version: {ver_before}")

    t_start = time.perf_counter()
    test_sub_code = f"SYNC{int(time.time())%10000}"
    create_sub_resp = requests.post(f"{API_URL}/api/v1/admin/subjects", json={
        "code": test_sub_code,
        "name": f"Sync Latency Benchmark {test_sub_code}",
        "description": "Benchmark subject"
    }, headers=headers_admin)
    assert create_sub_resp.status_code == 201, f"Create subject failed: {create_sub_resp.status_code}"
    test_sub_id = create_sub_resp.json()["id"]

    sync_status_after = requests.get(f"{API_URL}/api/v1/sync/status?last_version={ver_before}").json()
    latency_ms = (time.perf_counter() - t_start) * 1000.0
    ver_after = sync_status_after["global_version"]
    events = sync_status_after.get("events", [])
    print(f"  ✓ Mutation published and detected by SyncBus in {latency_ms:.2f} ms!")
    print(f"  ✓ Global version incremented: {ver_before} -> {ver_after}")
    assert ver_after > ver_before, "Version did not increment!"
    assert any(e.get("entity") == "subjects" and e.get("action") == "CREATE" for e in events)

    # Clean up
    requests.delete(f"{API_URL}/api/v1/admin/subjects/{test_sub_id}", headers=headers_admin)
    print("  ✓ Cleaned up benchmark subject.")

    # ─────────────────────────────────────────────────────────────
    # STEP 4: PLAYWRIGHT BROWSER AUTOMATION & SCREENSHOT CAPTURES
    # ─────────────────────────────────────────────────────────────
    print("\n[STEP 4] PLAYWRIGHT BROWSER AUTOMATION & VISUAL UI CAPTURE", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=['--no-sandbox', '--disable-gpu']
        )

        # ── 4A: Super Admin (Desktop 1440x900) ──
        print("  [*] Capturing Super Admin Portal...", flush=True)
        ctx_admin = browser.new_context(viewport={"width": 1440, "height": 900})
        page_adm = ctx_admin.new_page()
        page_adm.goto(f"{BASE_URL}/admin", wait_until="networkidle")
        page_adm.evaluate(f'''() => {{
            localStorage.setItem("access_token", "{admin_token}");
            localStorage.setItem("user_role", "admin");
            localStorage.setItem("theme_mode", "light");
        }}''')
        page_adm.reload(wait_until="networkidle")
        time.sleep(3)
        shot_adm_light = os.path.join(ARTIFACT_DIR, "portal_01_super_admin_desktop.png")
        page_adm.screenshot(path=shot_adm_light, full_page=True)
        print(f"    ✓ [1/14] Super Admin Light: {shot_adm_light}")

        # Dark theme
        page_adm.evaluate('''() => {
            document.body.classList.add("dark");
            document.documentElement.classList.add("dark");
            localStorage.setItem("theme_mode", "dark");
        }''')
        time.sleep(1)
        shot_adm_dark = os.path.join(ARTIFACT_DIR, "portal_02_super_admin_dark.png")
        page_adm.screenshot(path=shot_adm_dark, full_page=True)
        print(f"    ✓ [2/14] Super Admin Dark: {shot_adm_dark}")
        ctx_admin.close()

        # ── 4B: Principal Portal (Desktop 1280x800) ──
        print("  [*] Capturing Principal Portal (Desktop)...", flush=True)
        ctx_prin_desk = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        page_prin = ctx_prin_desk.new_page()
        page_prin.goto(BASE_URL, wait_until="domcontentloaded")
        page_prin.evaluate(f'''() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(prin_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(prin_user_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_theme_mode', 'light');
        }}''')
        page_prin.reload(wait_until="domcontentloaded")
        time.sleep(6)

        shot_prin_overview_light = os.path.join(ARTIFACT_DIR, "portal_03_principal_overview_light.png")
        page_prin.screenshot(path=shot_prin_overview_light)
        print(f"    ✓ [3/14] Principal Overview Light: {shot_prin_overview_light}")

        # Dark theme toggle (theme button in AppBar: around x=1190, y=28)
        page_prin.mouse.click(1190, 28)
        time.sleep(3)
        shot_prin_overview_dark = os.path.join(ARTIFACT_DIR, "portal_04_principal_overview_dark.png")
        page_prin.screenshot(path=shot_prin_overview_dark)
        print(f"    ✓ [4/14] Principal Overview Dark: {shot_prin_overview_dark}")

        # Switch back to Light mode
        page_prin.mouse.click(1190, 28)
        time.sleep(2)

        # Tab 1: Departments (TabBar is at y ~ 95, tab 1 is around x=160, y=95)
        page_prin.mouse.click(160, 95)
        time.sleep(3)
        shot_prin_depts = os.path.join(ARTIFACT_DIR, "portal_05_principal_departments.png")
        page_prin.screenshot(path=shot_prin_depts)
        print(f"    ✓ [5/14] Principal Departments Tab: {shot_prin_depts}")

        # Tab 3: Reports (around x=360, y=95)
        page_prin.mouse.click(360, 95)
        time.sleep(3)
        shot_prin_reports = os.path.join(ARTIFACT_DIR, "portal_06_principal_reports.png")
        page_prin.screenshot(path=shot_prin_reports)
        print(f"    ✓ [6/14] Principal Reports Tab: {shot_prin_reports}")
        ctx_prin_desk.close()

        # ── 4C: Principal Portal (Mobile 375x812) ──
        print("  [*] Capturing Principal Portal (Mobile)...", flush=True)
        ctx_prin_mob = browser.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2)
        page_prin_mob = ctx_prin_mob.new_page()
        page_prin_mob.goto(BASE_URL, wait_until="domcontentloaded")
        page_prin_mob.evaluate(f'''() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(prin_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(prin_user_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_theme_mode', 'light');
        }}''')
        page_prin_mob.reload(wait_until="domcontentloaded")
        time.sleep(6)
        shot_prin_mob_light = os.path.join(ARTIFACT_DIR, "portal_07_principal_mobile_light.png")
        page_prin_mob.screenshot(path=shot_prin_mob_light)
        print(f"    ✓ [7/14] Principal Mobile Light: {shot_prin_mob_light}")

        # Mobile Dark theme (Theme toggle around x=310, y=30)
        page_prin_mob.mouse.click(310, 30)
        time.sleep(3)
        shot_prin_mob_dark = os.path.join(ARTIFACT_DIR, "portal_08_principal_mobile_dark.png")
        page_prin_mob.screenshot(path=shot_prin_mob_dark)
        print(f"    ✓ [8/14] Principal Mobile Dark: {shot_prin_mob_dark}")
        ctx_prin_mob.close()

        # ── 4D: HOD Portal (Desktop 1280x800) ──
        print("  [*] Capturing HOD Portal (Desktop)...", flush=True)
        ctx_hod_desk = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        page_hod = ctx_hod_desk.new_page()
        page_hod.goto(BASE_URL, wait_until="domcontentloaded")
        page_hod.evaluate(f'''() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_theme_mode', 'light');
        }}''')
        page_hod.reload(wait_until="domcontentloaded")
        time.sleep(6)

        shot_hod_overview_light = os.path.join(ARTIFACT_DIR, "portal_09_hod_overview_light.png")
        page_hod.screenshot(path=shot_hod_overview_light)
        print(f"    ✓ [9/14] HOD Overview Light: {shot_hod_overview_light}")

        # HOD Dark theme (Theme toggle around x=1190, y=28)
        page_hod.mouse.click(1190, 28)
        time.sleep(3)
        shot_hod_overview_dark = os.path.join(ARTIFACT_DIR, "portal_10_hod_overview_dark.png")
        page_hod.screenshot(path=shot_hod_overview_dark)
        print(f"    ✓ [10/14] HOD Overview Dark: {shot_hod_overview_dark}")

        # Back to light mode
        page_hod.mouse.click(1190, 28)
        time.sleep(2)

        # Navigation Bar:
        # 5 items across 1280px at bottom (y ~ 765):
        # Index 0: Overview (~128)
        # Index 1: Students (~384)
        # Index 2: Timetable (~640)
        # Index 3: Substitute (~896)
        # Index 4: Support (~1152)

        # Tab 2: Timetable (Combined Department View)
        page_hod.mouse.click(640, 765)
        time.sleep(4)
        shot_hod_timetable_comb = os.path.join(ARTIFACT_DIR, "portal_11_hod_combined_timetable.png")
        page_hod.screenshot(path=shot_hod_timetable_comb)
        print(f"    ✓ [11/14] HOD Combined Timetable: {shot_hod_timetable_comb}")

        # Click Individual Section toggle/button (top mode selector in timetable tab around x=200, y=75)
        page_hod.mouse.click(200, 75)
        time.sleep(3)
        shot_hod_timetable_indiv = os.path.join(ARTIFACT_DIR, "portal_12_hod_individual_timetable.png")
        page_hod.screenshot(path=shot_hod_timetable_indiv)
        print(f"    ✓ [12/14] HOD Individual Class Timetable: {shot_hod_timetable_indiv}")

        # Tab 1: Students Tab (strictly scoped to CSE Cyber Security)
        page_hod.mouse.click(384, 765)
        time.sleep(4)
        shot_hod_students = os.path.join(ARTIFACT_DIR, "portal_13_hod_students_scoped.png")
        page_hod.screenshot(path=shot_hod_students)
        print(f"    ✓ [13/14] HOD Scoped Students Tab: {shot_hod_students}")
        ctx_hod_desk.close()

        # ── 4E: HOD Portal (Mobile 375x812) ──
        print("  [*] Capturing HOD Portal (Mobile)...", flush=True)
        ctx_hod_mob = browser.new_context(viewport={"width": 375, "height": 812}, device_scale_factor=2)
        page_hod_mob = ctx_hod_mob.new_page()
        page_hod_mob.goto(BASE_URL, wait_until="domcontentloaded")
        page_hod_mob.evaluate(f'''() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_theme_mode', 'light');
        }}''')
        page_hod_mob.reload(wait_until="domcontentloaded")
        time.sleep(6)
        shot_hod_mob_light = os.path.join(ARTIFACT_DIR, "portal_14_hod_mobile_light.png")
        page_hod_mob.screenshot(path=shot_hod_mob_light)
        print(f"    ✓ [14/14] HOD Mobile Light: {shot_hod_mob_light}")
        ctx_hod_mob.close()

        browser.close()

    print("\n" + "=" * 80, flush=True)
    print("ALL VERIFICATION STEPS AND SCREENSHOTS COMPLETED SUCCESSFULLY!", flush=True)
    print("=" * 80, flush=True)

if __name__ == "__main__":
    main()

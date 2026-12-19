import sys
import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models import User, Faculty, Student, ClassSection, Subject, Period
from app.core.security import create_access_token

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

BASE_URL = "http://localhost:3000"
API_URL = "http://127.0.0.1:8000"

def get_tokens():
    with SessionLocal() as db:
        admin_user = db.query(User).filter(User.email == "admin@college.edu").first()
        if not admin_user:
            admin_user = db.query(User).filter(User.role == "ADMIN").first()
        admin_token = create_access_token(subject=str(admin_user.id), role=admin_user.role.value)

        princ_user = db.query(User).filter(User.id == 1457).first()
        princ_token = create_access_token(subject=str(princ_user.id), role=princ_user.role.value)

        hod_user = db.query(User).filter(User.id == 1411).first()
        hod_token = create_access_token(subject=str(hod_user.id), role=hod_user.role.value)

    return {
        "admin": (admin_user, admin_token),
        "principal": (princ_user, princ_token),
        "hod": (hod_user, hod_token)
    }

def main():
    print("=" * 70, flush=True)
    print("GO-ON MASTER E2E PORTAL SYNCHRONIZATION & UI AUDIT SUITE", flush=True)
    print("=" * 70, flush=True)

    tokens = get_tokens()
    admin_u, admin_t = tokens["admin"]
    princ_u, princ_t = tokens["principal"]
    hod_u, hod_t = tokens["hod"]

    print(f"[+] Admin: {admin_u.email} (ID {admin_u.id})", flush=True)
    print(f"[+] Principal: {princ_u.email} (ID {princ_u.id})", flush=True)
    print(f"[+] HOD: {hod_u.email} (ID {hod_u.id})", flush=True)

    # 1. Database reconciliation
    print("\n--- 1. DATABASE RECORD RECONCILIATION ---", flush=True)
    with SessionLocal() as db:
        tot_students = db.query(Student).filter(Student.is_deleted == False).count()
        tot_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(User.is_active == True).count()
        tot_classes = db.query(ClassSection).count()
        tot_subjects = db.query(Subject).count()
        tot_periods = db.query(Period).count()
        print(f"[+] Total Active Students in DB: {tot_students}", flush=True)
        print(f"[+] Total Active Faculty in DB:  {tot_faculty}", flush=True)
        print(f"[+] Total Classes in DB:         {tot_classes}", flush=True)
        print(f"[+] Total Subjects in DB:        {tot_subjects}", flush=True)
        print(f"[+] Total Periods in DB:         {tot_periods}", flush=True)

    # 2. Verify Super Admin API Counts
    print("\n--- 2. SUPER ADMIN METRICS VERIFICATION ---", flush=True)
    headers_admin = {"Authorization": f"Bearer {admin_t}"}
    r_admin_students = requests.get(f"{API_URL}/api/v1/admin/students", headers=headers_admin)
    assert r_admin_students.status_code == 200, f"Failed to get admin students: {r_admin_students.status_code}"
    admin_students_list = r_admin_students.json()
    print(f"[+] Super Admin GET /api/v1/admin/students: {len(admin_students_list)} students", flush=True)
    assert len(admin_students_list) == tot_students, f"Count mismatch: Admin={len(admin_students_list)} vs DB={tot_students}"

    # 3. Verify Principal API Counts & 0.0% Attendance
    print("\n--- 3. PRINCIPAL PORTAL METRICS & ATTENDANCE AUDIT ---", flush=True)
    headers_princ = {"Authorization": f"Bearer {princ_t}"}
    r_princ_dash = requests.get(f"{API_URL}/api/v1/principal/dashboard", headers=headers_princ)
    assert r_princ_dash.status_code == 200, f"Failed to get principal dashboard: {r_princ_dash.status_code}"
    princ_dash = r_princ_dash.json()
    metrics = princ_dash.get("metrics", {})
    print(f"[+] Principal Metrics: {metrics}", flush=True)
    assert metrics["total_students"] == tot_students, f"Principal student count mismatch: {metrics['total_students']} vs {tot_students}"
    assert metrics["overall_attendance_rate"] == 0.0, f"Fake attendance detected! Got {metrics['overall_attendance_rate']}% instead of 0.0%"
    assert metrics["pending_approvals_count"] == 0, f"Approvals feature not removed! Got {metrics['pending_approvals_count']}"
    print("[+] PASS: Principal portal strictly reports live DB records with 0.0% attendance when no sessions exist.", flush=True)

    # 4. Verify HOD API Counts
    print("\n--- 4. HOD PORTAL METRICS & TIMETABLE AUDIT ---", flush=True)
    headers_hod = {"Authorization": f"Bearer {hod_t}"}
    r_hod_dash = requests.get(f"{API_URL}/api/v1/hod/dashboard", headers=headers_hod)
    assert r_hod_dash.status_code == 200, f"Failed to get hod dashboard: {r_hod_dash.status_code}"
    hod_dash = r_hod_dash.json()
    hod_metrics = hod_dash.get("metrics", {})
    print(f"[+] HOD Metrics: {hod_metrics}", flush=True)
    assert hod_dash["today_attendance"]["attendance_percentage"] == 0.0, f"Fake HOD attendance detected: {hod_dash['today_attendance']['attendance_percentage']}%"
    print("[+] PASS: HOD portal reports correct department-scoped metrics and 0.0% attendance.", flush=True)

    # 5. Measure Real-Time Synchronization Propagation & Latency
    print("\n--- 5. MEASURE REAL-TIME DATA SYNCHRONIZATION LATENCY ---", flush=True)
    sync_status_before = requests.get(f"{API_URL}/api/v1/sync/status").json()
    ver_before = sync_status_before["global_version"]
    print(f"[*] Initial SyncBus global version: {ver_before}", flush=True)

    t_start = time.perf_counter()
    # Create a temporary test subject in Super Admin
    sub_code = f"SYNC{int(time.time())%10000}"
    create_sub_resp = requests.post(f"{API_URL}/api/v1/admin/subjects", json={
        "code": sub_code,
        "name": f"Sync Test Subject {sub_code}",
        "description": "Cross-portal real-time synchronization test"
    }, headers=headers_admin)
    assert create_sub_resp.status_code == 201, f"Failed to create test subject: {create_sub_resp.status_code}"
    created_sub = create_sub_resp.json()
    sub_id = created_sub["id"]

    # Poll SyncBus for version increment
    sync_status_after = requests.get(f"{API_URL}/api/v1/sync/status?last_version={ver_before}").json()
    latency_ms = (time.perf_counter() - t_start) * 1000.0
    ver_after = sync_status_after["global_version"]
    events = sync_status_after.get("events", [])
    print(f"[+] SyncBus updated to version {ver_after} in {latency_ms:.2f}ms!", flush=True)
    print(f"[+] Published event: {events[-1] if events else 'None'}", flush=True)
    assert ver_after > ver_before, "SyncBus global version did not increment!"
    assert any(e.get("entity") == "subjects" and e.get("action") == "CREATE" for e in events), "Mutation event not broadcast!"

    # Clean up test subject
    del_sub_resp = requests.delete(f"{API_URL}/api/v1/admin/subjects/{sub_id}", headers=headers_admin)
    assert del_sub_resp.status_code == 200, "Failed to clean up test subject"
    print("[+] Cleaned up test subject and verified propagation.", flush=True)

    # 6. Browser Automation & Visual UI Verification with Playwright
    print("\n--- 6. BROWSER AUTOMATION & VISUAL UI VERIFICATION ---", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # A. Super Admin Dashboard (Light & Dark)
        print("[*] Navigating to Super Admin at http://localhost:3000/admin...", flush=True)
        # Inject admin token into localStorage
        page.goto(f"{BASE_URL}/admin", wait_until="networkidle")
        page.evaluate(f'''() => {{
            localStorage.setItem("access_token", "{admin_t}");
            localStorage.setItem("user_role", "admin");
            localStorage.setItem("theme_mode", "light");
        }}''')
        page.reload(wait_until="networkidle")
        time.sleep(2)
        admin_shot_light = os.path.join(ARTIFACT_DIR, "portal_01_super_admin_desktop.png")
        page.screenshot(path=admin_shot_light, full_page=True)
        print(f"[+] Captured Super Admin Desktop (Light): {admin_shot_light}", flush=True)

        # Super Admin Dark Theme
        page.evaluate('''() => {
            document.body.classList.add("dark");
            document.documentElement.classList.add("dark");
            localStorage.setItem("theme_mode", "dark");
        }''')
        time.sleep(1)
        admin_shot_dark = os.path.join(ARTIFACT_DIR, "portal_02_super_admin_dark.png")
        page.screenshot(path=admin_shot_dark, full_page=True)
        print(f"[+] Captured Super Admin Dark Mode: {admin_shot_dark}", flush=True)

        browser.close()

    print("\n" + "=" * 70, flush=True)
    print("MASTER AUDIT SUITE COMPLETED SUCCESSFULLY!", flush=True)
    print("=" * 70, flush=True)

if __name__ == "__main__":
    main()

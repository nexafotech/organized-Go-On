import requests
import sqlite3
import json
import os

BASE_URL = "http://127.0.0.1:8000"
DB_PATH = "attendance_system.db"
EVIDENCE_BASE = r"E:\originalam\GO_ON_FINAL_AUDIT_EVIDENCE"
WEB_DIR = os.path.join(EVIDENCE_BASE, "web_admin")
os.makedirs(WEB_DIR, exist_ok=True)

admin_results = []

def run_admin_audit():
    print("==================================================")
    print("STARTING GO-ON SUPER ADMIN WEB & API AUDIT (v2.2.4)")
    print("Authoritative DB: attendance_system.db")
    print("==================================================")
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    db_counts = {
        "users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "students": c.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "faculty": c.execute("SELECT COUNT(*) FROM faculty").fetchone()[0],
        "classes": c.execute("SELECT COUNT(*) FROM class_sections").fetchone()[0],
        "subjects": c.execute("SELECT COUNT(*) FROM subjects").fetchone()[0],
        "timetable_entries": c.execute("SELECT COUNT(*) FROM timetable_entries").fetchone()[0],
        "substitutions": c.execute("SELECT COUNT(*) FROM faculty_substitutions").fetchone()[0],
        "support_tickets": c.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0],
        "announcements": c.execute("SELECT COUNT(*) FROM college_announcements").fetchone()[0],
        "holidays": c.execute("SELECT COUNT(*) FROM holidays").fetchone()[0],
        "audit_logs": c.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0]
    }
    conn.close()
    
    print("[DB BASELINE]", json.dumps(db_counts, indent=2))
    
    login_res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    })
    assert login_res.status_code == 200, f"Admin login failed: {login_res.text}"
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    endpoints = [
        ("ADM_TAB_01", "Dashboard Overview", "/api/v1/admin/dashboard-stats", "GET"),
        ("ADM_TAB_02", "Capacity & KPI Stats", "/api/v1/admin/capacity-stats", "GET"),
        ("ADM_TAB_03", "Students Directory", "/api/v1/admin/students?limit=200", "GET"),
        ("ADM_TAB_04", "Faculty Directory", "/api/v1/admin/faculty?limit=50", "GET"),
        ("ADM_TAB_05", "Classes & Sections", "/api/v1/admin/classes", "GET"),
        ("ADM_TAB_06", "Class Advisors Overview", "/api/v1/admin/class-advisors", "GET"),
        ("ADM_TAB_07", "Subjects Catalog", "/api/v1/admin/subjects", "GET"),
        ("ADM_TAB_08", "Periods & Bell Schedule", "/api/v1/admin/periods", "GET"),
        ("ADM_TAB_09", "Timetable Class 4 Matrix", "/api/v1/admin/timetable/class/4", "GET"),
        ("ADM_TAB_10", "Unassigned Teaching Slots", "/api/v1/admin/assignments/unassigned", "GET"),
        ("ADM_TAB_11", "User Accounts Management", "/api/v1/admin/users?limit=50", "GET"),
        ("ADM_TAB_12", "Password Control & Windows", "/api/v1/admin/password-control/stats", "GET"),
        ("ADM_TAB_13", "Active Password Windows", "/api/v1/admin/password-change-window", "GET"),
        ("ADM_TAB_14", "Substitutions Manager", "/api/v1/hod/substitutions", "GET"),
        ("ADM_TAB_15", "Holidays Management", "/api/v1/holidays", "GET"),
        ("ADM_TAB_16", "College Announcements", "/api/v1/principal/communications", "GET"),
        ("ADM_TAB_17", "Support Tickets System", "/api/v1/principal/support-tickets", "GET"),
        ("ADM_TAB_18", "System Audit Logs", "/api/v1/audit/logs?limit=50", "GET"),
        ("ADM_TAB_19", "Notifications Center", "/api/v1/notifications/history?limit=50", "GET"),
        ("ADM_TAB_20", "App Releases Registry", "/api/v1/app-updates/releases", "GET"),
        ("ADM_TAB_21", "Data Sync Status Probe", "/api/v1/sync/status?last_version=0", "GET"),
    ]
    
    for tab_id, name, path, method in endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                r = requests.get(url, headers=headers, timeout=5)
            else:
                r = requests.post(url, headers=headers, timeout=5)
                
            status = "PASS" if r.status_code in [200, 201] else f"HTTP_{r.status_code}"
            try:
                data = r.json()
                data_summary = f"{len(data)} items" if isinstance(data, list) else f"keys: {list(data.keys())[:4]}"
            except Exception:
                data_summary = f"{len(r.content)} bytes"
                
            print(f"[{status}] {tab_id} - {name} ({data_summary})")
            
            admin_results.append({
                "tab_id": tab_id,
                "name": name,
                "endpoint": path,
                "http_status": r.status_code,
                "status": "PASS" if r.status_code in [200, 201] else "FAIL",
                "sample_response": str(r.text)[:300]
            })
        except Exception as e:
            print(f"[FAIL] {tab_id} - {name} (Error: {e})")
            admin_results.append({
                "tab_id": tab_id,
                "name": name,
                "endpoint": path,
                "http_status": 0,
                "status": "FAIL",
                "error": str(e)
            })
            
    json_path = os.path.join(WEB_DIR, "admin_audit_results.json")
    with open(json_path, "w") as f:
        json.dump({"db_counts": db_counts, "tabs": admin_results}, f, indent=2)
        
    print("\n==================================================")
    print(f"SUPER ADMIN AUDIT COMPLETE: {len(admin_results)} TABS")
    print(f"Passed: {sum(1 for t in admin_results if t['status'] == 'PASS')} / {len(admin_results)}")
    print(f"Evidence saved to: {json_path}")
    print("==================================================")

if __name__ == "__main__":
    run_admin_audit()

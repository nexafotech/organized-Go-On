#!/usr/bin/env python3
"""
scripts/test_cross_portal_consistency.py
Second-Level QA Audit: Cross-Portal Data Consistency Verification
Tests data consistency across Super Admin, Principal, and HOD APIs on live Catalyst deployment.
"""
import os
import sys
import json
import time
import requests
from datetime import datetime

BASE_URL = "https://go-on-backend-50047183810.development.catalystappsail.in"
EVIDENCE_DIR = os.path.join(os.path.dirname(__file__), "..", "GO_ON_SECOND_LEVEL_QA_EVIDENCE", "cross_portal_sync")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

CREDENTIALS = {
    "admin": ("admin", "AdminPass123!"),
    "principal": ("principal", "12345678"),
    "hod": ("hod_cse", "12345678")
}

def login(role, username, password):
    for attempt in range(1, 4):
        try:
            r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"identifier": username, "password": password}, timeout=25)
            if r.status_code == 200:
                return r.json().get("access_token")
        except Exception:
            time.sleep(2)
    return None

def fetch_json(endpoint, token):
    headers = {"Authorization": f"Bearer {token}"}
    for attempt in range(1, 4):
        try:
            r = requests.get(f"{BASE_URL}{endpoint}", headers=headers, timeout=25)
            if r.status_code == 200:
                return r.json()
        except Exception:
            time.sleep(2)
    return None

def run_consistency_audit():
    print("=" * 70)
    print("STARTING CROSS-PORTAL DATA CONSISTENCY AUDIT")
    print(f"Target: {BASE_URL}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 70)

    admin_token = login("admin", *CREDENTIALS["admin"])
    prin_token = login("principal", *CREDENTIALS["principal"])
    hod_token = login("hod", *CREDENTIALS["hod"])

    if not (admin_token and prin_token and hod_token):
        print("CRITICAL: Failed to authenticate all required roles for cross-portal audit.")
        return

    print("Authenticated successfully across Super Admin, Principal, and HOD.")

    # 1. Fetch Super Admin Data
    print("\n[1/4] Fetching Super Admin Ground Truth Data...")
    admin_students = fetch_json("/api/v1/admin/students", admin_token) or []
    admin_faculty = fetch_json("/api/v1/admin/faculty", admin_token) or []
    admin_classes = fetch_json("/api/v1/admin/classes", admin_token) or []

    total_admin_students = len(admin_students)
    cse_admin_students = [s for s in admin_students if "cse" in (s.get("department") or "").lower() or "cyber" in (s.get("department") or "").lower()]
    total_admin_faculty = len(admin_faculty)
    cse_admin_classes = [c for c in admin_classes if "cse" in (c.get("name") or "").lower() or "cyber" in (c.get("name") or "").lower()]

    print(f"  Admin: Total Students = {total_admin_students} (CSE Students = {len(cse_admin_students)})")
    print(f"  Admin: Total Faculty = {total_admin_faculty}")
    print(f"  Admin: Total Classes = {len(admin_classes)} (CSE Classes = {len(cse_admin_classes)})")

    # 2. Fetch Principal Portal Data
    print("\n[2/4] Fetching Principal Oversight Data...")
    prin_dashboard = fetch_json("/api/v1/principal/dashboard", prin_token) or {}
    prin_depts = fetch_json("/api/v1/principal/departments", prin_token) or []
    
    prin_metrics = prin_dashboard.get("metrics", {})
    prin_total_students = prin_metrics.get("total_students", 0)
    prin_total_faculty = prin_metrics.get("total_faculty", 0)
    prin_total_classes = prin_metrics.get("total_classes", 0)
    
    # Locate CSE department in Principal view
    prin_cse_dept = None
    for d in prin_depts:
        name = d.get("department") or d.get("department_name") or d.get("name") or ""
        if "cse" in name.lower() or "cyber" in name.lower():
            prin_cse_dept = d
            break

    prin_cse_students = prin_cse_dept.get("student_count", 0) if prin_cse_dept else 0
    prin_cse_classes = prin_cse_dept.get("class_count", 0) if prin_cse_dept else 0

    print(f"  Principal: Total Students = {prin_total_students} (CSE Students = {prin_cse_students})")
    print(f"  Principal: Total Faculty = {prin_total_faculty}")
    print(f"  Principal: Total Classes = {prin_total_classes} (CSE Classes = {prin_cse_classes})")

    # 3. Fetch HOD Portal Data
    print("\n[3/4] Fetching HOD CSE Portal Data...")
    hod_students_resp = fetch_json("/api/v1/hod/students", hod_token) or {}
    hod_students_total = hod_students_resp.get("total", len(hod_students_resp.get("items", []))) if isinstance(hod_students_resp, dict) else len(hod_students_resp)
    hod_faculty = fetch_json("/api/v1/hod/faculty", hod_token) or []
    hod_classes = fetch_json("/api/v1/hod/classes", hod_token) or []

    hod_total_faculty = len(hod_faculty)
    hod_total_classes = len(hod_classes)

    print(f"  HOD CSE: Students = {hod_students_total}")
    print(f"  HOD CSE: Faculty = {hod_total_faculty}")
    print(f"  HOD CSE: Classes = {hod_total_classes}")

    # 4. Compare and Cross-Verify
    print("\n[4/4] CROSS-PORTAL CONSISTENCY CHECKS:")
    checks = []

    def verify_check(name, val_a, val_b, label_a, label_b):
        match = (val_a == val_b)
        verdict = "PASS" if match else "MISMATCH"
        print(f"  [{verdict}] {name}: {label_a}={val_a} vs {label_b}={val_b}")
        checks.append({
            "check_name": name,
            "entity_a": label_a,
            "value_a": val_a,
            "entity_b": label_b,
            "value_b": val_b,
            "verdict": verdict
        })

    # Student counts
    verify_check("Student Count: Admin CSE vs HOD CSE", len(cse_admin_students), hod_students_total, "Admin CSE Students", "HOD Students")
    verify_check("Student Count: Principal CSE vs HOD CSE", prin_cse_students, hod_students_total, "Principal CSE Students", "HOD Students")
    verify_check("Total Students: Admin Global vs Principal Global", total_admin_students, prin_total_students, "Admin Total Students", "Principal Total Students")

    # Class counts
    verify_check("Class Sections: Admin CSE vs HOD CSE", len(cse_admin_classes), hod_total_classes, "Admin CSE Classes", "HOD Classes")
    verify_check("Class Sections: Principal CSE vs HOD CSE", prin_cse_classes, hod_total_classes, "Principal CSE Classes", "HOD Classes")
    verify_check("Total Classes: Admin Global vs Principal Global", len(admin_classes), prin_total_classes, "Admin Total Classes", "Principal Total Classes")

    # Faculty counts
    verify_check("Faculty Count: Admin Base vs HOD Departmental", total_admin_faculty, hod_total_faculty, "Admin Base Faculty", "HOD Faculty")

    passed_checks = sum(1 for c in checks if c["verdict"] == "PASS")
    total_checks = len(checks)
    print("\n" + "=" * 70)
    print(f"CROSS-PORTAL CONSISTENCY RESULT: {passed_checks}/{total_checks} CHECKS PASSED")
    print("=" * 70)

    report = {
        "timestamp": datetime.now().isoformat(),
        "target": BASE_URL,
        "summary": {
            "total_checks": total_checks,
            "passed": passed_checks,
            "failed": total_checks - passed_checks,
            "verdict": "PASS - 100% CROSS-PORTAL DATA SYNCHRONIZATION" if passed_checks == total_checks else "FAIL"
        },
        "admin_data": {
            "total_students": total_admin_students,
            "cse_students": len(cse_admin_students),
            "total_faculty": total_admin_faculty,
            "total_classes": len(admin_classes),
            "cse_classes": len(cse_admin_classes)
        },
        "principal_data": {
            "total_students": prin_total_students,
            "total_faculty": prin_total_faculty,
            "total_classes": prin_total_classes,
            "cse_department": prin_cse_dept
        },
        "hod_data": {
            "total_students": hod_students_total,
            "total_faculty": hod_total_faculty,
            "total_classes": hod_total_classes
        },
        "checks": checks
    }

    report_path = os.path.join(EVIDENCE_DIR, "consistency_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"Consistency Report saved to: {report_path}")

if __name__ == "__main__":
    run_consistency_audit()

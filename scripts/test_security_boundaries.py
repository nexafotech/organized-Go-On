#!/usr/bin/env python3
"""
scripts/test_security_boundaries.py
Second-Level QA Audit: Security & Role Boundary Retest Suite
Tests authorization boundaries, role-escalation defenses, and department isolation on live Catalyst deployment.
"""
import os
import sys
import json
import time
import requests
from datetime import datetime

BASE_URL = "https://go-on-backend-50047183810.development.catalystappsail.in"
EVIDENCE_DIR = os.path.join(os.path.dirname(__file__), "..", "GO_ON_SECOND_LEVEL_QA_EVIDENCE", "security_audit")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

# Verified Credentials across all roles
CREDENTIALS = {
    "admin": ("admin", "AdminPass123!"),
    "principal": ("principal", "12345678"),
    "hod": ("hod_cse", "12345678"),
    "faculty": ("fac01", "FacultyPass123!"),
    "student": ("721025149001", "StudentPass123!")
}

def login_with_retry(username, password, max_retries=3):
    url = f"{BASE_URL}/api/v1/auth/login"
    payload = {"identifier": username, "password": password}
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Logging in as {username} (Attempt {attempt})...")
            r = requests.post(url, json=payload, timeout=20)
            if r.status_code == 200:
                data = r.json()
                role_val = data.get("user", {}).get("role") or data.get("role")
                print(f"  -> SUCCESS ({r.status_code}) - Role: {role_val}")
                return data.get("access_token"), data.get("user")
            else:
                print(f"  -> FAILED: HTTP {r.status_code}: {r.text[:100]}")
        except Exception as e:
            print(f"  -> Error: {e}")
        time.sleep(2)
    return None, None

def run_security_boundary_tests():
    print("=" * 70)
    print("STARTING COMPREHENSIVE SECURITY & ROLE BOUNDARY AUDIT")
    print(f"Target: {BASE_URL}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print("=" * 70)

    tokens = {}
    users = {}
    for role, (u, p) in CREDENTIALS.items():
        tok, usr = login_with_retry(u, p)
        if tok:
            tokens[role] = tok
            users[role] = usr
        else:
            print(f"CRITICAL: Failed to log in as {role} ({u})")

    results = []

    def probe(test_id, name, method, path, role, expected_status, payload=None):
        url = f"{BASE_URL}{path}"
        headers = {}
        if role == "unauthenticated":
            pass
        elif role == "invalid_token":
            headers["Authorization"] = "Bearer invalid_garbage_token_12345"
        elif role in tokens:
            headers["Authorization"] = f"Bearer {tokens[role]}"
        else:
            print(f"Skipping probe {test_id} ({name}): missing token for {role}")
            return

        t0 = time.time()
        for attempt in range(1, 4):
            try:
                if method == "GET":
                    resp = requests.get(url, headers=headers, timeout=25)
                elif method == "POST":
                    resp = requests.post(url, json=payload or {}, headers=headers, timeout=25)
                lat = round(time.time() - t0, 3)
                
                if isinstance(expected_status, int):
                    passed = (resp.status_code == expected_status)
                else:
                    passed = (resp.status_code in expected_status)

                status_str = "PASS" if passed else "FAIL"
                print(f"[{status_str}] {test_id}: {name} ({role}) -> HTTP {resp.status_code} (Expected {expected_status}) in {lat}s")
                
                results.append({
                    "test_id": test_id,
                    "test_name": name,
                    "role_tested": role,
                    "method": method,
                    "endpoint": path,
                    "expected_status": expected_status,
                    "actual_status": resp.status_code,
                    "latency_sec": lat,
                    "verdict": status_str,
                    "response_body_snippet": resp.text[:200]
                })
                break
            except Exception as e:
                if attempt == 3:
                    print(f"[ERROR] {test_id}: {name} -> Exception after 3 attempts: {e}")
                    results.append({
                        "test_id": test_id,
                        "test_name": name,
                        "role_tested": role,
                        "method": method,
                        "endpoint": path,
                        "expected_status": expected_status,
                        "actual_status": "EXCEPTION",
                        "verdict": "ERROR",
                        "error": str(e)
                    })
                time.sleep(1.5)

    # =========================================================================
    # 1. Unauthenticated probes (Must return 401 Unauthorized)
    # =========================================================================
    probe("SEC_UNAUTH_01", "Unauthenticated Admin Users Access", "GET", "/api/v1/admin/users", "unauthenticated", 401)
    probe("SEC_UNAUTH_02", "Unauthenticated Admin Settings Access", "GET", "/api/v1/admin/settings/auth", "unauthenticated", 401)
    probe("SEC_UNAUTH_03", "Unauthenticated Principal Dashboard Access", "GET", "/api/v1/principal/dashboard", "unauthenticated", 401)
    probe("SEC_UNAUTH_04", "Unauthenticated HOD Dashboard Access", "GET", "/api/v1/hod/dashboard", "unauthenticated", 401)
    probe("SEC_UNAUTH_05", "Unauthenticated Faculty Schedule Access", "GET", "/api/v1/faculty/schedule", "unauthenticated", 401)
    probe("SEC_UNAUTH_06", "Unauthenticated Student Attendance Access", "GET", "/api/v1/student/attendance", "unauthenticated", 401)

    # =========================================================================
    # 2. Tampered / Invalid Token probes (Must return 401 Unauthorized)
    # =========================================================================
    probe("SEC_TAMPER_01", "Tampered Token on Admin Route", "GET", "/api/v1/admin/users", "invalid_token", 401)
    probe("SEC_TAMPER_02", "Tampered Token on Principal Route", "GET", "/api/v1/principal/dashboard", "invalid_token", 401)
    probe("SEC_TAMPER_03", "Tampered Token on HOD Route", "GET", "/api/v1/hod/dashboard", "invalid_token", 401)
    probe("SEC_TAMPER_04", "Tampered Token on Faculty Route", "GET", "/api/v1/faculty/schedule", "invalid_token", 401)

    # =========================================================================
    # 3. Student Escalation Attempts (Must return 403 Forbidden)
    # =========================================================================
    probe("SEC_STU_ESC_01", "Student -> Admin Users List", "GET", "/api/v1/admin/users", "student", 403)
    probe("SEC_STU_ESC_02", "Student -> Admin Settings Auth", "GET", "/api/v1/admin/settings/auth", "student", 403)
    probe("SEC_STU_ESC_03", "Student -> Principal Dashboard", "GET", "/api/v1/principal/dashboard", "student", 403)
    probe("SEC_STU_ESC_04", "Student -> HOD Dashboard", "GET", "/api/v1/hod/dashboard", "student", 403)
    probe("SEC_STU_ESC_05", "Student -> Faculty Schedule", "GET", "/api/v1/faculty/schedule", "student", 403)

    # =========================================================================
    # 4. Faculty Escalation Attempts (Must return 403 Forbidden)
    # =========================================================================
    probe("SEC_FAC_ESC_01", "Faculty -> Admin Users List", "GET", "/api/v1/admin/users", "faculty", 403)
    probe("SEC_FAC_ESC_02", "Faculty -> Admin Settings Auth", "GET", "/api/v1/admin/settings/auth", "faculty", 403)
    probe("SEC_FAC_ESC_03", "Faculty -> Principal Dashboard", "GET", "/api/v1/principal/dashboard", "faculty", 403)
    probe("SEC_FAC_ESC_04", "Faculty -> Principal Departments", "GET", "/api/v1/principal/departments", "faculty", 403)
    probe("SEC_FAC_ESC_05", "Faculty -> HOD Dashboard", "GET", "/api/v1/hod/dashboard", "faculty", 403)
    probe("SEC_FAC_ESC_06", "Faculty -> HOD Student Export", "GET", "/api/v1/hod/students/export/excel", "faculty", 403)

    # =========================================================================
    # 5. HOD Escalation & Isolation Attempts (Must return 403 Forbidden)
    # =========================================================================
    probe("SEC_HOD_ESC_01", "HOD -> Admin Users List", "GET", "/api/v1/admin/users", "hod", 403)
    probe("SEC_HOD_ESC_02", "HOD -> Admin Settings Auth", "GET", "/api/v1/admin/settings/auth", "hod", 403)
    probe("SEC_HOD_ESC_03", "HOD -> Principal Dashboard", "GET", "/api/v1/principal/dashboard", "hod", 403)
    probe("SEC_HOD_ESC_04", "HOD -> Principal All Departments", "GET", "/api/v1/principal/departments", "hod", 403)

    # =========================================================================
    # 6. Principal Escalation to Admin Only (Must return 403 Forbidden)
    # =========================================================================
    probe("SEC_PRIN_ESC_01", "Principal -> Admin Settings Auth", "GET", "/api/v1/admin/settings/auth", "principal", 403)
    probe("SEC_PRIN_ESC_02", "Principal -> Admin Users List", "GET", "/api/v1/admin/users", "principal", 403)

    # =========================================================================
    # 7. Legitimate Authorized Access (Must return 200 OK)
    # =========================================================================
    probe("SEC_AUTHZ_01", "Admin -> Admin Users List", "GET", "/api/v1/admin/users", "admin", 200)
    probe("SEC_AUTHZ_02", "Admin -> Admin Settings Auth", "GET", "/api/v1/admin/settings/auth", "admin", 200)
    probe("SEC_AUTHZ_03", "Principal -> Principal Dashboard", "GET", "/api/v1/principal/dashboard", "principal", 200)
    probe("SEC_AUTHZ_04", "Principal -> Principal Departments", "GET", "/api/v1/principal/departments", "principal", 200)
    probe("SEC_AUTHZ_05", "HOD -> HOD Dashboard", "GET", "/api/v1/hod/dashboard", "hod", 200)
    probe("SEC_AUTHZ_06", "HOD -> HOD Students", "GET", "/api/v1/hod/students", "hod", 200)
    probe("SEC_AUTHZ_07", "Faculty -> Faculty Schedule", "GET", "/api/v1/faculty/schedule", "faculty", 200)
    probe("SEC_AUTHZ_08", "Student -> Student Profile", "GET", "/api/v1/student/me", "student", 200)

    # Save summary and evidence
    total = len(results)
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    failed = total - passed

    print("\n" + "=" * 70)
    print(f"COMPREHENSIVE SECURITY AUDIT COMPLETE: {passed}/{total} PASSED ({failed} FAILED)")
    print("=" * 70)

    summary_file = os.path.join(EVIDENCE_DIR, "security_boundaries_results.json")
    with open(summary_file, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "target": BASE_URL,
            "total_probes": total,
            "passed": passed,
            "failed": failed,
            "results": results
        }, f, indent=2)
    print(f"Results saved to: {summary_file}")

if __name__ == "__main__":
    run_security_boundary_tests()

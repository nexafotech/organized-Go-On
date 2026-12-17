import urllib.request
import json

BASE_URL = "http://127.0.0.1:8000"

def login(u, p):
    req = urllib.request.Request(
        f"{BASE_URL}/api/v1/auth/login",
        data=json.dumps({"username_or_email": u, "password": p}).encode(),
        headers={"Content-Type": "application/json"}
    )
    res = urllib.request.urlopen(req)
    data = json.loads(res.read().decode())
    return data["access_token"], data.get("role")

def test_endpoint(token, path):
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"Authorization": f"Bearer {token}"}
    )
    try:
        res = urllib.request.urlopen(req)
        body = res.read().decode()
        data = json.loads(body) if body else {}
        items_count = len(data) if isinstance(data, list) else len(data.keys()) if isinstance(data, dict) else 1
        print(f"  [OK] {path} -> HTTP {res.status} ({items_count} items)")
        return True
    except urllib.error.HTTPError as e:
        err_body = e.read().decode()
        print(f"  [ERR] {path} -> HTTP {e.code}: {err_body[:120]}")
        return False
    except Exception as e:
        print(f"  [EXC] {path} -> {e}")
        return False

def audit_portals():
    roles_credentials = [
        ("STUDENT", "721025149007", "student@123", [
            "/api/v1/auth/me",
            "/api/v1/student/profile",
            "/api/v1/student/attendance",
            "/api/v1/student/attendance/subjects",
            "/api/v1/student/timetable",
            "/api/v1/notifications/unread-count",
        ]),
        ("FACULTY", "fac05", "Faculty@123", [
            "/api/v1/auth/me",
            "/api/v1/faculty/profile",
            "/api/v1/faculty/timetable",
            "/api/v1/faculty/sessions/active",
            "/api/v1/faculty/attendance/available-periods",
            "/api/v1/faculty/reports/authorized-options",
            "/api/v1/notifications/unread-count",
        ]),
        ("HOD", "hod_cse", "Hod@12345", [
            "/api/v1/auth/me",
            "/api/v1/hod/dashboard",
            "/api/v1/hod/classes",
            "/api/v1/hod/faculty",
            "/api/v1/hod/students",
            "/api/v1/hod/subjects",
            "/api/v1/hod/timetable",
            "/api/v1/hod/attendance/summary",
            "/api/v1/notifications/unread-count",
        ]),
        ("PRINCIPAL", "principal", "Principal@123", [
            "/api/v1/auth/me",
            "/api/v1/principal/dashboard",
            "/api/v1/principal/departments",
            "/api/v1/principal/attendance",
            "/api/v1/principal/audit-logs",
            "/api/v1/notifications/unread-count",
        ]),
        ("ADMIN", "admin", "admin@123", [
            "/api/v1/auth/me",
            "/api/v1/admin/users",
            "/api/v1/admin/students",
            "/api/v1/admin/classes",
            "/api/v1/admin/faculty",
            "/api/v1/admin/biometrics/summary",
            "/api/v1/admin/notifications/settings",
            "/api/v1/notifications/unread-count",
        ]),
    ]

    for role_name, u, p, endpoints in roles_credentials:
        print(f"\n==================== AUDITING {role_name} PORTAL ({u}) ====================")
        try:
            token, role = login(u, p)
            print(f"Logged in as {u} (Role: {role}). Testing endpoints...")
            for ep in endpoints:
                test_endpoint(token, ep)
        except Exception as e:
            print(f"Login failed for {u}: {e}")

if __name__ == "__main__":
    audit_portals()

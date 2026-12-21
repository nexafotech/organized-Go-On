import os
import requests
import time
import json

base_url = os.environ.get('GOON_DEV_API_URL', 'https://goonapp.development.catalystappsail.in').rstrip('/')
s = requests.Session()
s.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json'})

results = []

def _require_role_env(user_var, pass_var, label):
    u = os.environ.get(user_var, '').strip()
    p = os.environ.get(pass_var, '').strip()
    if not u or not p:
        raise SystemExit(f"ERROR: Set {user_var} and {pass_var} environment variables for {label}.")
    return (u, p, label)

def test_step(name, fn):
    try:
        t0 = time.time()
        res = fn()
        dur = time.time() - t0
        print(f"PASS: {name} ({dur:.2f}s)")
        results.append((name, "PASS", str(res)[:100]))
    except Exception as e:
        print(f"FAIL: {name} -> {e}")
        results.append((name, "FAIL", str(e)))

# 1. Health check
def check_health():
    r = s.get(f"{base_url}/health", timeout=15)
    assert r.status_code == 200, f"Status {r.status_code}"
    return r.json()
test_step("Health Check", check_health)

# 2. Logins (credentials strictly from environment variables)
tokens = {}
creds = [
    _require_role_env("GOON_DEV_ADMIN_USERNAME", "GOON_DEV_ADMIN_PASSWORD", "Super Admin"),
    _require_role_env("GOON_DEV_PRINCIPAL_USERNAME", "GOON_DEV_PRINCIPAL_PASSWORD", "Principal"),
    _require_role_env("GOON_DEV_HOD_USERNAME", "GOON_DEV_HOD_PASSWORD", "HOD CSE"),
    _require_role_env("GOON_DEV_FACULTY_USERNAME", "GOON_DEV_FACULTY_PASSWORD", "Faculty"),
    _require_role_env("GOON_DEV_STUDENT_USERNAME", "GOON_DEV_STUDENT_PASSWORD", "Student"),
]

for uname, pw, rname in creds:
    time.sleep(1)
    def login_fn(u=uname, p=pw, rn=rname):
        r = s.post(f"{base_url}/api/v1/auth/login", json={"username": u, "password": p}, timeout=20)
        assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
        data = r.json()
        assert "access_token" in data, "No token in response"
        tokens[rn] = data["access_token"]
        role_val = data.get("role")
        tok_val = data["access_token"][:15]
        return f"Role: {role_val} Token: {tok_val}..."
    test_step(f"Login - {rname}", login_fn)

# 3. Role-Protected Portals
def check_principal_dashboard():
    h = {"Authorization": "Bearer " + tokens["Principal"]}
    r = s.get(f"{base_url}/api/v1/principal/dashboard", headers=h, timeout=20)
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
    return list(r.json().keys())
test_step("Principal Dashboard API", check_principal_dashboard)

def check_hod_dashboard():
    h = {"Authorization": "Bearer " + tokens["HOD CSE"]}
    r = s.get(f"{base_url}/api/v1/hod/dashboard", headers=h, timeout=20)
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
    d = r.json()
    return f"Dept: {d.get('department')}, Classes: {d.get('today_classes_count')}"
test_step("HOD Dashboard API", check_hod_dashboard)

def check_student_dashboard():
    h = {"Authorization": "Bearer " + tokens["Student (721025149007)"]}
    r = s.get(f"{base_url}/api/v1/student/dashboard", headers=h, timeout=20)
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
    d = r.json()
    return f"Student: {d.get('full_name')}, Attendance: {d.get('attendance_percentage')}%"
test_step("Student Dashboard API", check_student_dashboard)

# 4. Web Client Availability
def check_web_client():
    r = s.get("https://go-on-60091639007.development.catalystserverless.in/app/", timeout=20)
    assert r.status_code == 200, f"HTTP {r.status_code}"
    assert "Flutter" in r.text or "flutter" in r.text or "go-on" in r.text or "main.dart.js" in r.text, "Not flutter page"
    return "Web Client 200 OK with Flutter scripts"
test_step("Web Client Hosting (Development)", check_web_client)

print("\n=== SUMMARY ===")
for name, status, detail in results:
    print(f"{status} | {name} | {detail}")

import os
import requests
import json

base_url = os.environ.get('GOON_DEV_API_URL', 'https://go-on-backend-50047625121.development.catalystappsail.in').rstrip('/')

def _require_role_env(user_var, pass_var):
    u = os.environ.get(user_var, '').strip()
    p = os.environ.get(pass_var, '').strip()
    if not u or not p:
        raise SystemExit(f"ERROR: Set {user_var} and {pass_var} environment variables.")
    return (u, p)

print("=== 1. HEALTH & METRICS ===")
h = requests.get(f'{base_url}/health')
print("Health:", h.status_code, h.json())

print("\n=== 2. AUTHENTICATION & ACCESS TOKENS ===")
roles_credentials = {
    'Admin': _require_role_env('GOON_DEV_ADMIN_USERNAME', 'GOON_DEV_ADMIN_PASSWORD'),
    'Principal': _require_role_env('GOON_DEV_PRINCIPAL_USERNAME', 'GOON_DEV_PRINCIPAL_PASSWORD'),
    'HOD': _require_role_env('GOON_DEV_HOD_USERNAME', 'GOON_DEV_HOD_PASSWORD'),
    'Faculty': _require_role_env('GOON_DEV_FACULTY_USERNAME', 'GOON_DEV_FACULTY_PASSWORD'),
    'Student': _require_role_env('GOON_DEV_STUDENT_USERNAME', 'GOON_DEV_STUDENT_PASSWORD'),
}

tokens = {}
for role, (user, pwd) in roles_credentials.items():
    res = requests.post(f'{base_url}/api/v1/auth/login', json={'username': user, 'password': pwd})
    if res.status_code == 200:
        t = res.json().get('access_token')
        tokens[role] = t
        print(f"  [PASS] {role} ({user}): Authenticated successfully. Token len: {len(t)}")
    else:
        print(f"  [FAIL] {role} ({user}): Status {res.status_code} - {res.text}")

print("\n=== 3. ROLE PROFILE VERIFICATION (/api/v1/auth/me) ===")
for role, token in tokens.items():
    res = requests.get(f'{base_url}/api/v1/auth/me', headers={'Authorization': f'Bearer {token}'})
    if res.status_code == 200:
        info = res.json()
        print(f"  [PASS] {role}: ID={info.get('id')}, Username={info.get('username')}, Role={info.get('role')}")
    else:
        print(f"  [FAIL] {role}: Status {res.status_code} - {res.text}")

print("\n=== 4. LIVE BUSINESS LOGIC & DATA INTEGRITY ===")
# Admin checks
admin_headers = {'Authorization': f'Bearer {tokens["Admin"]}'}
r_att = requests.get(f'{base_url}/api/v1/admin/attendance?limit=5', headers=admin_headers)
print(f"  Admin Attendance query: HTTP {r_att.status_code}")
if r_att.status_code == 200:
    data = r_att.json()
    records = data if isinstance(data, list) else data.get('records', [])
    print(f"    Sample records retrieved: {len(records)}")

# Student checks
student_headers = {'Authorization': f'Bearer {tokens["Student"]}'}
r_stu = requests.get(f'{base_url}/api/v1/student/attendance', headers=student_headers)
print(f"  Student Attendance query: HTTP {r_stu.status_code}")
if r_stu.status_code == 200:
    print(f"    Student data retrieved successfully: {str(r_stu.json())[:100]}...")

# Faculty checks
fac_headers = {'Authorization': f'Bearer {tokens["Faculty"]}'}
r_fac = requests.get(f'{base_url}/api/v1/faculty/classes', headers=fac_headers)
print(f"  Faculty Classes query: HTTP {r_fac.status_code}")
if r_fac.status_code == 200:
    print(f"    Faculty classes retrieved: {len(r_fac.json()) if isinstance(r_fac.json(), list) else 'OK'}")

# HOD checks
hod_headers = {'Authorization': f'Bearer {tokens["HOD"]}'}
r_hod = requests.get(f'{base_url}/api/v1/hod/dashboard', headers=hod_headers)
print(f"  HOD Dashboard query: HTTP {r_hod.status_code}")

# Principal checks
prin_headers = {'Authorization': f'Bearer {tokens["Principal"]}'}
r_prin = requests.get(f'{base_url}/api/v1/principal/dashboard', headers=prin_headers)
print(f"  Principal Dashboard query: HTTP {r_prin.status_code}")

print("\n=== BACKEND VERIFICATION COMPLETE ===")

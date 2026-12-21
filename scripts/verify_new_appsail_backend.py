import os
import requests
import json

base_url = os.environ.get('GOON_DEV_API_URL', 'https://go-on-backend-50047625121.development.catalystappsail.in').rstrip('/')

def _require_role_env(user_var, pass_var, role):
    u = os.environ.get(user_var, '').strip()
    p = os.environ.get(pass_var, '').strip()
    if not u or not p:
        raise SystemExit(f"ERROR: Set {user_var} and {pass_var} environment variables for {role}.")
    return (u, p, role)

print('--- 1. Health Endpoint ---')
h = requests.get(f'{base_url}/health', timeout=10)
print('Status:', h.status_code, h.json())

print('\n--- 2. Role Authentication ---')
users = [
    _require_role_env('GOON_DEV_ADMIN_USERNAME', 'GOON_DEV_ADMIN_PASSWORD', 'Admin'),
    _require_role_env('GOON_DEV_PRINCIPAL_USERNAME', 'GOON_DEV_PRINCIPAL_PASSWORD', 'Principal'),
    _require_role_env('GOON_DEV_HOD_USERNAME', 'GOON_DEV_HOD_PASSWORD', 'HOD'),
    _require_role_env('GOON_DEV_FACULTY_USERNAME', 'GOON_DEV_FACULTY_PASSWORD', 'Faculty'),
    _require_role_env('GOON_DEV_STUDENT_USERNAME', 'GOON_DEV_STUDENT_PASSWORD', 'Student'),
]

tokens = {}
for u, p, role in users:
    r = requests.post(f'{base_url}/api/v1/auth/login', json={'username': u, 'password': p}, timeout=10)
    if r.status_code == 200:
        data = r.json()
        token = data.get('data', {}).get('access_token') or data.get('token')
        tokens[role] = token
        user_info = data.get('data', {}).get('user', {})
        name = user_info.get('name', u)
        user_role = user_info.get('role')
        print(f'[{role}] Login OK (User: {name}, Role: {user_role})')
    else:
        print(f'[{role}] Login FAILED: {r.status_code} - {r.text[:100]}')

print('\n--- 3. Database Stats & Verification ---')
if 'Admin' in tokens:
    headers = {'Authorization': f'Bearer {tokens["Admin"]}'}
    s = requests.get(f'{base_url}/api/v1/admin/dashboard/stats', headers=headers, timeout=10)
    print('Admin Stats HTTP:', s.status_code)
    if s.status_code == 200:
        print('Stats Data:', json.dumps(s.json(), indent=2))
        
    u_res = requests.get(f'{base_url}/api/v1/admin/users?limit=5', headers=headers, timeout=10)
    print('Admin Users HTTP:', u_res.status_code)
    if u_res.status_code == 200:
        print('Users sample:', len(u_res.json().get('data', {}).get('users', [])))

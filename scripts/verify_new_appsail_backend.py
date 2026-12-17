import requests
import json

base_url = 'https://go-on-backend-50047625121.development.catalystappsail.in'
print('--- 1. Health Endpoint ---')
h = requests.get(f'{base_url}/health', timeout=10)
print('Status:', h.status_code, h.json())

print('\n--- 2. Role Authentication ---')
users = [
    ('admin', 'REMOVED_ROTATED_SECRET', 'Admin'),
    ('principal', 'Principal@123', 'Principal'),
    ('hod_cse', 'Hod@12345', 'HOD'),
    ('fac05', 'Faculty@123', 'Faculty'),
    ('721025149007', 'Student@123', 'Student')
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

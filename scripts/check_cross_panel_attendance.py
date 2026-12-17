import requests

base_url = 'http://127.0.0.1:8000/api/v1'

# 1. Login as Admin / Principal
res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'admin', 'password': 'Admin@123'})
print('Admin login:', res.status_code)
admin_token = res.json().get('access_token')

# Check section 4 attendance
sec_res = requests.get(f'{base_url}/reports/classes/4', headers={'Authorization': f'Bearer {admin_token}'})
print('Report class 4 status:', sec_res.status_code)
if sec_res.status_code == 200:
    data = sec_res.json()
    print('Class report summary keys:', list(data.keys()) if isinstance(data, dict) else type(data))

# Check attendance report / student report
s_rep = requests.get(f'{base_url}/reports/student/7', headers={'Authorization': f'Bearer {admin_token}'})
print('Student 7 admin report status:', s_rep.status_code)
if s_rep.status_code == 200:
    rep_data = s_rep.json()
    print('Admin view of Student 7:', {k: rep_data.get(k) for k in ['total_classes', 'attended_classes', 'percentage', 'present_count', 'absent_count', 'total']})

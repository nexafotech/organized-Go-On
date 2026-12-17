import requests

base_url = 'http://127.0.0.1:8000/api/v1'
s_res = requests.post(f'{base_url}/auth/login', json={'username_or_email': '721025149007', 'password': 'Student@123'})
student_token = s_res.json().get('access_token')

att_res = requests.get(f'{base_url}/student/attendance', headers={'Authorization': f'Bearer {student_token}'})
att_data = att_res.json()
print('Student Summary:')
for k in ['student_id', 'full_name', 'register_number', 'class_name', 'total', 'present', 'pure_present', 'absent', 'od', 'half_day_present', 'half_day_absent', 'percentage', 'status']:
    print(f'  {k}: {att_data.get(k)}')

print('\nDate-wise Breakdown (11 days):')
for d in att_data.get('date_wise', []):
    print(f"  {d['date']} | daily_result: {d.get('daily_result')} | morning: {d.get('morning_status')} | afternoon: {d.get('afternoon_status')}")

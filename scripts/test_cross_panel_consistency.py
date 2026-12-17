import requests

base_url = 'http://127.0.0.1:8000/api/v1'

# 1. Student View
s_res = requests.post(f'{base_url}/auth/login', json={'username_or_email': '721025149007', 'password': 'Student@123'})
student_token = s_res.json().get('access_token')
att_res = requests.get(f'{base_url}/student/attendance', headers={'Authorization': f'Bearer {student_token}'})
student_data = att_res.json()
s_total = student_data['total']
s_present = student_data['present']
s_pct = student_data['percentage']
print(f"[STUDENT VIEW] Total: {s_total}, Present: {s_present}, Pct: {s_pct}%")

# 2. Change password for fac05 to Faculty@123
res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'fac05', 'password': 'O8@$zalGap9K'})
if res.status_code == 200:
    temp_token = res.json().get('access_token')
    chg = requests.post(f'{base_url}/auth/change-password', 
                        headers={'Authorization': f'Bearer {temp_token}'},
                        json={'current_password': 'O8@$zalGap9K', 'new_password': 'Faculty@123'})
    print('fac05 change password:', chg.status_code)
    # Login with new password
    res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'fac05', 'password': 'Faculty@123'})
    fac_token = res.json().get('access_token')
else:
    # Maybe already changed to Faculty@123
    res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'fac05', 'password': 'Faculty@123'})
    fac_token = res.json().get('access_token')

f_detail = requests.get(f'{base_url}/faculty/reports/student-detail?student_id=7', headers={'Authorization': f'Bearer {fac_token}'})
print(f"[FACULTY VIEW] Status: {f_detail.status_code}")
if f_detail.status_code == 200:
    fdata = f_detail.json()
    print(f"[FACULTY VIEW] Total: {fdata.get('total')}, Attended: {fdata.get('attended')}, Pct: {fdata.get('percentage')}%")

# 3. Change password for hod_cse to Hod@12345
res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'hod_cse', 'password': 'g$YgAeuIF7m1'})
if res.status_code == 200:
    temp_token = res.json().get('access_token')
    chg = requests.post(f'{base_url}/auth/change-password', 
                        headers={'Authorization': f'Bearer {temp_token}'},
                        json={'current_password': 'g$YgAeuIF7m1', 'new_password': 'Hod@12345'})
    print('hod_cse change password:', chg.status_code)
    res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'hod_cse', 'password': 'Hod@12345'})
    hod_token = res.json().get('access_token')
else:
    res = requests.post(f'{base_url}/auth/login', json={'username_or_email': 'hod_cse', 'password': 'Hod@12345'})
    hod_token = res.json().get('access_token')

h_detail = requests.get(f'{base_url}/hod/students/7', headers={'Authorization': f'Bearer {hod_token}'})
print(f"[HOD VIEW] Status: {h_detail.status_code}")
if h_detail.status_code == 200:
    hdata = h_detail.json()
    print(f"[HOD VIEW] Student 7: {hdata.get('student_name')}, Overall Attendance: {hdata.get('attendance_percentage', hdata.get('attendance_summary', {}).get('overall_percentage'))}%")

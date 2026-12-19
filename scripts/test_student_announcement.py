import sys
import os
import time
import subprocess
import requests

sys.path.insert(0, os.path.abspath('.'))

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

db = SessionLocal()
p = db.query(User).filter(User.username == 'principal').first()
if not p:
    p = db.query(User).filter(User.role == 'PRINCIPAL').first()
token = create_access_token(subject=str(p.id), role=p.role.value if hasattr(p.role, "value") else str(p.role))
db.close()

# Clear logcat first
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'logcat', '-c'], check=True)

# 1. Dispatch announcement targeted to STUDENTS
url = 'http://127.0.0.1:8000/api/v1/principal/communications'
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}
unique_id = f"TEST-ANN-{int(time.time())}"
payload = {
    "title": f"Mid-Term Exam Schedule Released [{unique_id}]",
    "content": "The official timetable for upcoming semester examinations has been published on the student portal.",
    "priority": "HIGH",
    "target_audience": "STUDENT"
}

print(f"Triggering student announcement: {payload['title']}")
res = requests.post(url, json=payload, headers=headers, timeout=10)
print(f"Response status: {res.status_code}")
print(f"Response json: {res.json()}")

# Wait 3 seconds for FCM delivery
print("Waiting 3 seconds for push arrival on device...")
time.sleep(3)

# Pull down status bar on phone
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'expand-notifications'], check=True)
time.sleep(1)

# Screenshot
evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_notif_01_student_announcement_shade.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f"Saved screenshot to {evidence_png}")

# Inspect notification dumpsys
res_dumpsys = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'dumpsys', 'notification', '--noredact'], capture_output=True, text=True)
lines = [l for l in res_dumpsys.stdout.splitlines() if 'Mid-Term' in l or 'com.aifaceattendance' in l or unique_id in l]
print("Matching dumpsys lines:")
for l in lines[:10]:
    print("  ", l.strip())

# Collapse status bar
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'collapse'], check=True)

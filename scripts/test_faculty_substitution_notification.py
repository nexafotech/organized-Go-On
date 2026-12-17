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
h = db.query(User).filter(User.username == 'hod_cse').first()
token = create_access_token(subject=str(h.id), role=h.role.value if hasattr(h.role, "value") else str(h.role))
db.close()

# 1. Put phone app in background to verify background notification receipt
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'keyevent', 'KEYCODE_HOME'], check=True)
time.sleep(1)

# Clear logcat
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'logcat', '-c'], check=True)

# 2. Trigger substitution via HOD endpoint
url = 'http://127.0.0.1:8000/api/v1/hod/substitutions'
headers = {
    'Authorization': f'Bearer {token}',
    'Content-Type': 'application/json'
}

# Assign Faculty 4 (Showmiya) as substitute for Faculty 9 (Princy)
payload = {
    "absent_faculty_id": 9,
    "assignments": [
        {
            "substitute_faculty_id": 4,
            "date": "2026-10-26",
            "period_id": 2,
            "class_id": 4,
            "subject_id": 11,
            "reason": "Controlled Faculty Substitution Notification Audit"
        }
    ]
}

print("Triggering substitution assigning Faculty 4 (Showmiya)...")
res = requests.post(url, json=payload, headers=headers, timeout=10)
print(f"Response status: {res.status_code}")
try:
    print(f"Response json: {res.json()}")
except Exception:
    print(f"Response text: {res.text}")

# Wait 3 seconds for FCM arrival
print("Waiting 3 seconds for push arrival on device...")
time.sleep(3)

# Expand notifications on phone
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'expand-notifications'], check=True)
time.sleep(1)

# Screenshot notification shade
evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_notif_04_faculty_sub_shade.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f"Saved screenshot to {evidence_png}")

# Inspect dumpsys notification
res_dumpsys = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'dumpsys', 'notification', '--noredact'], capture_output=True)
text = res_dumpsys.stdout.decode('utf-8', errors='ignore')

for l in text.splitlines():
    if any(k in l for k in ['Class Substitution Assigned', 'Discrete Mathematics', 'Showmiya', 'Princy', 'com.aifaceattendance']):
        if 'pde_noti' not in l and 'icon=' not in l:
            print("  ", l.strip()[:120])

# Collapse status bar
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'collapse'], check=True)

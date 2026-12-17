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

# Put app in background
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'keyevent', 'KEYCODE_HOME'], check=True)
time.sleep(1)

# Cancel substitution 3
url = 'http://127.0.0.1:8000/api/v1/hod/substitutions/3/cancel'
headers = {'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
res = requests.post(url, json={"reason": "Audit complete safe cancellation"}, headers=headers, timeout=10)
print('Cancel status:', res.status_code, res.json())

time.sleep(3)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'expand-notifications'], check=True)
time.sleep(1)

evidence_png = r'E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_notif_05_faculty_sub_cancelled_shade.png'
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f'Captured faculty cancel screenshot to {evidence_png}')

res_dumpsys = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'dumpsys', 'notification', '--noredact'], capture_output=True)
text = res_dumpsys.stdout.decode('utf-8', errors='ignore')
for l in text.splitlines():
    if 'Class Substitution Cancelled' in l or 'has been cancelled' in l:
        print('  ', l.strip())

subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'cmd', 'statusbar', 'collapse'], check=True)

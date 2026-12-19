import sys
import requests
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

db = SessionLocal()
prin = db.query(User).filter(User.username == 'principal').first()
token = create_access_token(subject=prin.id, role=prin.role.value)
db.close()

headers = {'Authorization': f'Bearer {token}'}
base_url = 'http://127.0.0.1:8000/api/v1/principal/attendance'

tests = [
    ("Default (thresh=75)", {}),
    ("Threshold 80%", {"threshold": "80"}),
    ("Threshold 85%", {"threshold": "85"}),
    ("Dept = CSE Cyber Security (thresh 80)", {"department": "CSE Cyber Security", "threshold": "80"}),
    ("Year = II Year (thresh 80)", {"year": "II Year", "threshold": "80"}),
    ("Year = III Year (thresh 85)", {"year": "III Year", "threshold": "85"}),
    ("Class = 4 (thresh 80)", {"class_id": "4", "threshold": "80"}),
    ("Search = Abishek (thresh 80)", {"search": "Abishek", "threshold": "80"}),
    ("Search = Abinaya (thresh 80)", {"search": "Abinaya", "threshold": "80"}),
    ("Search = NonExistent (thresh 80)", {"search": "XYZ123NonExistent", "threshold": "80"}),
]

for label, params in tests:
    res = requests.get(base_url, headers=headers, params=params)
    if res.status_code == 200:
        data = res.json()
        shortages = data.get("shortage_students", [])
        total_cnt = data.get("shortage_total_count", len(shortages))
        print(f"\n--- {label} --- (Status: {res.status_code})")
        print(f"Total count: {total_cnt}, List length: {len(shortages)}")
        for s in shortages[:5]:
            print(f"  {s['full_name']} ({s['roll_number']}) | {s['department']} | {s['year_of_study']} | {s['class_name']} | {s['attended_sessions']}/{s['total_sessions']} = {s['attendance_rate']}%")
    else:
        print(f"\n--- {label} --- FAILED: {res.status_code} {res.text}")

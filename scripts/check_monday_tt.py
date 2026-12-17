import sys
sys.path.insert(0, '.')
import requests
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

db = SessionLocal()
u = db.query(User).filter_by(username='mathu').first()
token = create_access_token(str(u.id), 'HOD')
headers = {'Authorization': f'Bearer {token}'}

r = requests.get('http://localhost:8000/api/v1/hod/timetable?day_of_week=MONDAY', headers=headers)
print('Status:', r.status_code)
entries = r.json()
print(f'Total MONDAY entries across department: {len(entries)}')
for e in entries:
    print(f"P{e['period_number']} ({e['start_time']}-{e['end_time']}) | Class: {e['class_name']} | Subj: {e['subject_name']} | Fac: {e['effective_faculty']}")

import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.engines.policy_engine import AttendancePolicyEngine

db = SessionLocal()
engine = AttendancePolicyEngine(db)
items = engine.get_student_shortage_list(threshold=75.0)
print('Total students below 75% returned by policy engine:', len(items))
for it in items:
    print(f"{it['student_name']} | {it['register_number']} | {it['department']} | {it['year_of_study']} | {it['present_periods']}/{it['total_periods']} | {it['percentage']}%")
db.close()

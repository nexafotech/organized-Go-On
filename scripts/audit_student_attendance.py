import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.academic import ClassSection
from app.engines.policy_engine import AttendancePolicyEngine

db = SessionLocal()
engine = AttendancePolicyEngine(db)
all_students = db.query(Student).filter(Student.is_deleted == False).all()
print(f"Total active students in DB: {len(all_students)}")

batch_res = engine.calculate_students_attendance_batch([s.id for s in all_students])
percentages = []
below_75 = []
between_75_80 = []
above_80 = []
zero_sessions = []

for s in all_students:
    att = batch_res.get(s.id) or engine.calculate_student_attendance(s.id)
    tot = att["total"]
    pres = att["present"]
    pct = att["percentage"]
    percentages.append(pct)
    if tot == 0:
        zero_sessions.append((s, att))
    elif pct < 75.0:
        below_75.append((s, att))
    elif pct < 80.0:
        between_75_80.append((s, att))
    else:
        above_80.append((s, att))

print(f"Students with total_sessions == 0: {len(zero_sessions)}")
print(f"Students with percentage < 75%: {len(below_75)}")
for s, att in below_75:
    print(f"  BELOW 75: {s.full_name} ({s.roll_number}) - Dept: {s.department} - Class: {s.class_section.name if s.class_section else 'None'} - {att['present']}/{att['total']} = {att['percentage']}%")

print(f"Students with 75% <= percentage < 80%: {len(between_75_80)}")
for s, att in between_75_80[:10]:
    print(f"  75-80%: {s.full_name} ({s.roll_number}) - Dept: {s.department} - {att['present']}/{att['total']} = {att['percentage']}%")

print(f"Students with percentage >= 80%: {len(above_80)}")

# Check departments and classes of all students
dept_counts = {}
for s in all_students:
    dept_counts[s.department] = dept_counts.get(s.department, 0) + 1
print(f"Student counts by department: {dept_counts}")

class_counts = {}
for s in all_students:
    cname = s.class_section.name if s.class_section else "No Class"
    class_counts[cname] = class_counts.get(cname, 0) + 1
print(f"Student counts by class: {class_counts}")

db.close()

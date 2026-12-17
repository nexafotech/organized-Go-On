import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.student import Student
from app.engines.policy_engine import AttendancePolicyEngine

db = SessionLocal()
engine = AttendancePolicyEngine(db)
students = db.query(Student).filter(Student.is_deleted == False).order_by(Student.roll_number.asc()).all()
batch_res = engine.calculate_students_attendance_batch([s.id for s in students])

sorted_students = sorted(students, key=lambda s: batch_res[s.id]["percentage"])
print("Lowest 10 students by attendance percentage:")
for s in sorted_students[:10]:
    att = batch_res[s.id]
    cs = s.class_section
    print(f"{s.roll_number} | {s.full_name} | {cs.name if cs else 'None'} | {att['present']}/{att['total']} | {att['percentage']}%")

print("\nHighest 5 students by attendance percentage:")
for s in sorted_students[-5:]:
    att = batch_res[s.id]
    cs = s.class_section
    print(f"{s.roll_number} | {s.full_name} | {cs.name if cs else 'None'} | {att['present']}/{att['total']} | {att['percentage']}%")

db.close()

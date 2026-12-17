import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import Faculty, User
from app.models.student import Student
from app.models.academic import ClassSection
import re

db = SessionLocal()

print("=== FACULTY IN DB ===")
facs = db.query(Faculty).all()
for f in facs:
    print(f"ID={f.id}, emp_id={f.employee_id}, name={f.full_name}, dept={f.department}, user={f.user.username if f.user else None}")

print("\n=== STUDENTS IN DB ===")
students = db.query(Student).all()
print(f"Total students: {len(students)}")

rolls = [s.roll_number for s in students if s.roll_number]
print("Student roll count:", len(rolls))
by_prefix = {}
for r in sorted(rolls):
    prefix = r[:8] if len(r) >= 8 else "OTHER"
    by_prefix.setdefault(prefix, []).append(r)

for prefix, rlist in by_prefix.items():
    print(f"Prefix {prefix}: count={len(rlist)}, min={rlist[0]}, max={rlist[-1]}")

print("\n=== CLASS SECTIONS IN DB ===")
sections = db.query(ClassSection).all()
for cs in sections:
    print(f"ID={cs.id}, name={cs.name}, grade={cs.grade_level}, dept_id={cs.department_id}, sem={cs.semester}, year={cs.academic_year}")

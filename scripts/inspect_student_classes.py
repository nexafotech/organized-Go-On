import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.academic import ClassSection

db = SessionLocal()

for cs in db.query(ClassSection).all():
    print(f"\nClassSection ID={cs.id}, name='{cs.name}', grade='{cs.grade_level}', year='{cs.academic_year}'")
    students = db.query(Student).filter(Student.class_id == cs.id).all()
    print(f"  Student count: {len(students)}")
    if students:
        sample = [s.roll_number for s in students[:5]]
        print(f"  Sample rolls: {sample}")
        prefixes = set(s.roll_number[:9] for s in students if s.roll_number and len(s.roll_number) >= 9)
        print(f"  Prefixes (first 9 chars): {prefixes}")

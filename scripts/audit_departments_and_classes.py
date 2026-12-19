import sys
sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.academic import ClassSection
from app.models.attendance import AttendanceRecord, ClassSession
from sqlalchemy import func

db = SessionLocal()

# Check all students in DB
all_stus = db.query(Student).all()
print(f"Total students in DB (including is_deleted): {len(all_stus)}")
deleted_stus = db.query(Student).filter(Student.is_deleted == True).all()
print(f"Deleted/archived students: {len(deleted_stus)}")

# Distinct departments among students
depts = db.query(Student.department).distinct().all()
print("Student departments:", depts)

# Distinct classes
classes = db.query(ClassSection).all()
print(f"Total classes in DB: {len(classes)}")
for c in classes:
    stu_count = db.query(func.count(Student.id)).filter(Student.class_id == c.id, Student.is_deleted == False).scalar()
    print(f"  Class ID {c.id}: '{c.name}', grade_level='{c.grade_level}', academic_year='{c.academic_year}', students={stu_count}")

# Check attendance records count
rec_count = db.query(func.count(AttendanceRecord.id)).scalar()
sess_count = db.query(func.count(ClassSession.id)).scalar()
print(f"Total Attendance Records: {rec_count}, Total Class Sessions: {sess_count}")

# Check distribution of percentage if threshold is varied (e.g. 75, 80, 85, 90, 95, 100)
from app.engines.policy_engine import AttendancePolicyEngine
engine = AttendancePolicyEngine(db)
active_students = db.query(Student).filter(Student.is_deleted == False).all()
batch_res = engine.calculate_students_attendance_batch([s.id for s in active_students])

thresholds = [70, 75, 80, 85, 90, 95, 100]
for th in thresholds:
    count = sum(1 for s in active_students if (batch_res.get(s.id) or engine.calculate_student_attendance(s.id))["percentage"] < th)
    print(f"Students with attendance < {th}%: {count}")

db.close()

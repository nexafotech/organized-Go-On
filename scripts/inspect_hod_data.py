import sys, os
sys.path.insert(0, os.path.abspath('.'))
from app.core.database import SessionLocal
from app.models.user import User, Faculty
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord
from app.models.hod import FacultySubstitution

db = SessionLocal()
hod = db.query(User).filter(User.username == 'mathu').first()
fp = hod.faculty_profile
dept = fp.department
print(f"HOD: {hod.username} ({fp.full_name}) | Dept: {dept}")

# Classes in this department (or with students in this department)
stus = db.query(Student).filter(Student.department == dept, Student.is_deleted == False).all()
class_ids = list({s.class_id for s in stus if s.class_id})
print(f"\nStudents in {dept}: {len(stus)} students across class IDs {class_ids}")

classes = db.query(ClassSection).filter(ClassSection.id.in_(class_ids)).all()
print("\nDepartment Classes:")
for c in classes:
    c_stus = [s for s in stus if s.class_id == c.id]
    print(f"  Class ID {c.id}: {c.name} | Grade: {c.grade_level} | Enrolled: {len(c_stus)}")

# Faculty in this department
facs = db.query(Faculty).filter(Faculty.department == dept).all()
print(f"\nFaculty in {dept} ({len(facs)}):")
for f in facs:
    print(f"  Faculty ID {f.id} (user_id {f.user_id}): {f.full_name}")

# Subjects in this department
subjects = (
    db.query(Subject)
    .join(FacultyAssignment, Subject.id == FacultyAssignment.subject_id)
    .filter(FacultyAssignment.class_id.in_(class_ids))
    .distinct()
    .all()
)
print(f"\nSubjects for department classes ({len(subjects)}):")
for s in subjects:
    print(f"  Subject ID {s.id}: {s.code} - {s.name}")

# Substitutions in this department
subs = db.query(FacultySubstitution).filter(FacultySubstitution.department == dept).all()
print(f"\nSubstitutions in {dept} ({len(subs)}):")
for s in subs:
    orig = s.absent_faculty.full_name if s.absent_faculty else "Unknown"
    sub = s.substitute_faculty.full_name if s.substitute_faculty else "Unknown"
    c_name = s.class_section.name if s.class_section else "Unknown"
    sub_name = s.subject.name if s.subject else "Unknown"
    print(f"  Sub ID {s.id}: Date {s.date} | Class: {c_name} | Subj: {sub_name} | Orig: {orig} | Sub: {sub} | Status: {s.status}")

# Attendance date range in this department
att_dates = (
    db.query(ClassSession.date)
    .join(AttendanceRecord, ClassSession.id == AttendanceRecord.session_id)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .filter(Student.department == dept)
    .distinct()
    .all()
)
print(f"\nAttendance dates in {dept}: {sorted([d[0] for d in att_dates])}")

db.close()

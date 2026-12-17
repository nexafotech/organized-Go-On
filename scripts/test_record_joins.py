import sys, os
sys.path.insert(0, os.path.abspath('.'))
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus
from app.models.user import Faculty

db = SessionLocal()
records = (
    db.query(AttendanceRecord, Student, ClassSection, ClassSession)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    .outerjoin(ClassSection, Student.class_id == ClassSection.id)
    .filter(Student.department == "CSE Cyber Security", ClassSession.date == "2026-10-24")
    .limit(5)
    .all()
)
print(f"Sample records on 2026-10-24 ({len(records)}):")
for r, s, cs, sess in records:
    # Subject & faculty
    subj = "—"
    fac = "—"
    if sess.timetable_entry and sess.timetable_entry.assignment:
        if sess.timetable_entry.assignment.subject:
            subj = sess.timetable_entry.assignment.subject.name
        if sess.timetable_entry.assignment.faculty:
            fac = sess.timetable_entry.assignment.faculty.full_name
    elif sess.faculty:
        fac = sess.faculty.full_name
    print(f"  ID {r.id}: {s.roll_number} {s.full_name} | Class: {cs.name if cs else '—'} | Subj: {subj} | Fac: {fac} | Status: {r.status.value}")

db.close()

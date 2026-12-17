import sys, os, re
sys.path.insert(0, os.path.abspath('.'))
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.models.user import Faculty
from sqlalchemy import or_

def extract_year_number(year_str):
    if not year_str or year_str == "All Years":
        return None
    s = str(year_str).strip().lower()
    if "1" in s or "first" in s or ("i" in s and not "ii" in s and not "iii" in s):
        return 1
    if "2" in s or "second" in s or ("ii" in s and not "iii" in s):
        return 2
    if "3" in s or "third" in s or "iii" in s:
        return 3
    if "4" in s or "fourth" in s or "iv" in s:
        return 4
    return None

def class_matches_year(c, y_num):
    if not c or not y_num:
        return True
    roman = ["", "I", "II", "III", "IV"][y_num] if 1 <= y_num <= 4 else ""
    target_texts = [c.grade_level or "", c.academic_year or "", c.name or ""]
    combined = " ".join(target_texts)
    patterns = [
        rf"\b{y_num}(st|nd|rd|th)?\s+Year\b",
        rf"\bYear\s+{y_num}\b",
        rf"\b{roman}\s+Year\b" if roman else "",
        rf"\bYear\s+{roman}\b" if roman else ""
    ]
    for pat in patterns:
        if pat and re.search(pat, combined, re.IGNORECASE):
            return True
    return False

db = SessionLocal()
dept = "CSE Cyber Security"

# Test 1: Single day attendance query
q = (
    db.query(AttendanceRecord, Student, ClassSection, ClassSession)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    .outerjoin(ClassSection, Student.class_id == ClassSection.id)
    .filter(Student.department == dept, Student.is_deleted == False)
    .filter(ClassSession.date >= "2026-10-24", ClassSession.date <= "2026-10-24")
)
records = q.all()
print(f"Test 1 - Single Day (2026-10-24): {len(records)} records")

# Test 2: Filter by subject (Subject 14: OOPS)
q_subj = (
    db.query(AttendanceRecord, Student, ClassSection, ClassSession)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    .outerjoin(ClassSection, Student.class_id == ClassSection.id)
    .outerjoin(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
    .outerjoin(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
    .filter(Student.department == dept, Student.is_deleted == False)
    .filter(ClassSession.date == "2026-10-24")
    .filter(FacultyAssignment.subject_id == 14)
)
records_subj = q_subj.all()
print(f"Test 2 - Subject 14 (OOPS) Filter: {len(records_subj)} records")

# Test 3: Filter by faculty (Faculty 5: Sivakumar)
q_fac = (
    db.query(AttendanceRecord, Student, ClassSection, ClassSession)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    .outerjoin(ClassSection, Student.class_id == ClassSection.id)
    .outerjoin(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
    .outerjoin(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
    .filter(Student.department == dept, Student.is_deleted == False)
    .filter(ClassSession.date == "2026-10-24")
    .filter(or_(ClassSession.faculty_id == 5, FacultyAssignment.faculty_id == 5))
)
records_fac = q_fac.all()
print(f"Test 3 - Faculty 5 (Sivakumar) Filter: {len(records_fac)} records")

# Test 4: Search student 'ABISHEK'
q_search = (
    db.query(AttendanceRecord, Student, ClassSection, ClassSession)
    .join(Student, AttendanceRecord.student_id == Student.id)
    .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    .outerjoin(ClassSection, Student.class_id == ClassSection.id)
    .filter(Student.department == dept, Student.is_deleted == False)
    .filter(ClassSession.date == "2026-10-24")
    .filter(or_(Student.full_name.ilike("%ABISHEK%"), Student.roll_number.ilike("%ABISHEK%")))
)
records_search = q_search.all()
print(f"Test 4 - Search 'ABISHEK': {len(records_search)} records")

# Test 5: Substitution query
subs_q = (
    db.query(FacultySubstitution)
    .filter(FacultySubstitution.department == dept)
    .filter(FacultySubstitution.status == SubstitutionStatus.CONFIRMED)
)
print(f"Test 5 - Substitution CONFIRMED: {subs_q.count()} records")

db.close()

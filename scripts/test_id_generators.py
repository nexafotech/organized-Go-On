import sys
sys.path.insert(0, '.')
import re
from typing import Optional, Set
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.user import Faculty, User
from app.models.student import Student
from app.models.academic import ClassSection

def generate_next_faculty_id(db: Session, department: Optional[str] = None, exclude_set: Optional[Set[str]] = None) -> str:
    """
    Safely generates the next sequential Faculty Employee ID following institutional conventions.
    Inspects existing Faculty.employee_id and User.login_identifier matching '^FAC0*(\d+)$'.
    If existing IDs use 2 digits (e.g. FAC01..FAC08), continues with 2 digits (FAC09, FAC10...).
    If existing IDs use 3 digits (e.g. FAC001) or table is empty, uses 3 digits.
    Guarantees uniqueness against Faculty and User records.
    """
    used = set(exclude_set or set())
    for f in db.query(Faculty.employee_id).all():
        if f[0]:
            used.add(f[0].strip().upper())
    for u in db.query(User.login_identifier).filter(User.login_identifier.isnot(None)).all():
        if u[0]:
            used.add(u[0].strip().upper())

    fac_matches = []
    has_3_digit = False
    for emp_id in used:
        m = re.match(r'^FAC0*(\d+)$', emp_id, re.IGNORECASE)
        if m:
            num = int(m.group(1))
            raw_digits = re.search(r'\d+', emp_id).group(0)
            if len(raw_digits) >= 3:
                has_3_digit = True
            fac_matches.append(num)

    if fac_matches:
        next_num = max(fac_matches) + 1
        width = 3 if (has_3_digit or next_num >= 100) else 2
    else:
        next_num = 1
        width = 3

    while True:
        candidate = f"FAC{next_num:0{width}d}"
        if candidate.upper() not in used:
            # Check db again for concurrent commits
            if not db.query(Faculty).filter(Faculty.employee_id == candidate).first() and \
               not db.query(User).filter((User.username == candidate) | (User.login_identifier == candidate)).first():
                return candidate
        next_num += 1
        if next_num >= 100 and width < 3:
            width = 3


def generate_next_student_registration(
    db: Session,
    class_id: Optional[int] = None,
    department: Optional[str] = None,
    grade_level: Optional[str] = None,
    exclude_set: Optional[Set[str]] = None
) -> str:
    """
    Safely generates the next sequential Student Registration / Roll Number.
    Follows institutional 12-digit convention:
    - 7210: College code
    - 25 / 24 / 26: Admission year based on grade level (II Year = 25, III Year = 24, I Year = 26)
    - 149: Department code (149 = Cyber Security / CSE)
    - xxx: 3-digit student sequence (001, 002, ...)
    If class has existing students with a prefix, adopts that prefix.
    If no prefix can be derived, defaults to 721000000xxx.
    """
    used = set(exclude_set or set())
    for s in db.query(Student.roll_number).all():
        if s[0]:
            used.add(s[0].strip())
    for u in db.query(User.username).all():
        if u[0]:
            used.add(u[0].strip())

    prefix = None
    if class_id:
        cs = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if cs:
            # Check existing students in this class
            class_students = db.query(Student.roll_number).filter(Student.class_id == class_id).all()
            for cs_roll in class_students:
                if cs_roll[0] and len(cs_roll[0]) == 12 and cs_roll[0].startswith("7210"):
                    prefix = cs_roll[0][:9]
                    break
            if not prefix:
                # Derive from grade level
                grade = (cs.grade_level or cs.name or "").upper()
                year_code = "25" if "II" in grade else ("24" if "III" in grade else ("26" if "I" in grade else "23"))
                dept_code = "149"
                prefix = f"7210{year_code}{dept_code}"

    if not prefix:
        # Check all existing students in DB
        all_rolls = [r for r in used if len(r) == 12 and r.startswith("7210") and r.isdigit()]
        if all_rolls:
            from collections import Counter
            prefix_counts = Counter(r[:9] for r in all_rolls)
            prefix = prefix_counts.most_common(1)[0][0]
        else:
            prefix = "721000000"

    # Find next sequence number for this prefix
    seq_nums = []
    for r in used:
        if r.startswith(prefix) and len(r) == 12:
            suffix_str = r[len(prefix):]
            if suffix_str.isdigit():
                val = int(suffix_str)
                # Keep regular sequence separate from lateral entries (301+)
                if val < 300:
                    seq_nums.append(val)

    next_seq = max(seq_nums) + 1 if seq_nums else 1

    while True:
        candidate = f"{prefix}{next_seq:03d}"
        if candidate not in used:
            if not db.query(Student).filter(Student.roll_number == candidate).first() and \
               not db.query(User).filter(User.username == candidate).first():
                return candidate
        next_seq += 1


db = SessionLocal()
print("Next Faculty ID for live DB:", generate_next_faculty_id(db))
cs1 = db.query(ClassSection).filter(ClassSection.name.like('%Class 1%')).first()
print(f"Next Student Reg for Class 1 (ID={cs1.id if cs1 else None}):", generate_next_student_registration(db, class_id=cs1.id if cs1 else None))
cs2 = db.query(ClassSection).filter(ClassSection.name.like('%Class 2%')).first()
print(f"Next Student Reg for Class 2 (ID={cs2.id if cs2 else None}):", generate_next_student_registration(db, class_id=cs2.id if cs2 else None))
print("Next Student Reg for no class:", generate_next_student_registration(db))

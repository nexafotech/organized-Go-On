from sqlalchemy import text, func
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection
from datetime import datetime, timezone

db = SessionLocal()
try:
    print("=== DETAILED ACCOUNT AUDIT ===")

    # 1. Total users
    all_users = db.query(User).order_by(User.id.asc()).all()
    print(f"Total User records: {len(all_users)}")

    # 2. Check duplicate usernames (case-insensitive)
    usernames = {}
    dup_usernames = []
    for u in all_users:
        uname_lower = (u.username or "").lower().strip()
        if uname_lower in usernames:
            dup_usernames.append((u.id, u.username, usernames[uname_lower]))
        else:
            usernames[uname_lower] = u.id
    print(f"Duplicate usernames: {len(dup_usernames)} -> {dup_usernames}")

    # 3. Check duplicate emails (case-insensitive, non-empty)
    emails = {}
    dup_emails = []
    for u in all_users:
        if u.email:
            em_lower = u.email.lower().strip()
            if em_lower in emails:
                dup_emails.append((u.id, u.email, emails[em_lower]))
            else:
                emails[em_lower] = u.id
    print(f"Duplicate emails: {len(dup_emails)} -> {dup_emails}")

    # 4. Check duplicate roll_numbers in students
    all_students = db.query(Student).all()
    rolls = {}
    dup_rolls = []
    for s in all_students:
        r_lower = (s.roll_number or "").lower().strip()
        if r_lower in rolls:
            dup_rolls.append((s.id, s.roll_number, rolls[r_lower]))
        else:
            rolls[r_lower] = s.id
    print(f"Duplicate student roll_numbers: {len(dup_rolls)} -> {dup_rolls}")

    # 5. Check duplicate employee_ids in faculty
    all_faculty = db.query(Faculty).all()
    emp_ids = {}
    dup_emp_ids = []
    for f in all_faculty:
        e_lower = (f.employee_id or "").lower().strip()
        if e_lower in emp_ids:
            dup_emp_ids.append((f.id, f.employee_id, emp_ids[e_lower]))
        else:
            emp_ids[e_lower] = f.id
    print(f"Duplicate faculty employee_ids: {len(dup_emp_ids)} -> {dup_emp_ids}")

    # 6. Check locked accounts
    now = datetime.now(timezone.utc)
    locked_accounts = [u for u in all_users if u.locked_until and u.locked_until.replace(tzinfo=timezone.utc if u.locked_until.tzinfo is None else u.locked_until.tzinfo) > now]
    print(f"Locked accounts: {len(locked_accounts)}")

    # 7. Check inactive accounts
    inactive_accounts = [u for u in all_users if not u.is_active]
    print(f"Inactive accounts: {len(inactive_accounts)}")

    # 8. Check force_password_change accounts
    pending_setup_accounts = [u for u in all_users if u.force_password_change]
    print(f"Pending setup (force_password_change=True): {len(pending_setup_accounts)}")

    # 9. Check missing fields
    missing_username = [u for u in all_users if not u.username or not u.username.strip()]
    print(f"Users missing username: {len(missing_username)}")

    # 10. Check profiles completeness
    faculty_user_ids = {f.user_id for f in all_faculty}
    student_user_ids = {s.user_id for s in all_students}
    
    fac_without_profile = [u for u in all_users if u.role == UserRole.FACULTY and u.id not in faculty_user_ids]
    print(f"Faculty users without Faculty profile: {len(fac_without_profile)}")

    stu_without_profile = [u for u in all_users if u.role == UserRole.STUDENT and u.id not in student_user_ids]
    print(f"Student users without Student profile: {len(stu_without_profile)}")

    admin_without_profile = [u for u in all_users if u.role == UserRole.ADMIN]
    print(f"Admin users: {len(admin_without_profile)}")

    # 11. Students without class_id or department
    students_missing_class = [s for s in all_students if s.class_id is None]
    students_missing_dept = [s for s in all_students if not s.department]
    print(f"Students missing class_id: {len(students_missing_class)}")
    print(f"Students missing department: {len(students_missing_dept)}")

    # 12. Faculty missing department
    fac_missing_dept = [f for f in all_faculty if not f.department]
    print(f"Faculty missing department: {len(fac_missing_dept)}")

finally:
    db.close()

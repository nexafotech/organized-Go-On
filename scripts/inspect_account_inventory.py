from sqlalchemy import inspect, func
from app.core.database import SessionLocal, engine
from app.models.user import User, UserRole, Faculty, PasswordChangeWindow, AdminSupportSession
from app.models.student import Student
from app.models.academic import ClassSection

db = SessionLocal()
try:
    print("=== DATABASE OVERVIEW ===")
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print("Tables:", len(tables), tables)

    total_users = db.query(User).count()
    print(f"Total Users in 'users' table: {total_users}")

    role_counts = db.query(User.role, func.count(User.id)).group_by(User.role).all()
    print("User count by role:")
    for role, count in role_counts:
        print(f"  {role}: {count}")

    active_counts = db.query(User.is_active, func.count(User.id)).group_by(User.is_active).all()
    print("User count by is_active:")
    for is_act, count in active_counts:
        print(f"  is_active={is_act}: {count}")

    force_pw_counts = db.query(User.force_password_change, func.count(User.id)).group_by(User.force_password_change).all()
    print("User count by force_password_change:")
    for fpc, count in force_pw_counts:
        print(f"  force_password_change={fpc}: {count}")

    total_faculty = db.query(Faculty).count()
    print(f"Total Faculty in 'faculty' table: {total_faculty}")

    total_students = db.query(Student).count()
    print(f"Total Students in 'students' table: {total_students}")

    students_with_user = db.query(Student).filter(Student.user_id.isnot(None)).count()
    students_without_user = db.query(Student).filter(Student.user_id.is_(None)).count()
    print(f"Students with user_id: {students_with_user}, without user_id: {students_without_user}")

    faculty_with_user = db.query(Faculty).filter(Faculty.user_id.isnot(None)).count()
    faculty_without_user = db.query(Faculty).filter(Faculty.user_id.is_(None)).count()
    print(f"Faculty with user_id: {faculty_with_user}, without user_id: {faculty_without_user}")

    # Check class advisors
    classes = db.query(ClassSection).all()
    advisors_count = sum(1 for c in classes if c.class_advisor_id is not None)
    print(f"Total ClassSections: {len(classes)}, with assigned Class Advisor: {advisors_count}")

finally:
    db.close()

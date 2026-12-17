from sqlalchemy import text
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.academic import ClassSection

db = SessionLocal()
try:
    users = db.query(User).order_by(User.id.asc()).all()
    print(f"Total Users: {len(users)}")

    # Map class advisors
    classes = db.query(ClassSection).all()
    advisor_faculty_ids = {c.class_advisor_id: c.name for c in classes if c.class_advisor_id}
    print(f"Advisor Faculty IDs: {advisor_faculty_ids}")

    faculty_map = {f.user_id: f for f in db.query(Faculty).all()}
    student_map = {s.user_id: s for s in db.query(Student).all()}

    categories = {
        "Super Admin": [],
        "Principal Admin": [],
        "HOD": [],
        "Faculty": [],
        "Class Advisor": [],
        "Student": [],
        "Audit/Test Admin": [],
        "Audit/Test Faculty": [],
        "Other/Incomplete": [],
    }

    for u in users:
        is_audit = u.username.startswith("audit_") or u.username.startswith("test_")
        fac = faculty_map.get(u.id)
        stu = student_map.get(u.id)

        if u.role == UserRole.ADMIN:
            if is_audit:
                categories["Audit/Test Admin"].append(u)
            else:
                categories["Super Admin"].append(u)
        elif u.role == UserRole.PRINCIPAL:
            categories["Principal Admin"].append(u)
        elif u.role == UserRole.HOD:
            categories["HOD"].append(u)
        elif u.role == UserRole.FACULTY:
            if fac and fac.id in advisor_faculty_ids:
                categories["Class Advisor"].append((u, fac, advisor_faculty_ids[fac.id]))
            elif fac:
                categories["Faculty"].append((u, fac))
            elif is_audit:
                categories["Audit/Test Faculty"].append(u)
            else:
                categories["Other/Incomplete"].append(u)
        elif u.role == UserRole.STUDENT:
            categories["Student"].append((u, stu))
        else:
            categories["Other/Incomplete"].append(u)

    print("\nAccount Categorization Summary:")
    for cat, lst in categories.items():
        print(f"  {cat}: {len(lst)}")

    print("\nSuper Admin Accounts:")
    for u in categories["Super Admin"]:
        print(f"  ID={u.id}, username='{u.username}', email='{u.email}', active={u.is_active}, created={u.created_at}")

    print("\nClass Advisors:")
    for u, f, cname in categories["Class Advisor"]:
        print(f"  ID={u.id}, username='{u.username}', emp_id='{f.employee_id}', name='{f.full_name}', advises='{cname}'")

    print("\nOfficial Faculty:")
    for u, f in categories["Faculty"]:
        print(f"  ID={u.id}, username='{u.username}', emp_id='{f.employee_id}', name='{f.full_name}', dept='{f.department}'")

    print("\nOther/Incomplete Accounts:")
    for u in categories["Other/Incomplete"]:
        print(f"  ID={u.id}, username='{u.username}', role='{u.role}', email='{u.email}'")

finally:
    db.close()

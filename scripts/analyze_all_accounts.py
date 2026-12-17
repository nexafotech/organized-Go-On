from sqlalchemy import text
from app.core.database import SessionLocal

db = SessionLocal()
try:
    print("=== USERNAMES SUMMARY ===")
    admin_users = db.execute(text("SELECT id, username, email, is_active, force_password_change, created_at FROM users WHERE role = 'ADMIN'")).fetchall()
    print(f"Total ADMIN: {len(admin_users)}")
    real_admins = [u for u in admin_users if not u[1].startswith("audit_") and not u[1].startswith("test_")]
    print(f"Non-audit/test ADMIN users ({len(real_admins)}):")
    for u in real_admins:
        print(f"  ID={u[0]}, username='{u[1]}', email='{u[2]}', is_active={u[3]}, force_pw={u[4]}, created_at={u[5]}")

    print("\nAudit/test ADMIN sample (first 10 of %d):" % (len(admin_users) - len(real_admins)))
    audit_admins = [u for u in admin_users if u[1].startswith("audit_") or u[1].startswith("test_")]
    for u in audit_admins[:10]:
        print(f"  ID={u[0]}, username='{u[1]}', email='{u[2]}'")

    print("\n=== FACULTY USERS ===")
    fac_users = db.execute(text("SELECT u.id, u.username, u.email, u.is_active, u.force_password_change, u.created_at, f.employee_id, f.full_name, f.department, f.phone FROM users u LEFT JOIN faculty f ON f.user_id = u.id WHERE u.role = 'FACULTY'")).fetchall()
    print(f"Total FACULTY: {len(fac_users)}")
    real_fac = [u for u in fac_users if not u[1].startswith("audit_") and not u[1].startswith("test_")]
    print(f"Non-audit/test FACULTY users ({len(real_fac)}):")
    for u in real_fac:
        print(f"  ID={u[0]}, username='{u[1]}', emp_id='{u[6]}', name='{u[7]}', dept='{u[8]}', phone='{u[9]}'")

    print("\n=== STUDENT USERS ===")
    stu_users = db.execute(text("SELECT u.id, u.username, u.email, u.is_active, u.force_password_change, u.created_at, s.roll_number, s.full_name, s.department, s.class_id FROM users u LEFT JOIN students s ON s.user_id = u.id WHERE u.role = 'STUDENT'")).fetchall()
    print(f"Total STUDENT: {len(stu_users)}")
    print("Sample 10 Students:")
    for u in stu_users[:10]:
        print(f"  ID={u[0]}, username='{u[1]}', roll='{u[6]}', name='{u[7]}', dept='{u[8]}', class_id={u[9]}")

    print("\n=== CLASS ADVISORS IN CLASS SECTIONS ===")
    advisors = db.execute(text("""
        SELECT cs.id, cs.name, cs.grade_level, cs.academic_year, cs.class_advisor_id, f.employee_id, f.full_name, u.username, u.id
        FROM class_sections cs
        LEFT JOIN faculty f ON f.id = cs.class_advisor_id
        LEFT JOIN users u ON u.id = f.user_id
    """)).fetchall()
    for adv in advisors:
        print(f"  Class #{adv[0]} '{adv[1]}': Advisor Faculty ID={adv[4]}, EmpID={adv[5]}, Name='{adv[6]}', Username='{adv[7]}', UserID={adv[8]}")

finally:
    db.close()

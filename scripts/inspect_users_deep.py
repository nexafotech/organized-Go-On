import sys
from sqlalchemy import text
from app.core.database import SessionLocal

db = SessionLocal()
try:
    print("=== RAW ROLES IN USERS TABLE ===")
    res = db.execute(text("SELECT role, COUNT(*) FROM users GROUP BY role")).fetchall()
    for row in res:
        print(f"  Role '{row[0]}': {row[1]}")

    print("\n=== CHECK PRINCIPAL & HOD USERNAMES ===")
    res_prin = db.execute(text("SELECT id, username, email, role FROM users WHERE username LIKE '%prin%' OR role LIKE '%PRIN%' OR username LIKE '%hod%' OR role LIKE '%HOD%'")).fetchall()
    print(f"Found {len(res_prin)} users matching prin/hod:")
    for r in res_prin[:20]:
        print(f"  ID={r[0]}, username='{r[1]}', email='{r[2]}', role='{r[3]}'")

    print("\n=== SAMPLE ADMIN USERS ===")
    res_adm = db.execute(text("SELECT id, username, email, role, is_active FROM users WHERE role = 'ADMIN' LIMIT 15")).fetchall()
    for r in res_adm:
        print(f"  ID={r[0]}, username='{r[1]}', email='{r[2]}', role='{r[3]}', is_active={r[4]}")

    print("\n=== SAMPLE FACULTY USERS ===")
    res_fac = db.execute(text("SELECT u.id, u.username, u.email, u.role, f.employee_id, f.full_name, f.department FROM users u LEFT JOIN faculty f ON f.user_id = u.id WHERE u.role = 'FACULTY' LIMIT 15")).fetchall()
    for r in res_fac:
        print(f"  ID={r[0]}, username='{r[1]}', email='{r[2]}', emp_id='{r[4]}', name='{r[5]}', dept='{r[6]}'")

    print("\n=== CHECK USERS WITHOUT FACULTY OR STUDENT PROFILE ===")
    res_no_profile = db.execute(text("""
        SELECT u.id, u.username, u.email, u.role, u.login_identifier 
        FROM users u 
        LEFT JOIN faculty f ON f.user_id = u.id 
        LEFT JOIN students s ON s.user_id = u.id 
        WHERE f.id IS NULL AND s.id IS NULL
    """)).fetchall()
    print(f"Total users without faculty or student profile: {len(res_no_profile)}")
    roles_no_profile = {}
    for r in res_no_profile:
        roles_no_profile[r[3]] = roles_no_profile.get(r[3], 0) + 1
    print("Breakdown of users without profile by role:", roles_no_profile)

finally:
    db.close()

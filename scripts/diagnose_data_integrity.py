import sqlite3
import json

def main():
    con = sqlite3.connect('attendance_system.db')
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    print("=== USERS BREAKDOWN ===")
    roles = cur.execute("SELECT role, is_active, COUNT(*) as cnt FROM users GROUP BY role, is_active").fetchall()
    for r in roles:
        print(f"Role: {r['role']}, is_active: {r['is_active']} -> Count: {r['cnt']}")

    print("\n=== SAMPLE ADMIN USERS (FIRST 10 & LAST 10) ===")
    admins_head = cur.execute("SELECT id, username, email, created_at FROM users WHERE role = 'ADMIN' ORDER BY id ASC LIMIT 10").fetchall()
    for a in admins_head:
        print(f"  ID: {a['id']}, user: {a['username']}, email: {a['email']}, created: {a['created_at']}")
    admins_tail = cur.execute("SELECT id, username, email, created_at FROM users WHERE role = 'ADMIN' ORDER BY id DESC LIMIT 10").fetchall()
    print("  ... tail ...")
    for a in admins_tail:
        print(f"  ID: {a['id']}, user: {a['username']}, email: {a['email']}, created: {a['created_at']}")

    print("\n=== FACULTY TABLE (13 ROWS) VS USERS (ROLE='FACULTY') ===")
    faculty_rows = cur.execute("SELECT id, user_id, employee_id, full_name, department FROM faculty").fetchall()
    print(f"Total in faculty table: {len(faculty_rows)}")
    for f in faculty_rows:
        print(f"  Faculty ID: {f['id']}, user_id: {f['user_id']}, emp_id: {f['employee_id']}, name: {f['full_name']}, dept: {f['department']}")

    fac_users = cur.execute("SELECT id, username, email, created_at FROM users WHERE role = 'FACULTY' ORDER BY id ASC").fetchall()
    print(f"\nTotal users with role='FACULTY': {len(fac_users)}")
    linked_user_ids = {f['user_id'] for f in faculty_rows}
    orphan_fac_users = [u for u in fac_users if u['id'] not in linked_user_ids]
    print(f"Orphan faculty users (in users but NOT in faculty table): {len(orphan_fac_users)}")
    for u in orphan_fac_users[:15]:
        print(f"  Orphan user ID: {u['id']}, username: {u['username']}, email: {u['email']}, created: {u['created_at']}")

    print("\n=== STUDENTS TABLE (148 ROWS) VS SEED ===")
    c1_seed = json.load(open('college_seed/students_class1_development.json'))
    c2_seed = json.load(open('college_seed/students_class2_development.json'))
    print(f"Seed Class 1: {len(c1_seed)} students | Seed Class 2: {len(c2_seed)} students | Total: {len(c1_seed) + len(c2_seed)}")

    students = cur.execute("SELECT s.id, s.roll_number, s.full_name, s.class_id, s.user_id, s.is_active, s.created_at, c.name as class_name FROM students s LEFT JOIN class_sections c ON s.class_id = c.id ORDER BY s.id ASC").fetchall()
    print(f"Total students in DB: {len(students)}")
    test_students = [s for s in students if s['id'] >= 120]
    print(f"Legitimate seed students (id <= 119): {len(students) - len(test_students)}")
    print(f"Test injected students (id >= 120): {len(test_students)}")
    for ts in test_students:
        print(f"  Test Student ID {ts['id']}: roll={ts['roll_number']}, name={ts['full_name']}, class={ts['class_name']} (id={ts['class_id']}), created={ts['created_at']}")

    print("\n=== DUPLICATE CHECKS IN STUDENTS ===")
    dup_rolls = cur.execute("SELECT roll_number, COUNT(*) as cnt FROM students GROUP BY roll_number HAVING cnt > 1").fetchall()
    print(f"Duplicate roll numbers in students: {len(dup_rolls)}")
    for d in dup_rolls:
        print(f"  Duplicate roll: {d['roll_number']} (count={d['cnt']})")

    dup_names = cur.execute("SELECT full_name, class_id, COUNT(*) as cnt FROM students GROUP BY full_name, class_id HAVING cnt > 1").fetchall()
    print(f"Duplicate full_name + class_id in students: {len(dup_names)}")
    for d in dup_names:
        print(f"  Duplicate name: {d['full_name']} in class {d['class_id']} (count={d['cnt']})")

if __name__ == '__main__':
    main()

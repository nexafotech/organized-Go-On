import sqlite3

def main():
    con = sqlite3.connect('attendance_system.db')
    cur = con.cursor()

    # 1. Test students
    test_stu = cur.execute('SELECT id, roll_number, full_name, class_id, user_id FROM students WHERE id >= 120').fetchall()
    print(f"Test Students to remove: {len(test_stu)}")
    for s in test_stu[:5]:
        print(f"  ID {s[0]} | Roll: {s[1]} | Name: {s[2]} | Class: {s[3]} | User: {s[4]}")
    if len(test_stu) > 5:
        print(f"  ... and {len(test_stu) - 5} more")

    test_stu_ids = [s[0] for s in test_stu]
    test_user_ids_from_stu = [s[4] for s in test_stu if s[4]]

    # Check attendance records for test students
    placeholders = ",".join("?" for _ in test_stu_ids)
    att_count = cur.execute(f"SELECT COUNT(*) FROM attendance_records WHERE student_id IN ({placeholders})", test_stu_ids).fetchone()[0]
    print(f"Attendance records for test students: {att_count}")

    # Check face embeddings for test students
    face_count = cur.execute(f"SELECT COUNT(*) FROM face_embeddings WHERE student_id IN ({placeholders})", test_stu_ids).fetchone()[0]
    print(f"Face embeddings for test students: {face_count}")

    # 2. Test users
    audit_users = cur.execute(
        "SELECT id, username, role FROM users WHERE username LIKE 'audit_admin_%' OR username LIKE 'audit_fac_%' OR username LIKE 'audit_pwd_%'"
    ).fetchall()
    print(f"\nTest Users (audit_* prefix): {len(audit_users)}")

    # Also check test faculty users (EMP-export_principal_tester, EMP-export_faculty_tester)
    test_fac = cur.execute("SELECT id, employee_id, full_name, user_id FROM faculty WHERE employee_id LIKE 'EMP-export_%'").fetchall()
    print(f"\nTest Faculty (export testers): {len(test_fac)}")
    for f in test_fac:
        print(f"  Faculty ID {f[0]} | Emp: {f[1]} | Name: {f[2]} | User ID: {f[3]}")

    # 3. Test class section
    test_classes = cur.execute("SELECT id, name FROM class_sections WHERE id = 6 OR name = 'CSE-Test-A'").fetchall()
    print(f"\nTest Class Sections: {test_classes}")

    # 4. Empty test sessions on 2026-10-23
    empty_sessions = cur.execute("""
        SELECT cs.id, cs.timetable_entry_id, cs.date, cs.faculty_id, COUNT(ar.id) as att_cnt
        FROM class_sessions cs
        LEFT JOIN attendance_records ar ON ar.session_id = cs.id
        WHERE cs.date = '2026-10-23' AND cs.timetable_entry_id = 194
        GROUP BY cs.id
    """).fetchall()
    print(f"\nTest Sessions for TT 194 on 2026-10-23: {len(empty_sessions)}")
    non_empty = [s for s in empty_sessions if s[4] > 0]
    print(f"Non-empty TT 194 sessions (MUST BE 0): {len(non_empty)}")

    # Real data validation
    real_stu_count = cur.execute("SELECT COUNT(*) FROM students WHERE id <= 119").fetchone()[0]
    print(f"\nReal Students Intact (IDs 1-119): {real_stu_count}/119")

    real_fac_count = cur.execute("SELECT COUNT(*) FROM faculty WHERE employee_id NOT LIKE 'EMP-export_%'").fetchone()[0]
    print(f"Real Faculty Intact: {real_fac_count}/11")

    total_att_real = cur.execute(f"SELECT COUNT(*) FROM attendance_records WHERE student_id NOT IN ({placeholders})", test_stu_ids).fetchone()[0]
    print(f"Real Attendance Records Intact: {total_att_real}")

if __name__ == '__main__':
    main()

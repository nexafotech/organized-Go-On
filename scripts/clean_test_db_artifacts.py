"""
Script to safely remove test leftovers from attendance_system.db
and restore institutional ground truth.
"""
import os
import sqlite3

def clean():
    db_url = os.environ.get("DATABASE_URL", "")
    if db_url.startswith("sqlite:///"):
        db_path = db_url[len("sqlite:///"):]
    else:
        db_path = "attendance_system.db"
    if os.path.basename(db_path).lower() == "attendance_system.db":
        raise RuntimeError("REFUSED: clean_test_db_artifacts cannot run against protected attendance_system.db")
    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    # 1. Official classes are ID 4 ("II Year CSE Cyber Security - Class 1") and ID 5 ("III Year CSE Cyber Security - Class 2")
    c.execute("SELECT id, name FROM class_sections WHERE id IN (4, 5)")
    official_classes = c.fetchall()
    print("Official classes:", official_classes)
    assert len(official_classes) == 2, "Expected exactly 2 official classes (IDs 4 and 5)"

    # 2. Find test class IDs
    c.execute("SELECT id, name FROM class_sections WHERE id NOT IN (4, 5)")
    test_classes = c.fetchall()
    test_class_ids = [row[0] for row in test_classes]
    print(f"Found {len(test_classes)} test classes to remove: {test_classes}")

    # 3. Find test students (roll_number NOT LIKE '7210%')
    c.execute("SELECT id, user_id, roll_number FROM students WHERE roll_number NOT LIKE '7210%'")
    test_students = c.fetchall()
    test_student_ids = [s[0] for s in test_students]
    test_student_user_ids = [s[1] for s in test_students if s[1] is not None]
    print(f"Found {len(test_students)} test students to remove.")

    # 4. Find test users (advisor_summary_user, notok_user_%, withtok_user_%, etc.)
    c.execute("SELECT id, username FROM users WHERE username LIKE 'notok_%' OR username LIKE 'withtok_%' OR username LIKE '%summary%' OR username LIKE 'ROLL%'")
    extra_test_users = c.fetchall()
    extra_test_user_ids = [u[0] for u in extra_test_users]
    all_test_user_ids = list(set(test_student_user_ids + extra_test_user_ids))
    print(f"Found {len(all_test_user_ids)} test users to remove.")

    # 5. Delete attendance records for test students or test sessions
    if test_student_ids:
        placeholders = ",".join("?" for _ in test_student_ids)
        c.execute(f"DELETE FROM attendance_records WHERE student_id IN ({placeholders})", test_student_ids)
        print(f"Deleted {c.rowcount} attendance records for test students.")

    # 6. Delete test class sessions and timetable entries
    if test_class_ids:
        placeholders = ",".join("?" for _ in test_class_ids)
        c.execute(f"SELECT id FROM timetable_entries WHERE assignment_id IN (SELECT id FROM faculty_assignments WHERE class_id IN ({placeholders}))", test_class_ids)
        test_tt_ids = [r[0] for r in c.fetchall()]
        if test_tt_ids:
            tt_ph = ",".join("?" for _ in test_tt_ids)
            c.execute(f"DELETE FROM attendance_records WHERE session_id IN (SELECT id FROM class_sessions WHERE timetable_entry_id IN ({tt_ph}))", test_tt_ids)
            c.execute(f"DELETE FROM class_sessions WHERE timetable_entry_id IN ({tt_ph})", test_tt_ids)
            c.execute(f"DELETE FROM timetable_entries WHERE id IN ({tt_ph})", test_tt_ids)
            print(f"Deleted timetable entries and sessions for test classes.")

    # Also clean test timetable entries where period_id in periods > 7
    c.execute("SELECT id FROM periods WHERE period_number > 7")
    high_period_ids = [r[0] for r in c.fetchall()]
    if high_period_ids:
        p_ph = ",".join("?" for _ in high_period_ids)
        c.execute(f"SELECT id FROM timetable_entries WHERE period_id IN ({p_ph})", high_period_ids)
        tt_p_ids = [r[0] for r in c.fetchall()]
        if tt_p_ids:
            tt_ph = ",".join("?" for _ in tt_p_ids)
            c.execute(f"DELETE FROM attendance_records WHERE session_id IN (SELECT id FROM class_sessions WHERE timetable_entry_id IN ({tt_ph}))", tt_p_ids)
            c.execute(f"DELETE FROM class_sessions WHERE timetable_entry_id IN ({tt_ph})", tt_p_ids)
            c.execute(f"DELETE FROM timetable_entries WHERE id IN ({tt_ph})", tt_p_ids)
        c.execute(f"DELETE FROM periods WHERE id IN ({p_ph})", high_period_ids)
        print(f"Deleted {len(high_period_ids)} periods with period_number > 7.")

    # 7. Delete test faculty assignments and test faculty profiles
    official_fac_ids = ['FAC01', 'FAC02', 'FAC03', 'FAC04', 'FAC05', 'FAC06', 'FAC07', 'FAC08', 'PRIN001', 'HOD_CSE01', 'HOD_MATHU']
    ph_fac = ",".join("?" for _ in official_fac_ids)
    c.execute(f"SELECT id, user_id FROM faculty WHERE employee_id NOT IN ({ph_fac})", official_fac_ids)
    test_faculty_rows = c.fetchall()
    test_faculty_ids = [r[0] for r in test_faculty_rows]
    test_fac_user_ids = [r[1] for r in test_faculty_rows if r[1] is not None]
    
    if test_faculty_ids:
        ph_tf = ",".join("?" for _ in test_faculty_ids)
        c.execute(f"DELETE FROM faculty_assignments WHERE faculty_id IN ({ph_tf})", test_faculty_ids)
        c.execute(f"DELETE FROM faculty WHERE id IN ({ph_tf})", test_faculty_ids)
        print(f"Deleted {len(test_faculty_ids)} test faculty profiles.")

    # Also delete test user test_bulk_user2 or users with role STUDENT not in official students
    c.execute("SELECT u.id FROM users u LEFT JOIN students s ON u.id = s.user_id WHERE u.role = 'STUDENT' AND s.id IS NULL")
    orphan_student_users = [r[0] for r in c.fetchall()]
    all_test_user_ids = list(set(all_test_user_ids + test_fac_user_ids + orphan_student_users))

    # Protect official administrative & faculty user accounts from accidental deletion
    official_usernames = [
        'admin', 'principal', 'hod_cse', 'mathu',
        'fac01', 'fac02', 'fac03', 'fac04', 'fac05', 'fac06', 'fac07', 'fac08'
    ]
    ph_un = ",".join("?" for _ in official_usernames)
    c.execute(f"SELECT id FROM users WHERE username IN ({ph_un})", official_usernames)
    protected_user_ids = set(r[0] for r in c.fetchall())
    all_test_user_ids = [uid for uid in all_test_user_ids if uid not in protected_user_ids]

    # 8. Delete test subjects
    c.execute("DELETE FROM subjects WHERE code IN ('CS-101', 'CS-102')")
    print(f"Deleted {c.rowcount} test subjects CS-101, CS-102.")

    # 9. Delete test students
    if test_student_ids:
        placeholders = ",".join("?" for _ in test_student_ids)
        c.execute(f"DELETE FROM face_embeddings WHERE student_id IN ({placeholders})", test_student_ids)
        c.execute(f"DELETE FROM students WHERE id IN ({placeholders})", test_student_ids)
        print(f"Deleted {c.rowcount} test students.")

    # 10. Delete test users
    if all_test_user_ids:
        placeholders = ",".join("?" for _ in all_test_user_ids)
        for tbl in ["device_tokens", "notification_logs", "user_notifications", "audit_logs"]:
            try:
                c.execute(f"DELETE FROM {tbl} WHERE user_id IN ({placeholders})", all_test_user_ids)
                print(f"Cleaned {c.rowcount} from {tbl}")
            except Exception as e:
                pass
        c.execute(f"DELETE FROM users WHERE id IN ({placeholders})", all_test_user_ids)
        print(f"Deleted {c.rowcount} test users.")

    # 11. Delete test class sections
    if test_class_ids:
        placeholders = ",".join("?" for _ in test_class_ids)
        c.execute(f"DELETE FROM class_sections WHERE id IN ({placeholders})", test_class_ids)
        print(f"Deleted {c.rowcount} test class sections.")

    # 12. Clean orphaned test tickets, messages, substitutions, approvals
    c.execute("DELETE FROM ticket_messages WHERE ticket_id NOT IN (SELECT id FROM support_tickets)")
    c.execute("DELETE FROM ticket_messages WHERE sender_user_id NOT IN (SELECT id FROM users)")
    print(f"Deleted {c.rowcount} orphaned ticket messages.")
    c.execute("DELETE FROM support_tickets WHERE created_by_user_id NOT IN (SELECT id FROM users)")
    print(f"Deleted {c.rowcount} orphaned support tickets.")
    c.execute("DELETE FROM faculty_substitutions WHERE created_by_user_id NOT IN (SELECT id FROM users)")
    print(f"Deleted {c.rowcount} orphaned faculty substitutions.")
    c.execute("DELETE FROM principal_approval_requests WHERE submitted_by_user_id NOT IN (SELECT id FROM users)")
    print(f"Deleted {c.rowcount} orphaned principal approval requests.")

    conn.commit()

    # Verify final state
    c.execute("SELECT count(*) FROM students")
    tot_st = c.fetchone()[0]
    c.execute("SELECT count(*) FROM students WHERE class_id = 4")
    c1_st = c.fetchone()[0]
    c.execute("SELECT count(*) FROM students WHERE class_id = 5")
    c2_st = c.fetchone()[0]
    c.execute("SELECT count(*) FROM class_sections")
    tot_cls = c.fetchone()[0]
    c.execute("SELECT count(*) FROM periods")
    tot_p = c.fetchone()[0]
    c.execute("SELECT count(*) FROM timetable_entries")
    tot_tt = c.fetchone()[0]

    print("\n--- POST-CLEANUP VERIFICATION ---")
    print(f"Total students: {tot_st} (Expected: 119)")
    print(f"Class 1 students: {c1_st} (Expected: 64)")
    print(f"Class 2 students: {c2_st} (Expected: 55)")
    print(f"Total class sections: {tot_cls} (Expected: 2)")
    print(f"Total periods: {tot_p} (Expected: 7)")
    print(f"Total timetable entries: {tot_tt} (Expected: 84)")
    conn.close()

if __name__ == "__main__":
    clean()

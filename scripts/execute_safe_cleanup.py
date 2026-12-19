import os
import sys
import sqlite3
import shutil
from datetime import datetime

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

DB_PATH = "attendance_system.db"
BACKUP_DIR = "backups"
BACKUP_PATH = os.path.join(BACKUP_DIR, "attendance_system_backup_before_cleanup_20261024_103700.db")

def main():
    print("=================================================================")
    print("      go-On Attendance System - Safe Data Cleanup Execution      ")
    print("=================================================================\n")

    os.makedirs(BACKUP_DIR, exist_ok=True)

    # STEP 1: Take verified backup
    print(f"[1/6] Creating verified SQLite snapshot backup at:\n      {BACKUP_PATH}...")
    source_con = sqlite3.connect(DB_PATH)
    backup_con = sqlite3.connect(BACKUP_PATH)
    with backup_con:
        source_con.backup(backup_con)
    backup_con.close()
    source_con.close()
    backup_size = os.path.getsize(BACKUP_PATH)
    print(f"      [SUCCESS] Snapshot created successfully ({backup_size / (1024*1024):.2f} MB).\n")

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    # Capture BEFORE counts
    before_counts = {
        "students": cur.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "faculty": cur.execute("SELECT COUNT(*) FROM faculty").fetchone()[0],
        "users": cur.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "classes": cur.execute("SELECT COUNT(*) FROM class_sections").fetchone()[0],
        "sessions": cur.execute("SELECT COUNT(*) FROM class_sessions").fetchone()[0],
        "attendance": cur.execute("SELECT COUNT(*) FROM attendance_records").fetchone()[0]
    }
    print("[2/6] Baseline Counts BEFORE Cleanup:")
    for k, v in before_counts.items():
        print(f"      - {k.capitalize()}: {v}")
    print()

    # Verify real data exists prior to touching anything
    real_c1 = cur.execute("SELECT COUNT(*) FROM students WHERE id <= 64").fetchone()[0]
    real_c2 = cur.execute("SELECT COUNT(*) FROM students WHERE id BETWEEN 65 AND 119").fetchone()[0]
    assert real_c1 == 64, f"Integrity check failed: Expected 64 Class 1 students, found {real_c1}"
    assert real_c2 == 55, f"Integrity check failed: Expected 55 Class 2 students, found {real_c2}"

    try:
        cur.execute("BEGIN TRANSACTION")

        # STEP 2: Remove 47 spurious test sessions for TT 194 on 2026-10-23
        print("[3/6] Cleaning up 47 spurious test sessions for Monday Period 1 (TT 194) on 2026-10-23...")
        tt194_sessions = [r[0] for r in cur.execute("SELECT id FROM class_sessions WHERE timetable_entry_id = 194 AND date = '2026-10-23'").fetchall()]
        if tt194_sessions:
            ph = ",".join("?" for _ in tt194_sessions)
            del_ar_tt = cur.execute(f"DELETE FROM attendance_records WHERE session_id IN ({ph})", tt194_sessions).rowcount
            del_sess = cur.execute(f"DELETE FROM class_sessions WHERE id IN ({ph})", tt194_sessions).rowcount
            print(f"      - Deleted {del_ar_tt} test attendance record(s) in TT 194 sessions")
            print(f"      - Deleted {del_sess} spurious test session(s)")
        else:
            print("      - No TT 194 test sessions found")

        # STEP 3: Remove 29 test students (IDs >= 120) and their child records
        print("\n[4/6] Cleaning up 29 test student records (IDs 120-148)...")
        test_students = cur.execute("SELECT id, user_id FROM students WHERE id >= 120").fetchall()
        test_stu_ids = [s[0] for s in test_students]
        test_user_ids = [s[1] for s in test_students if s[1]]

        if test_stu_ids:
            ph_stu = ",".join("?" for _ in test_stu_ids)
            del_att = cur.execute(f"DELETE FROM attendance_records WHERE student_id IN ({ph_stu})", test_stu_ids).rowcount
            del_face = cur.execute(f"DELETE FROM face_embeddings WHERE student_id IN ({ph_stu})", test_stu_ids).rowcount
            del_stu = cur.execute(f"DELETE FROM students WHERE id IN ({ph_stu})", test_stu_ids).rowcount
            print(f"      - Deleted {del_att} test student attendance record(s)")
            print(f"      - Deleted {del_face} test face embedding(s)")
            print(f"      - Deleted {del_stu} test student record(s)")

        # STEP 4: Remove test faculty and test class section
        print("\n[5/6] Cleaning up test faculty, test class sections, and test user accounts...")
        # Test faculty
        test_faculty = cur.execute("SELECT id, user_id FROM faculty WHERE employee_id LIKE 'EMP-export_%'").fetchall()
        for f in test_faculty:
            cur.execute("DELETE FROM faculty_assignments WHERE faculty_id = ?", (f[0],))
            cur.execute("DELETE FROM faculty WHERE id = ?", (f[0],))
            if f[1]:
                test_user_ids.append(f[1])
            print(f"      - Deleted test faculty account ID {f[0]}")

        # Test class section 6 (CSE-Test-A)
        del_class = cur.execute("DELETE FROM class_sections WHERE id = 6 OR name = 'CSE-Test-A'").rowcount
        print(f"      - Deleted {del_class} test class section(s)")

        # Test users: audit_admin_*, audit_fac_*, audit_pwd_*, plus collected test user IDs
        audit_users = [r[0] for r in cur.execute("SELECT id FROM users WHERE username LIKE 'audit_admin_%' OR username LIKE 'audit_fac_%' OR username LIKE 'audit_pwd_%'").fetchall()]
        all_test_user_ids = list(set(test_user_ids + audit_users))

        if all_test_user_ids:
            ph_usr = ",".join("?" for _ in all_test_user_ids)
            cur.execute(f"DELETE FROM notification_logs WHERE user_id IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"DELETE FROM device_tokens WHERE user_id IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"UPDATE password_change_windows SET created_by = NULL WHERE created_by IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"UPDATE class_sessions SET last_modified_by_user_id = NULL WHERE last_modified_by_user_id IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"UPDATE attendance_records SET last_modified_by_user_id = NULL WHERE last_modified_by_user_id IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"UPDATE attendance_records SET marked_by_user_id = NULL WHERE marked_by_user_id IN ({ph_usr})", all_test_user_ids)
            cur.execute(f"UPDATE audit_logs SET user_id = NULL WHERE user_id IN ({ph_usr})", all_test_user_ids)
            del_usr = cur.execute(f"DELETE FROM users WHERE id IN ({ph_usr})", all_test_user_ids).rowcount
            print(f"      - Deleted {del_usr} test user account(s)")

        con.commit()
        print("\n      [TRANSACTION COMMITTED SUCCESSFULLY]")

    except Exception as e:
        con.rollback()
        print(f"\n[FATAL ERROR] Cleanup failed, rolled back changes: {e}")
        con.close()
        sys.exit(1)

    # STEP 5: Verification of AFTER counts and integrity
    print("\n[6/6] Verifying Target Integrity AFTER Cleanup:")
    after_counts = {
        "students": cur.execute("SELECT COUNT(*) FROM students").fetchone()[0],
        "faculty": cur.execute("SELECT COUNT(*) FROM faculty").fetchone()[0],
        "users": cur.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "classes": cur.execute("SELECT COUNT(*) FROM class_sections").fetchone()[0],
        "sessions": cur.execute("SELECT COUNT(*) FROM class_sessions").fetchone()[0],
        "attendance": cur.execute("SELECT COUNT(*) FROM attendance_records").fetchone()[0]
    }
    for k, v in after_counts.items():
        delta = v - before_counts[k]
        print(f"      - {k.capitalize()}: {v} (delta: {delta:+d})")

    # Post-cleanup assertions
    c1_count = cur.execute("SELECT COUNT(*) FROM students WHERE class_id = 4").fetchone()[0]
    c2_count = cur.execute("SELECT COUNT(*) FROM students WHERE class_id = 5").fetchone()[0]
    total_stu = cur.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    total_fac = cur.execute("SELECT COUNT(*) FROM faculty").fetchone()[0]
    total_cls = cur.execute("SELECT COUNT(*) FROM class_sections").fetchone()[0]

    print("\n=== FINAL RECONCILIATION AUDIT ===")
    print(f"Class 1 (II Year CSE Cyber Security - Class 1): {c1_count} students (Expected: 64)")
    print(f"Class 2 (III Year CSE Cyber Security - Class 2): {c2_count} students (Expected: 55)")
    print(f"Total Institutional Students: {total_stu} (Expected: 119)")
    print(f"Official Faculty Members: {total_fac} (Expected: 11)")
    print(f"Active Class Sections: {total_cls} (Expected: 2)")

    assert c1_count == 64, f"Mismatch: Class 1 has {c1_count}, expected 64"
    assert c2_count == 55, f"Mismatch: Class 2 has {c2_count}, expected 55"
    assert total_stu == 119, f"Mismatch: Total students is {total_stu}, expected 119"
    assert total_fac == 11, f"Mismatch: Total faculty is {total_fac}, expected 11"
    assert total_cls == 2, f"Mismatch: Total classes is {total_cls}, expected 2"

    print("\n>>> ALL POST-CLEANUP ASSERTIONS PASSED WITH 100% ACCURACY! <<<")
    con.close()

if __name__ == '__main__':
    main()

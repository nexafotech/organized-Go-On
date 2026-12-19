from sqlalchemy import text
from app.core.database import SessionLocal

db = SessionLocal()
try:
    print("=== ORPHANED USER REFERENCES CHECK ===")
    user_fk_tables = [
        ("support_tickets", "created_by_user_id"),
        ("ticket_messages", "sender_user_id"),
        ("principal_approval_requests", "submitted_by_user_id"),
        ("principal_approval_requests", "reviewed_by_user_id"),
        ("college_announcements", "created_by_user_id"),
        ("admin_support_sessions", "admin_user_id"),
        ("admin_support_sessions", "target_user_id"),
        ("audit_logs", "user_id"),
        ("device_tokens", "user_id"),
        ("notification_logs", "user_id"),
        ("password_change_windows", "created_by"),
        ("faculty", "user_id"),
        ("students", "user_id"),
    ]

    for table, col in user_fk_tables:
        query = f"""
            SELECT COUNT(*), COUNT(DISTINCT t.{col}) 
            FROM {table} t 
            LEFT JOIN users u ON u.id = t.{col} 
            WHERE t.{col} IS NOT NULL AND u.id IS NULL
        """
        try:
            res = db.execute(text(query)).fetchone()
            if res[0] > 0:
                orphaned_ids = db.execute(text(f"""
                    SELECT DISTINCT t.{col} 
                    FROM {table} t 
                    LEFT JOIN users u ON u.id = t.{col} 
                    WHERE t.{col} IS NOT NULL AND u.id IS NULL
                """)).fetchall()
                print(f"Table '{table}', column '{col}': {res[0]} orphaned rows pointing to {res[1]} missing user IDs: {[r[0] for r in orphaned_ids]}")
            else:
                print(f"Table '{table}', column '{col}': 0 orphaned references (clean)")
        except Exception as e:
            print(f"Error checking {table}.{col}: {e}")

    print("\n=== ORPHANED FACULTY REFERENCES CHECK ===")
    fac_fk_tables = [
        ("faculty_assignments", "faculty_id"),
        ("class_sections", "class_advisor_id"),
        ("class_sessions", "faculty_id"),
        ("faculty_substitutions", "original_faculty_id"),
        ("faculty_substitutions", "substitute_faculty_id"),
    ]
    for table, col in fac_fk_tables:
        query = f"""
            SELECT COUNT(*), COUNT(DISTINCT t.{col}) 
            FROM {table} t 
            LEFT JOIN faculty f ON f.id = t.{col} 
            WHERE t.{col} IS NOT NULL AND f.id IS NULL
        """
        try:
            res = db.execute(text(query)).fetchone()
            if res[0] > 0:
                orphaned_ids = db.execute(text(f"""
                    SELECT DISTINCT t.{col} 
                    FROM {table} t 
                    LEFT JOIN faculty f ON f.id = t.{col} 
                    WHERE t.{col} IS NOT NULL AND f.id IS NULL
                """)).fetchall()
                print(f"Table '{table}', column '{col}': {res[0]} orphaned rows pointing to {res[1]} missing faculty IDs: {[r[0] for r in orphaned_ids]}")
            else:
                print(f"Table '{table}', column '{col}': 0 orphaned references (clean)")
        except Exception as e:
            print(f"Error checking {table}.{col}: {e}")

    print("\n=== ORPHANED STUDENT REFERENCES CHECK ===")
    stu_fk_tables = [
        ("attendance_records", "student_id"),
        ("face_embeddings", "student_id"),
    ]
    for table, col in stu_fk_tables:
        query = f"""
            SELECT COUNT(*), COUNT(DISTINCT t.{col}) 
            FROM {table} t 
            LEFT JOIN students s ON s.id = t.{col} 
            WHERE t.{col} IS NOT NULL AND s.id IS NULL
        """
        try:
            res = db.execute(text(query)).fetchone()
            if res[0] > 0:
                print(f"Table '{table}', column '{col}': {res[0]} orphaned rows pointing to missing student IDs")
            else:
                print(f"Table '{table}', column '{col}': 0 orphaned references (clean)")
        except Exception as e:
            print(f"Error checking {table}.{col}: {e}")

finally:
    db.close()

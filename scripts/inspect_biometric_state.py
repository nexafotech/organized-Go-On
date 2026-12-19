import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()

print("--- RECENT BIOMETRIC AUDIT LOGS ---")
c.execute("SELECT id, user_id, action, target, details, timestamp FROM audit_logs WHERE action LIKE '%BIO%' OR action LIKE '%FACE%' OR details LIKE '%biometric%' OR details LIKE '%template%' ORDER BY id DESC LIMIT 20")
rows = c.fetchall()
for row in rows:
    print(row)

print("\n--- STUDENTS WITH EMBEDDINGS ---")
c.execute("""
    SELECT s.id, s.roll_number, s.full_name, count(fe.id) as embs, 
           GROUP_CONCAT(DISTINCT fe.model_name) as models
    FROM students s
    LEFT JOIN face_embeddings fe ON s.id = fe.student_id
    GROUP BY s.id
    HAVING count(fe.id) > 0
""")
for row in c.fetchall():
    print(row)

print("\n--- STUDENTS WITH ZERO EMBEDDINGS BUT USER EXISTS ---")
c.execute("""
    SELECT s.id, s.roll_number, s.full_name, u.username
    FROM students s
    JOIN users u ON s.user_id = u.id
    LEFT JOIN face_embeddings fe ON s.id = fe.student_id
    WHERE fe.id IS NULL
    LIMIT 20
""")
for row in c.fetchall():
    print(row)

import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("""
    SELECT id, user_id, action, target, details, timestamp 
    FROM audit_logs 
    WHERE target LIKE '%721025149001%' OR details LIKE '%721025149001%' 
    ORDER BY id DESC LIMIT 15
""")
for r in c.fetchall():
    print(r)

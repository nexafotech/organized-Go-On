import sqlite3
conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()
cur.execute("SELECT id, username, role, full_name FROM users LIMIT 10")
for r in cur.fetchall():
    print(r)

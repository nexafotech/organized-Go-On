import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("PRAGMA table_info(users)")
cols = [r[1] for r in c.fetchall()]
print("Cols:", cols)
c.execute("SELECT id, username, role, is_active FROM users WHERE role LIKE '%hod%' OR role LIKE '%prin%'")
print("Users:", c.fetchall())


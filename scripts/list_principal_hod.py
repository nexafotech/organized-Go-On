import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, username, email, role, is_active FROM users WHERE role IN ('PRINCIPAL', 'HOD');")
rows = c.fetchall()
print("Principal and HOD users:")
for r in rows:
    print(r)
conn.close()

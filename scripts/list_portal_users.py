import sqlite3

con = sqlite3.connect("attendance_system.db")
cur = con.cursor()
users = cur.execute("SELECT username, role FROM users WHERE role IN ('HOD', 'PRINCIPAL', 'ADMIN', 'STUDENT') LIMIT 15").fetchall()
for u in users:
    print(u)

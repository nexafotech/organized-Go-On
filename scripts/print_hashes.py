import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, username, hashed_password FROM users WHERE username IN ('principal', 'hod_cse', 'mathu', 'admin');")
for r in c.fetchall():
    print(r[0], r[1], r[2][:30])
conn.close()

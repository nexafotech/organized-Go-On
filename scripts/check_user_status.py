import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, username, failed_login_attempts, locked_until, force_password_change, password_changed_at, is_active FROM users WHERE username IN ('principal', 'hod_cse', 'mathu');")
for r in c.fetchall():
    print(r)
conn.close()

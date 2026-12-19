import sqlite3

for db in ['attendance_system_backup_pre_quarantine.db']:
    conn = sqlite3.connect(db)
    c = conn.cursor()
    c.execute("SELECT id, username, hashed_password FROM users WHERE username IN ('principal', 'hod_cse', 'mathu');")
    for r in c.fetchall():
        print(db, r[0], r[1], r[2][:30])
    conn.close()

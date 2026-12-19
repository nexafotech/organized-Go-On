import sqlite3
from app.core.security import verify_password, get_password_hash

conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()
cur.execute("SELECT hashed_password FROM users WHERE username = 'admin'")
row = cur.fetchone()
hp = row[0]
for p in ['Admin@123', 'admin', 'admin123', 'Admin123', 'AdminPass123!', 'GoOn@2026', 'admin@123', 'Password@123']:
    if verify_password(p, hp):
        print('Admin password is:', p)
        break
else:
    print('Password not found in list, resetting to Admin@123')
    new_h = get_password_hash('Admin@123')
    cur.execute("UPDATE users SET hashed_password = ? WHERE username = 'admin'", (new_h,))
    conn.commit()
    print('Reset admin password to Admin@123')

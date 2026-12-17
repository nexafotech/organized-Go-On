import sys, os
sys.path.insert(0, os.path.abspath('.'))
from app.core.security import verify_password
import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, username, hashed_password FROM users WHERE username IN ('principal', 'hod_cse', 'mathu');")
for uid, uname, hpass in c.fetchall():
    print(f"Testing {uname}:")
    for p in ['PrinSecurePass123!', 'HodSecurePass123!', 'HodPass12345!']:
        if verify_password(p, hpass):
            print(f"  FOUND: {p}")
            break
conn.close()

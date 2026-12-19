import sys; sys.path.insert(0, '.')
import sqlite3
from app.core.security import get_password_hash, verify_password
conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()
cur.execute("SELECT hashed_password FROM users WHERE username = '721025149007'")
hp = cur.fetchone()[0]
print('verify Student@123:', verify_password('Student@123', hp))
if not verify_password('Student@123', hp):
    print('Resetting 721025149007 password to Student@123')
    cur.execute("UPDATE users SET hashed_password = ? WHERE username = '721025149007'", (get_password_hash('Student@123'),))
    conn.commit()
    print('Reset done!')

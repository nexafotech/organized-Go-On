import sys, os
sys.path.insert(0, os.path.abspath('.'))
from app.core.security import get_password_hash
import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("UPDATE users SET hashed_password = ? WHERE username = 'principal';", (get_password_hash('PrincipalPass123!'),))
c.execute("UPDATE users SET hashed_password = ? WHERE username = 'hod_cse';", (get_password_hash('HodPass123!'),))
c.execute("UPDATE users SET hashed_password = ? WHERE username = 'mathu';", (get_password_hash('HodPass123!'),))
conn.commit()
print("Passwords updated successfully for principal, hod_cse, and mathu.")
conn.close()

import sys
import os
sys.path.insert(0, os.path.abspath('.'))

import sqlite3
from app.core.security import verify_password, get_password_hash

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, username, hashed_password, role, is_active FROM users WHERE role IN ('PRINCIPAL', 'HOD');")
rows = c.fetchall()
print("Found users:")
for r in rows:
    uid, uname, hpass, role, is_active = r
    print(f"User: {uname} (id {uid}, role {role}, active {is_active})")
    for test_pass in ["PrincipalPass123!", "HodPass123!", "FacultyPass123!", "AdminPass123!", "Password123!", "TestPass123!", "password"]:
        if verify_password(test_pass, hpass):
            print(f"  --> MATCHED PASSWORD: {test_pass}")
            break
conn.close()

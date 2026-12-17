import sqlite3
conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()
cur.execute("SELECT id, username, role, is_active FROM users WHERE username = '721025149007'")
print('User:', cur.fetchall())
cur.execute("SELECT id, roll_number, full_name, class_id FROM students WHERE roll_number = '721025149007'")
print('Student:', cur.fetchall())

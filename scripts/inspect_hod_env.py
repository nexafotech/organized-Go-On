import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id, name FROM class_sections")
print("Classes:", c.fetchall())

c.execute("""
    SELECT u.id, s.id, s.roll_number, s.full_name, s.class_id 
    FROM users u 
    JOIN students s ON s.user_id = u.id 
    WHERE u.id = 57
""")
print("User 57 student:", c.fetchall())

c.execute("""
    SELECT id, full_name, employee_id, department, user_id 
    FROM faculty 
    WHERE department = 'CSE Cyber Security'
""")
print("Faculty in CSE Cyber Security:", c.fetchall())

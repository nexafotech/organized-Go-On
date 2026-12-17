import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("""
    SELECT te.id, te.day_of_week, p.id, p.name, p.start_time, p.end_time, 
           s.id, s.name, f.id, f.full_name, fa.class_id
    FROM timetable_entries te
    JOIN faculty_assignments fa ON te.assignment_id = fa.id
    JOIN periods p ON te.period_id = p.id
    JOIN subjects s ON fa.subject_id = s.id
    JOIN faculty f ON fa.faculty_id = f.id
    WHERE fa.class_id = 4 AND lower(te.day_of_week) = 'monday'
    ORDER BY p.start_time
""")
print("Class 4 Monday Timetable:")
for r in c.fetchall():
    print(r)

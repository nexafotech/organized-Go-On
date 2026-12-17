import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()

c.execute("SELECT count(*) FROM notification_logs WHERE title IS NULL OR title = '' OR title = 'Go-On'")
print('Empty or Go-On titles in DB:', c.fetchone()[0])

c.execute("SELECT count(*) FROM notification_logs WHERE body IS NULL OR body = ''")
print('Empty bodies in DB:', c.fetchone()[0])

c.execute("SELECT count(*) FROM notification_logs")
print('Total notification logs in DB:', c.fetchone()[0])

c.execute("SELECT notification_type, count(*) FROM notification_logs GROUP BY notification_type")
print('By type:')
for row in c.fetchall():
    print(f"  {row[0]}: {row[1]}")

import sqlite3

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in c.fetchall()]
print(f"Total tables: {len(tables)}")
for t in sorted(tables):
    if any(k in t.lower() for k in ['notif', 'device', 'push', 'token', 'fcm', 'sub']):
        print("  Found matching table:", t)
conn.close()

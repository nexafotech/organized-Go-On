import sqlite3

conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
for t in tables:
    cur.execute(f"SELECT count(*) FROM {t}")
    print(f"{t:30}: {cur.fetchone()[0]} rows")
conn.close()

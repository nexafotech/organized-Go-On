import sqlite3

conn = sqlite3.connect("attendance_system.db")
c = conn.cursor()
c.execute("SELECT name FROM sqlite_master WHERE type='table' AND (name LIKE '%update%' OR name LIKE '%release%')")
tables = c.fetchall()
print("Matching tables:", tables)

for (t,) in tables:
    print(f"\n=== Table: {t} ===")
    c.execute(f"PRAGMA table_info({t})")
    cols = [r[1] for r in c.fetchall()]
    print("Columns:", cols)
    c.execute(f"SELECT * FROM {t} ORDER BY rowid DESC LIMIT 3")
    rows = c.fetchall()
    for row in rows:
        print(" ", dict(zip(cols, row)))

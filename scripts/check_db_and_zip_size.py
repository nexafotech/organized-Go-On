import sqlite3
import os
import zipfile

def inspect():
    db_path = "attendance_system.db"
    size_mb = os.path.getsize(db_path) / (1024 * 1024)
    print(f"Database file size: {size_mb:.2f} MB")

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [t[0] for t in c.fetchall() if not t[0].startswith("sqlite")]
    print(f"Total tables: {len(tables)}")
    for t in tables:
        count = c.execute(f"SELECT count(*) FROM [{t}]").fetchone()[0]
        print(f"  {t}: {count} rows")
    conn.close()

if __name__ == "__main__":
    inspect()

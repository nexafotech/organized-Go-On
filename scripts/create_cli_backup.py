import sqlite3
import os
import json

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src_db = os.path.join(REPO_ROOT, 'attendance_system.db')
dst_db = os.path.join(REPO_ROOT, 'backups', 'attendance_system_backup_cli_20261113.db')
if os.path.exists(dst_db):
    os.remove(dst_db)

con = sqlite3.connect(src_db)
con.execute(f"VACUUM INTO '{dst_db.replace(chr(92), '/')}'")
con.close()

con2 = sqlite3.connect(dst_db)
cur = con2.cursor()
tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"Tables in database ({len(tables)}):", tables)

counts = {}
for t in ['users', 'students', 'attendance_records', 'attendance_sessions', 'timetable_slots', 'departments']:
    if t in tables:
        counts[t] = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
con2.close()

print(f"Backup created successfully: {dst_db} ({os.path.getsize(dst_db)/(1024*1024):.2f} MB)")
for k, v in counts.items():
    print(f"  {k}: {v}")

meta = {
    "project_id": "80167000000041010",
    "org_id": "60091639007",
    "production_appsail_url": "https://goonapi.catalystappsail.in",
    "development_appsail_url": "https://goonapp.development.catalystappsail.in",
    "backup_timestamp": "2026-11-13T11:09:00+05:30",
    "records": counts
}
with open(os.path.join(REPO_ROOT, 'backups', 'catalyst_env_config_backup_20261113.json'), 'w') as f:
    json.dump(meta, f, indent=2)
print("Environment configuration metadata backup created.")

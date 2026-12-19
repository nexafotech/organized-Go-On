import sqlite3
import os
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "attendance_system.db")
BACKUP_PATH = os.path.join(BASE_DIR, "backups", "attendance_system_pre_compact.db")

print(f"Creating backup at {BACKUP_PATH}...")
os.makedirs(os.path.dirname(BACKUP_PATH), exist_ok=True)
shutil.copy2(DB_PATH, BACKUP_PATH)

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 1. Prune notification_logs to last 1000
cur.execute("SELECT count(*) FROM notification_logs")
before_notif = cur.fetchone()[0]
cur.execute("DELETE FROM notification_logs WHERE id NOT IN (SELECT id FROM notification_logs ORDER BY id DESC LIMIT 1000)")
conn.commit()
cur.execute("SELECT count(*) FROM notification_logs")
after_notif = cur.fetchone()[0]
print(f"Notification logs: {before_notif} -> {after_notif}")

# 2. Prune audit_logs to last 1000
cur.execute("SELECT count(*) FROM audit_logs")
before_audit = cur.fetchone()[0]
cur.execute("DELETE FROM audit_logs WHERE id NOT IN (SELECT id FROM audit_logs ORDER BY id DESC LIMIT 1000)")
conn.commit()
cur.execute("SELECT count(*) FROM audit_logs")
after_audit = cur.fetchone()[0]
print(f"Audit logs: {before_audit} -> {after_audit}")

# 3. Ensure release 19 (v2.2.4) is active and marked mandatory
cur.execute("""
    UPDATE app_releases 
    SET is_active = 0 
    WHERE id != 19
""")
cur.execute("""
    UPDATE app_releases 
    SET is_active = 1, is_mandatory = 1, min_supported_version_code = 24
    WHERE id = 19
""")
conn.commit()

# Verify active release
cur.execute("SELECT id, version_name, version_code, is_active, is_mandatory FROM app_releases WHERE is_active = 1")
print("Active release in DB:", cur.fetchall())

# 4. VACUUM
print("Vacuuming database...")
cur.execute("VACUUM")
conn.close()

# 5. Re-generate vacuumed DB in backups
vac_path = os.path.join(BASE_DIR, "backups", "attendance_system_vacuumed.db")
if os.path.exists(vac_path):
    os.remove(vac_path)

conn = sqlite3.connect(DB_PATH)
conn.execute(f"VACUUM INTO '{vac_path}'")
conn.close()

sz_main = os.path.getsize(DB_PATH) / (1024*1024)
sz_vac = os.path.getsize(vac_path) / (1024*1024)
print(f"Successfully compacted! Main DB: {sz_main:.2f} MB, Vacuumed DB: {sz_vac:.2f} MB")

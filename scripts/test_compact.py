import sqlite3
import os
import shutil

src = "attendance_system.db"
test_db = "backups/test_compact.db"
shutil.copy2(src, test_db)

conn = sqlite3.connect(test_db)
cur = conn.cursor()

# Check notification_logs count
cur.execute("SELECT count(*) FROM notification_logs")
print("Initial notification logs:", cur.fetchone()[0])

# Keep only the last 1000 notification logs
cur.execute("DELETE FROM notification_logs WHERE id NOT IN (SELECT id FROM notification_logs ORDER BY id DESC LIMIT 1000)")
conn.commit()

# Also clean old audit logs beyond last 1000
cur.execute("DELETE FROM audit_logs WHERE id NOT IN (SELECT id FROM audit_logs ORDER BY id DESC LIMIT 1000)")
conn.commit()

cur.execute("VACUUM")
conn.close()

orig_sz = os.path.getsize(src) / (1024*1024)
new_sz = os.path.getsize(test_db) / (1024*1024)
print(f"Original size: {orig_sz:.2f} MB -> Compact size: {new_sz:.2f} MB")

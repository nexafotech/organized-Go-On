import csv
import sqlite3
import sys
sys.path.insert(0, '.')
from app.core.security import get_password_hash

conn = sqlite3.connect('attendance_system.db')
cur = conn.cursor()

updated = 0
with open('GO_ON_MASTER_CREDENTIALS_2026.csv', 'r', encoding='utf-8') as f:
    reader = csv.reader(f)
    header = next(reader)
    for row in reader:
        if len(row) >= 9:
            username = row[2].strip()
            password = row[8].strip()
            if username and password:
                hp = get_password_hash(password)
                cur.execute("UPDATE users SET hashed_password = ? WHERE username = ?", (hp, username))
                if cur.rowcount > 0:
                    updated += 1

conn.commit()
print(f"Synchronized {updated} user passwords from CSV to database.")

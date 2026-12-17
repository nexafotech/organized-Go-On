import sqlite3
import os

print("Checking databases in current dir:")
for fname in os.listdir('.'):
    if fname.endswith('.db'):
        print(f"Found DB: {fname}")
        conn = sqlite3.connect(fname)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in c.fetchall()]
        print(f"Tables in {fname}: {tables}")
        for t in ['users', 'user', 'app_updates', 'apk_updates', 'app_releases']:
            if t in tables:
                c.execute(f"PRAGMA table_info({t});")
                cols = [r[1] for r in c.fetchall()]
                print(f"  Columns of {t}: {cols}")
                if 'username' in cols:
                    c.execute(f"SELECT id, username, role, failed_login_attempts, locked_until FROM {t} WHERE username='admin';")
                    print(f"  Admin in {t}: {c.fetchall()}")
                if 'app_releases' in t or 'apk' in t:
                    c.execute(f"SELECT * FROM {t} LIMIT 5;")
                    print(f"  Rows in {t}: {c.fetchall()}")
        conn.close()

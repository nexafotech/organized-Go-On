import sqlite3
import json

conn = sqlite3.connect("attendance_system.db")
c = conn.cursor()

print("--- AUTH SETTINGS ---")
settings = c.execute("SELECT key, value, description FROM system_settings WHERE key LIKE '%auth%' OR key LIKE '%pass%'").fetchall()
for s in settings:
    print(f"{s[0]} = {s[1]} ({s[2]})")

print("\n--- PASSWORD CHANGE WINDOWS ---")
windows = c.execute("SELECT id, name, target_role, start_time, end_time, is_active FROM password_change_windows").fetchall()
for w in windows:
    print(w)

print("\n--- USERS BY ROLE ---")
users_by_role = c.execute("""
    SELECT role, COUNT(*) as total, 
           SUM(is_active) as active,
           SUM(CASE WHEN force_password_change = 1 THEN 1 ELSE 0 END) as forced_change,
           SUM(CASE WHEN locked_until IS NOT NULL THEN 1 ELSE 0 END) as locked
    FROM users 
    GROUP BY role
""").fetchall()
for r in users_by_role:
    print(f"Role: {r[0]:10} | Total: {r[1]:3} | Active: {r[2]:3} | ForceChange: {r[3]:3} | Locked: {r[4]:3}")

conn.close()

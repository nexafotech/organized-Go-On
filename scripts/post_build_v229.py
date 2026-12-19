import os
import hashlib
import sqlite3
import shutil
from datetime import datetime

apk_src = 'mobile/build/app/outputs/flutter-apk/app-release.apk'
if not os.path.exists(apk_src):
    print(f"Error: {apk_src} not found!")
    exit(1)

file_size = os.path.getsize(apk_src)
with open(apk_src, 'rb') as f:
    sha256 = hashlib.sha256(f.read()).hexdigest()

print(f"APK Size: {file_size} bytes ({file_size / (1024*1024):.2f} MB)")
print(f"SHA256: {sha256}")

os.makedirs('data/apk_releases', exist_ok=True)
os.makedirs('dist', exist_ok=True)

dest_versioned = 'data/apk_releases/go-On-v2.2.9-code29.apk'
dest_latest = 'dist/go-On-latest.apk'

shutil.copyfile(apk_src, dest_versioned)
shutil.copyfile(apk_src, dest_latest)
print(f"Copied to {dest_versioned} and {dest_latest}")

# Register in SQLite
try:
    conn = sqlite3.connect('attendance_system.db')
    c = conn.cursor()
    # Deactivate older releases
    c.execute("UPDATE app_releases SET is_active = 0 WHERE platform = 'android'")
    
    release_notes = (
        "Go-On v2.2.9 (Build 29) Production Release:\n"
        "- Removed Server Connected status pill and settings icon for fully automated background connection.\n"
        "- Perfectly aligned 4 Overview KPI summary boxes with structured vertical baselines.\n"
        "- Attendance Tab: Present Today and Absent Today displayed side-by-side in a single row.\n"
        "- Reports Tab: Excel (.xlsx) and Export PDF action buttons placed side-by-side in a single row.\n"
        "- Profile Menu: Removed Activity Audit Trail option completely.\n"
        "- Principal AppBar: Expanded toolbar height, unclipped Dr. K. S. Ramanathan subtitle, polished avatar alignment, and crisp non-overlapping notification badge."
    )
    
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("""
        INSERT INTO app_releases (
            platform, package_name, version_name, version_code,
            min_supported_version_code, min_sdk_version, target_sdk_version,
            release_notes, is_mandatory, is_active, file_path, file_name,
            file_size_bytes, sha256_checksum, download_count, published_at,
            created_at, notification_status, notification_devices_targeted,
            notification_devices_sent, notification_attempts,
            notification_devices_received, notification_devices_opened
        ) VALUES (
            'android', 'com.aifaceattendance.mobile_app', '2.2.9', 29,
            20, 24, 34,
            ?, 0, 1, ?, 'go-On-v2.2.9-code29.apk',
            ?, ?, 0, ?,
            ?, 'ready', 0,
            0, 0,
            0, 0
        )
    """, (release_notes, dest_versioned, file_size, sha256, now_str, now_str))
    conn.commit()
    print("Successfully registered release v2.2.9 (code 29) in SQLite database!")
    conn.close()
except Exception as e:
    print(f"Error registering in DB: {e}")

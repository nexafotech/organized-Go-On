import os
import sqlite3
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IPA_PATH = os.path.join(REPO_ROOT, 'dist', 'go-on-v2.2.2.ipa')

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()
c.execute("SELECT id FROM app_releases WHERE platform = 'ios' AND version_code = 22")
row = c.fetchone()
now = datetime.now(timezone.utc).isoformat()
if row:
    print('iOS release already exists, id:', row[0])
else:
    c.execute("""
        INSERT INTO app_releases (
            platform, package_name, version_name, version_code,
            min_supported_version_code, release_notes, is_mandatory, is_active,
            file_path, file_name, file_size_bytes, sha256_checksum,
            download_count, published_at, created_at, notification_status,
            notification_devices_targeted, notification_devices_sent, notification_attempts,
            notification_devices_received, notification_devices_opened
        ) VALUES (
            'ios', 'com.aifaceattendance.attendanceMarkerMobile', '2.2.2', 22,
            1, 'Go-On v2.2.2 iOS Release with real-time biometric synchronization', 0, 1,
            IPA_PATH, 'go-on-v2.2.2.ipa', 9770594, 'f33a49664824706c51488e9ced2bf619ad1a6fa58b177465ae92f6f11578c8e4',
            0, ?, ?, 'NOT_SENT', 0, 0, 0, 0, 0
        )
    """, (now, now))
    conn.commit()
    print('Inserted iOS release for 2.2.2 (Build 22)')

c.execute("SELECT id, platform, version_name, version_code, file_name, file_size_bytes FROM app_releases WHERE platform = 'ios'")
print('Current iOS releases:', c.fetchall())
conn.close()

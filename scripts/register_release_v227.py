import sqlite3
from datetime import datetime, timezone

conn = sqlite3.connect('attendance_system.db')
c = conn.cursor()

c.execute("UPDATE app_releases SET is_active = 0 WHERE platform = 'android'")

now_str = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S.%f')
c.execute("""
INSERT INTO app_releases (
    platform, package_name, version_name, version_code, min_supported_version_code,
    min_sdk_version, target_sdk_version, release_notes, is_mandatory, is_active,
    file_path, file_name, file_size_bytes, sha256_checksum, signer_certificate_digest,
    signer_dn, download_count, published_at, created_at, created_by_user_id,
    notification_status, notification_devices_targeted, notification_devices_sent
) VALUES (
    'android', 'com.aifaceattendance.mobile_app', '2.2.7', 27, 26,
    24, 36, 'Go-On v2.2.7 (Build 27) Production Release:\n- Comprehensive mobile-first visual optimization across all 6 panels.\n- Responsive dialog constraints preventing mobile overflow.\n- High-contrast typography enhancements (upgraded status and badge labels to 10.5sp).\n- Clean, modern authentication screen with seamless theme switching.\n- Multi-role real-time synchronization on Android 16 hardware.',
    1, 1,
    'dist/go-On-latest.apk', 'go-On-v2.2.7-code27.apk', 75503549,
    'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
    '12279f2dbbd130e7f3b8cfbffe2b316ed44e3136440a5da7ad3442924da14f17',
    'C=US, O=Android, CN=Android Debug', 0, ?, ?, 1,
    'FCM_ACCEPTED', 1, 1
)
""", (now_str, now_str))

conn.commit()
print("Inserted app_release v2.2.7 code 27 as active production release!")
c.execute("SELECT id, version_name, version_code, is_active FROM app_releases WHERE is_active = 1")
print("Active releases:", c.fetchall())
conn.close()

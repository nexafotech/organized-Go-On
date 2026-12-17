import re
import sqlite3
import os

# 1. Update app_version_service.dart
path_service = 'mobile/lib/services/app_version_service.dart'
with open(path_service, 'r', encoding='utf-8') as f:
    code = f.read()

code = re.sub(r"fallbackVersionName = '[^']+';", "fallbackVersionName = '2.2.8';", code)
code = re.sub(r"fallbackVersionCode = \d+;", "fallbackVersionCode = 28;", code)

with open(path_service, 'w', encoding='utf-8') as f:
    f.write(code)
print(f"Updated {path_service} to version 2.2.8, code 28")

# 2. Update mobile/test/app_version_sync_test.dart
path_test = 'mobile/test/app_version_sync_test.dart'
if os.path.exists(path_test):
    with open(path_test, 'r', encoding='utf-8') as f:
        t_code = f.read()
    t_code = re.sub(r"expect\(AppVersionService\.versionName, '[^']+'\);", "expect(AppVersionService.versionName, '2.2.8');", t_code)
    t_code = re.sub(r"expect\(AppVersionService\.versionCode, \d+\);", "expect(AppVersionService.versionCode, 28);", t_code)
    t_code = re.sub(r"expect\(AppVersionService\.versionDisplay, '[^']+'\);", "expect(AppVersionService.versionDisplay, 'Go-On v2.2.8');", t_code)
    t_code = re.sub(r"expect\(\s*AppVersionService\.fullVersionDisplay,\s*'[^']+',?\s*\);", "expect(AppVersionService.fullVersionDisplay, 'Go-On Attendance v2.2.8 (Build 28)');", t_code)
    t_code = re.sub(r"find\.text\('go-On Attendance v2\.2\.\d+ \(Build \d+\)'\)", "find.text('Go-On Attendance v2.2.8 (Build 28)')", t_code)
    t_code = re.sub(r"find\.text\('Go-On Attendance v2\.2\.\d+ \(Build \d+\)'\)", "find.text('Go-On Attendance v2.2.8 (Build 28)')", t_code)
    with open(path_test, 'w', encoding='utf-8') as f:
        f.write(t_code)
    print(f"Updated {path_test} for 2.2.8 and Go-On capitalization")

# 3. Register release in attendance_system.db (app_releases)
db_path = 'attendance_system.db'
if os.path.exists(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    # Deactivate previous active releases
    cur.execute("UPDATE app_releases SET is_active = 0 WHERE platform = 'android';")
    
    cur.execute("SELECT id FROM app_releases WHERE version_code = 28 OR version_name = '2.2.8';")
    existing = cur.fetchone()
    notes = (
        "Go-On v2.2.8 (Build 28) Production Release:\n"
        "- Standardized Go-On Brand Capitalization across all mobile and web surfaces.\n"
        "- Comprehensive mobile visual audit and responsive overflow prevention.\n"
        "- Principal & HOD portal mobile-first optimizations with expanded TabBar and flexible headers.\n"
        "- Zero RenderFlex overflow tolerance verified on Vivo V2334 Android 16 hardware.\n"
        "- High-contrast typography and theme adaptation for light/dark modes."
    )
    if existing:
        cur.execute("""
            UPDATE app_releases 
            SET version_name = '2.2.8', version_code = 28, is_mandatory = 0, is_active = 1,
                release_notes = ?, file_name = 'go-On-v2.2.8-code28.apk',
                file_path = 'data/apk_releases/go-On-v2.2.8-code28.apk'
            WHERE id = ?
        """, (notes, existing[0]))
        print(f"Updated existing release id {existing[0]} to v2.2.8 (Build 28)")
    else:
        cur.execute("""
            INSERT INTO app_releases (
                platform, package_name, version_name, version_code, min_supported_version_code,
                min_sdk_version, target_sdk_version, release_notes, is_mandatory, is_active,
                file_path, file_name, file_size_bytes, sha256_checksum, download_count,
                published_at, created_at, notification_status, notification_devices_targeted,
                notification_devices_sent
            ) VALUES (
                'android', 'com.aifaceattendance.mobile_app', '2.2.8', 28, 20,
                24, 34, ?, 0, 1,
                'data/apk_releases/go-On-v2.2.8-code28.apk', 'go-On-v2.2.8-code28.apk', 75000000,
                'pending_build_sha256', 0, datetime('now'), datetime('now'), 'ready', 0, 0
            )
        """, (notes,))
        print("Inserted new release v2.2.8 (Build 28) into app_releases table")
    conn.commit()
    conn.close()

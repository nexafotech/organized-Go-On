import os
import shutil
import hashlib
import sqlite3
import datetime

APK_SRC = r'mobile\build\app\outputs\flutter-apk\app-release.apk'
DIST_LATEST = r'dist\go-On-latest.apk'
RELEASE_FILE_NAME = 'go-On-v2.2.10-code30.apk'
RELEASE_TARGET = os.path.join(r'data\apk_releases', RELEASE_FILE_NAME)
DB_PATH = 'attendance_system.db'

def main():
    if not os.path.exists(APK_SRC):
        print(f"Error: APK source {APK_SRC} does not exist!")
        return False
    
    os.makedirs('dist', exist_ok=True)
    os.makedirs(r'data\apk_releases', exist_ok=True)

    size = os.path.getsize(APK_SRC)
    size_mb = size / (1024 * 1024)
    print(f"APK Size: {size} bytes ({size_mb:.2f} MB)")

    sha256 = hashlib.sha256()
    with open(APK_SRC, 'rb') as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    checksum = sha256.hexdigest()
    print(f"SHA-256 Checksum: {checksum}")

    shutil.copy2(APK_SRC, DIST_LATEST)
    shutil.copy2(APK_SRC, RELEASE_TARGET)
    print(f"Copied to {DIST_LATEST} and {RELEASE_TARGET}")

    # Register in DB
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    cur.execute('''
        INSERT INTO app_releases (
            platform, package_name, version_name, version_code,
            min_supported_version_code, min_sdk_version, target_sdk_version,
            release_notes, is_mandatory, is_active,
            file_path, file_name, file_size_bytes, sha256_checksum,
            download_count, published_at, created_at, created_by_user_id,
            notification_status, notification_devices_targeted,
            notification_devices_sent
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        'android',
        'com.aifaceattendance.mobile_app',
        '2.2.10',
        30,
        28,
        24,
        34,
        'Complete Portal Alignment Fix: Resolved student card horizontal collision between class section and biometric enrollment badge; streamlined Admin AppBar for small devices with responsive overflow menu; enhanced HOD & Principal metric card layouts; removed legacy profile audit menu item.',
        0,
        1,
        f'data/apk_releases/{RELEASE_FILE_NAME}',
        RELEASE_FILE_NAME,
        size,
        checksum,
        0,
        now_iso,
        now_iso,
        1,
        'ready',
        0,
        0
    ))
    conn.commit()
    conn.close()
    print("Successfully registered release v2.2.10 (code 30) in database app_releases table.")
    return True

if __name__ == '__main__':
    main()

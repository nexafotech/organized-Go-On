import sqlite3

# 1. Update mobile/pubspec.yaml
with open('mobile/pubspec.yaml', 'r', encoding='utf-8') as f:
    pubspec = f.read()
pubspec = pubspec.replace('version: 2.2.8+28', 'version: 2.2.9+29')
with open('mobile/pubspec.yaml', 'w', encoding='utf-8', newline='\n') as f:
    f.write(pubspec)
print('Updated mobile/pubspec.yaml')

# 2. Update mobile/lib/services/app_version_service.dart
with open('mobile/lib/services/app_version_service.dart', 'r', encoding='utf-8') as f:
    avs = f.read()
avs = avs.replace("fallbackVersionName = '2.2.8'", "fallbackVersionName = '2.2.9'")
avs = avs.replace("fallbackVersionCode = 28", "fallbackVersionCode = 29")
with open('mobile/lib/services/app_version_service.dart', 'w', encoding='utf-8', newline='\n') as f:
    f.write(avs)
print('Updated mobile/lib/services/app_version_service.dart')

# 3. Update mobile/test/app_version_sync_test.dart
with open('mobile/test/app_version_sync_test.dart', 'r', encoding='utf-8') as f:
    avt = f.read()
avt = avt.replace('2.2.8', '2.2.9')
avt = avt.replace('(Build 28)', '(Build 29)')
avt = avt.replace('expect(AppVersionService.versionCode, 28);', 'expect(AppVersionService.versionCode, 29);')
with open('mobile/test/app_version_sync_test.dart', 'w', encoding='utf-8', newline='\n') as f:
    f.write(avt)
print('Updated mobile/test/app_version_sync_test.dart')

# 4. Check & update attendance_system.db if table exists
try:
    conn = sqlite3.connect('attendance_system.db')
    c = conn.cursor()
    tables = [row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    print('DB Tables found:', len(tables))
    if 'app_releases' in tables:
        c.execute("INSERT OR REPLACE INTO app_releases (version_name, version_code, release_notes, is_active) VALUES ('2.2.9', 29, 'UI alignment, side-by-side metrics and buttons, and server pill removal', 1)")
        conn.commit()
        print('Updated app_releases table in DB')
    conn.close()
except Exception as e:
    print('DB notice:', e)

print('Version bump to 2.2.9+29 completed successfully!')

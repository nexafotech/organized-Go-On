import sqlite3

# 1. Update mobile/pubspec.yaml
with open('mobile/pubspec.yaml', 'r', encoding='utf-8') as f:
    pubspec = f.read()
pubspec = pubspec.replace('version: 2.2.9+29', 'version: 2.2.10+30')
with open('mobile/pubspec.yaml', 'w', encoding='utf-8', newline='\n') as f:
    f.write(pubspec)
print('Updated mobile/pubspec.yaml')

# 2. Update mobile/lib/services/app_version_service.dart
with open('mobile/lib/services/app_version_service.dart', 'r', encoding='utf-8') as f:
    avs = f.read()
avs = avs.replace("fallbackVersionName = '2.2.9'", "fallbackVersionName = '2.2.10'")
avs = avs.replace("fallbackVersionCode = 29", "fallbackVersionCode = 30")
with open('mobile/lib/services/app_version_service.dart', 'w', encoding='utf-8', newline='\n') as f:
    f.write(avs)
print('Updated mobile/lib/services/app_version_service.dart')

# 3. Update mobile/test/app_version_sync_test.dart
with open('mobile/test/app_version_sync_test.dart', 'r', encoding='utf-8') as f:
    avt = f.read()
avt = avt.replace('2.2.9', '2.2.10')
avt = avt.replace('(Build 29)', '(Build 30)')
avt = avt.replace('expect(AppVersionService.versionCode, 29);', 'expect(AppVersionService.versionCode, 30);')
with open('mobile/test/app_version_sync_test.dart', 'w', encoding='utf-8', newline='\n') as f:
    f.write(avt)
print('Updated mobile/test/app_version_sync_test.dart')

print('Version bump to 2.2.10+30 completed successfully!')

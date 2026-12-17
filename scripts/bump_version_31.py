# Bump version to 2.2.11+31

# 1. pubspec.yaml
with open('mobile/pubspec.yaml', 'r', encoding='utf-8') as f:
    pub = f.read()
pub = pub.replace('version: 2.2.10+30', 'version: 2.2.11+31')
with open('mobile/pubspec.yaml', 'w', encoding='utf-8') as f:
    f.write(pub)

# 2. app_version_service.dart
with open('mobile/lib/services/app_version_service.dart', 'r', encoding='utf-8') as f:
    app_v = f.read()
app_v = app_v.replace("fallbackVersionName = '2.2.10'", "fallbackVersionName = '2.2.11'")
app_v = app_v.replace("fallbackVersionCode = 30", "fallbackVersionCode = 31")
with open('mobile/lib/services/app_version_service.dart', 'w', encoding='utf-8') as f:
    f.write(app_v)

# 3. app_version_sync_test.dart
with open('mobile/test/app_version_sync_test.dart', 'r', encoding='utf-8') as f:
    test_v = f.read()
test_v = test_v.replace("'2.2.10'", "'2.2.11'")
test_v = test_v.replace("30", "31")
with open('mobile/test/app_version_sync_test.dart', 'w', encoding='utf-8') as f:
    f.write(test_v)

print('Bumped version to 2.2.11 (Build 31) across all version files.')

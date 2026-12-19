import os

# 1. Update pubspec.yaml
pubspec_path = "mobile/pubspec.yaml"
with open(pubspec_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("version: 2.2.1+21", "version: 2.2.2+22")
with open(pubspec_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated pubspec.yaml to 2.2.2+22")

# 2. Update app_version_service.dart
ver_service_path = "mobile/lib/services/app_version_service.dart"
with open(ver_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.1';", "fallbackVersionName = '2.2.2';")
text = text.replace("fallbackVersionCode = 21;", "fallbackVersionCode = 22;")
with open(ver_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_version_service.dart to 2.2.2 / 22")

# 3. Update app_update_service.dart
upd_service_path = "mobile/lib/services/app_update_service.dart"
with open(upd_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.1';", "fallbackVersionName = '2.2.2';")
text = text.replace("fallbackVersionCode = 21;", "fallbackVersionCode = 22;")
with open(upd_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_update_service.dart to 2.2.2 / 22")

# 4. Update app/core/config.py
config_path = "app/core/config.py"
with open(config_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace('VERSION: str = "2.2.1"', 'VERSION: str = "2.2.2"')
with open(config_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app/core/config.py to 2.2.2")

# 5. Update mobile/test/app_version_sync_test.dart
test_path = "mobile/test/app_version_sync_test.dart"
with open(test_path, "r", encoding="utf-8") as f:
    text = f.read()
# First update the mock test to jump to 2.2.3 / 23 so the dynamic test still verifies transition
text = text.replace("versionName: '2.2.2',\n        versionCode: 22,", "versionName: '2.2.3',\n        versionCode: 23,")
text = text.replace("versionName: '2.2.2',\r\n        versionCode: 22,", "versionName: '2.2.3',\r\n        versionCode: 23,")
text = text.replace("expect(find.text('Go-On v2.2.2'), findsOneWidget);", "expect(find.text('Go-On v2.2.3'), findsOneWidget);")
text = text.replace("expect(find.text('go-On Attendance v2.2.2 (Build 22)'), findsOneWidget);", "expect(find.text('go-On Attendance v2.2.3 (Build 23)'), findsOneWidget);")

# Now update the baseline 2.2.1 -> 2.2.2 and 21 -> 22
text = text.replace("'2.2.1'", "'2.2.2'")
text = text.replace("v2.2.1", "v2.2.2")
text = text.replace("Build 21", "Build 22")
text = text.replace("expect(AppVersionService.versionCode, 21);", "expect(AppVersionService.versionCode, 22);")

with open(test_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_version_sync_test.dart")

# 6. Update tests/test_admin_app_updates.py and tests/test_apk_distribution_workflow.py
for p in ["tests/test_admin_app_updates.py", "tests/test_apk_distribution_workflow.py"]:
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace('"2.2.1")', '"2.2.1", "2.2.2")')
        t = t.replace('"2.2.1"]', '"2.2.1", "2.2.2"]')
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(t)
        print(f"Updated {p}")

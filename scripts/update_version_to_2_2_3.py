import os

# 1. Update pubspec.yaml
pubspec_path = "mobile/pubspec.yaml"
with open(pubspec_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("version: 2.2.2+22", "version: 2.2.3+23")
with open(pubspec_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated pubspec.yaml to 2.2.3+23")

# 2. Update app_version_service.dart
ver_service_path = "mobile/lib/services/app_version_service.dart"
with open(ver_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.2';", "fallbackVersionName = '2.2.3';")
text = text.replace("fallbackVersionCode = 22;", "fallbackVersionCode = 23;")
with open(ver_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_version_service.dart to 2.2.3 / 23")

# 3. Update app_update_service.dart
upd_service_path = "mobile/lib/services/app_update_service.dart"
with open(upd_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.2';", "fallbackVersionName = '2.2.3';")
text = text.replace("fallbackVersionCode = 22;", "fallbackVersionCode = 23;")
with open(upd_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_update_service.dart to 2.2.3 / 23")

# 4. Update app/core/config.py
config_path = "app/core/config.py"
with open(config_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace('VERSION: str = "2.2.2"', 'VERSION: str = "2.2.3"')
with open(config_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app/core/config.py to 2.2.3")

# 5. Update mobile/test/app_version_sync_test.dart
test_path = "mobile/test/app_version_sync_test.dart"
with open(test_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("'2.2.2'", "'2.2.3'")
text = text.replace("v2.2.2", "v2.2.3")
text = text.replace("Build 22", "Build 23")
text = text.replace("expect(AppVersionService.versionCode, 22);", "expect(AppVersionService.versionCode, 23);")
with open(test_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("Updated app_version_sync_test.dart")

# 6. Update tests/test_admin_app_updates.py and tests/test_apk_distribution_workflow.py if present
for p in ["tests/test_admin_app_updates.py", "tests/test_apk_distribution_workflow.py"]:
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace('"2.2.2")', '"2.2.2", "2.2.3")')
        t = t.replace('"2.2.2"]', '"2.2.2", "2.2.3"]')
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(t)
        print(f"Updated {p}")

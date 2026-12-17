#!/usr/bin/env python3
"""
scripts/update_version_to_2_2_4.py
Bumps application version from v2.2.3 (Build 23) to v2.2.4 (Build 24).
"""
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 1. Update mobile/pubspec.yaml
pubspec_path = os.path.join(ROOT_DIR, "mobile", "pubspec.yaml")
with open(pubspec_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("version: 2.2.3+23", "version: 2.2.4+24")
with open(pubspec_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated mobile/pubspec.yaml to 2.2.4+24")

# 2. Update mobile/lib/services/app_version_service.dart
ver_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_version_service.dart")
with open(ver_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.3';", "fallbackVersionName = '2.2.4';")
text = text.replace("fallbackVersionCode = 23;", "fallbackVersionCode = 24;")
with open(ver_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated mobile/lib/services/app_version_service.dart to 2.2.4 / 24")

# 3. Update mobile/lib/services/app_update_service.dart
upd_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_update_service.dart")
with open(upd_service_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("fallbackVersionName = '2.2.3';", "fallbackVersionName = '2.2.4';")
text = text.replace("fallbackVersionCode = 23;", "fallbackVersionCode = 24;")
with open(upd_service_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated mobile/lib/services/app_update_service.dart to 2.2.4 / 24")

# 4. Update app/core/config.py
config_path = os.path.join(ROOT_DIR, "app", "core", "config.py")
with open(config_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace('VERSION: str = "2.2.3"', 'VERSION: str = "2.2.4"')
with open(config_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated app/core/config.py to 2.2.4")

# 5. Update app/templates/index.html
index_html_path = os.path.join(ROOT_DIR, "app", "templates", "index.html")
if os.path.exists(index_html_path):
    with open(index_html_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("PRODUCTION CLUSTER v2.2.3", "PRODUCTION CLUSTER v2.2.4")
    with open(index_html_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated app/templates/index.html to v2.2.4")

# 6. Update codemagic.yaml
codemagic_path = os.path.join(ROOT_DIR, "codemagic.yaml")
if os.path.exists(codemagic_path):
    with open(codemagic_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("go-on-v2.2.3.ipa", "go-on-v2.2.4.ipa")
    text = text.replace("go-on-v2.2.3", "go-on-v2.2.4")
    with open(codemagic_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated codemagic.yaml to v2.2.4")

# 7. Update mobile/test/app_version_sync_test.dart
test_path = os.path.join(ROOT_DIR, "mobile", "test", "app_version_sync_test.dart")
if os.path.exists(test_path):
    with open(test_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("'2.2.3'", "'2.2.4'")
    text = text.replace("v2.2.3", "v2.2.4")
    text = text.replace("Build 23", "Build 24")
    text = text.replace("expect(AppVersionService.versionCode, 23);", "expect(AppVersionService.versionCode, 24);")
    text = text.replace("versionCode: 23", "versionCode: 24")
    with open(test_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/test/app_version_sync_test.dart")

# 8. Update tests/test_admin_app_updates.py and tests/test_apk_distribution_workflow.py
for p in [os.path.join(ROOT_DIR, "tests", "test_admin_app_updates.py"), os.path.join(ROOT_DIR, "tests", "test_apk_distribution_workflow.py")]:
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace('"2.2.3")', '"2.2.3", "2.2.4")')
        t = t.replace('"2.2.3"]', '"2.2.3", "2.2.4"]')
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(t)
        print(f"[PASS] Updated {os.path.basename(p)}")

print("\nALL SYSTEM VERSION BUMP COMPLETED TO v2.2.4 (Build 24)!")

#!/usr/bin/env python3
"""
scripts/update_version_to_2_2_5.py
Bumps application version from v2.2.4 (Build 24) to v2.2.5 (Build 25).
"""
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 1. Update mobile/pubspec.yaml
pubspec_path = os.path.join(ROOT_DIR, "mobile", "pubspec.yaml")
with open(pubspec_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("version: 2.2.4+24", "version: 2.2.5+25")
with open(pubspec_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated mobile/pubspec.yaml to 2.2.5+25")

# 2. Update mobile/lib/services/app_version_service.dart
ver_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_version_service.dart")
if os.path.exists(ver_service_path):
    with open(ver_service_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("fallbackVersionName = '2.2.4';", "fallbackVersionName = '2.2.5';")
    text = text.replace("fallbackVersionCode = 24;", "fallbackVersionCode = 25;")
    with open(ver_service_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/lib/services/app_version_service.dart to 2.2.5 / 25")

# 3. Update mobile/lib/services/app_update_service.dart
upd_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_update_service.dart")
if os.path.exists(upd_service_path):
    with open(upd_service_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("fallbackVersionName = '2.2.4';", "fallbackVersionName = '2.2.5';")
    text = text.replace("fallbackVersionCode = 24;", "fallbackVersionCode = 25;")
    with open(upd_service_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/lib/services/app_update_service.dart to 2.2.5 / 25")

# 4. Update app/core/config.py
config_path = os.path.join(ROOT_DIR, "app", "core", "config.py")
if os.path.exists(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace('VERSION: str = "2.2.4"', 'VERSION: str = "2.2.5"')
    with open(config_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated app/core/config.py to 2.2.5")

# 5. Update app/templates/index.html
index_html_path = os.path.join(ROOT_DIR, "app", "templates", "index.html")
if os.path.exists(index_html_path):
    with open(index_html_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("PRODUCTION CLUSTER v2.2.4", "PRODUCTION CLUSTER v2.2.5")
    with open(index_html_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated app/templates/index.html to v2.2.5")

# 6. Update codemagic.yaml
codemagic_path = os.path.join(ROOT_DIR, "codemagic.yaml")
if os.path.exists(codemagic_path):
    with open(codemagic_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("go-on-v2.2.4.ipa", "go-on-v2.2.5.ipa")
    text = text.replace("go-on-v2.2.4", "go-on-v2.2.5")
    with open(codemagic_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated codemagic.yaml to v2.2.5")

# 7. Update mobile/test/app_version_sync_test.dart
test_path = os.path.join(ROOT_DIR, "mobile", "test", "app_version_sync_test.dart")
if os.path.exists(test_path):
    with open(test_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("'2.2.4'", "'2.2.5'")
    text = text.replace("v2.2.4", "v2.2.5")
    text = text.replace("Build 24", "Build 25")
    text = text.replace("expect(AppVersionService.versionCode, 24);", "expect(AppVersionService.versionCode, 25);")
    text = text.replace("versionCode: 24", "versionCode: 25")
    with open(test_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/test/app_version_sync_test.dart")

print("\nALL SYSTEM VERSION BUMP COMPLETED TO v2.2.5 (Build 25)!")

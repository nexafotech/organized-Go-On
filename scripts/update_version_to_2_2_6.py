#!/usr/bin/env python3
"""
scripts/update_version_to_2_2_6.py
Bumps application version from v2.2.5 (Build 25) to v2.2.6 (Build 26).
"""
import os
import json

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 1. Update mobile/pubspec.yaml
pubspec_path = os.path.join(ROOT_DIR, "mobile", "pubspec.yaml")
with open(pubspec_path, "r", encoding="utf-8") as f:
    text = f.read()
text = text.replace("version: 2.2.5+25", "version: 2.2.6+26")
with open(pubspec_path, "w", encoding="utf-8", newline="") as f:
    f.write(text)
print("[PASS] Updated mobile/pubspec.yaml to 2.2.6+26")

# 2. Update mobile/lib/services/app_version_service.dart
ver_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_version_service.dart")
if os.path.exists(ver_service_path):
    with open(ver_service_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("fallbackVersionName = '2.2.5';", "fallbackVersionName = '2.2.6';")
    text = text.replace("fallbackVersionCode = 25;", "fallbackVersionCode = 26;")
    with open(ver_service_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/lib/services/app_version_service.dart to 2.2.6 / 26")

# 3. Update mobile/lib/services/app_update_service.dart
upd_service_path = os.path.join(ROOT_DIR, "mobile", "lib", "services", "app_update_service.dart")
if os.path.exists(upd_service_path):
    with open(upd_service_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("fallbackVersionName = '2.2.5';", "fallbackVersionName = '2.2.6';")
    text = text.replace("fallbackVersionCode = 25;", "fallbackVersionCode = 26;")
    with open(upd_service_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/lib/services/app_update_service.dart to 2.2.6 / 26")

# 4. Update app/core/config.py
config_path = os.path.join(ROOT_DIR, "app", "core", "config.py")
if os.path.exists(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace('VERSION: str = "2.2.5"', 'VERSION: str = "2.2.6"')
    with open(config_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated app/core/config.py to 2.2.6")

# 5. Update app/templates/index.html
index_html_path = os.path.join(ROOT_DIR, "app", "templates", "index.html")
if os.path.exists(index_html_path):
    with open(index_html_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("PRODUCTION CLUSTER v2.2.5", "PRODUCTION CLUSTER v2.2.6")
    with open(index_html_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated app/templates/index.html to v2.2.6")

# 6. Update codemagic.yaml
codemagic_path = os.path.join(ROOT_DIR, "codemagic.yaml")
if os.path.exists(codemagic_path):
    with open(codemagic_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("go-on-v2.2.5.ipa", "go-on-v2.2.6.ipa")
    text = text.replace("go-on-v2.2.5", "go-on-v2.2.6")
    with open(codemagic_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated codemagic.yaml to v2.2.6")

# 7. Update mobile/test/app_version_sync_test.dart
test_path = os.path.join(ROOT_DIR, "mobile", "test", "app_version_sync_test.dart")
if os.path.exists(test_path):
    with open(test_path, "r", encoding="utf-8") as f:
        text = f.read()
    text = text.replace("'2.2.5'", "'2.2.6'")
    text = text.replace("v2.2.5", "v2.2.6")
    text = text.replace("Build 25", "Build 26")
    text = text.replace("expect(AppVersionService.versionCode, 25);", "expect(AppVersionService.versionCode, 26);")
    text = text.replace("versionCode: 25", "versionCode: 26")
    with open(test_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("[PASS] Updated mobile/test/app_version_sync_test.dart")

# 8. Update client/client-package.json
client_pkg_path = os.path.join(ROOT_DIR, "client", "client-package.json")
if os.path.exists(client_pkg_path):
    with open(client_pkg_path, "r", encoding="utf-8") as f:
        client_pkg = json.load(f)
    client_pkg["version"] = "2.2.6"
    with open(client_pkg_path, "w", encoding="utf-8") as f:
        json.dump(client_pkg, f, indent=2)
    print("[PASS] Updated client/client-package.json to 2.2.6")

# 9. Update client/version.json
client_ver_path = os.path.join(ROOT_DIR, "client", "version.json")
if os.path.exists(client_ver_path):
    with open(client_ver_path, "r", encoding="utf-8") as f:
        ver_json = json.load(f)
    ver_json["version"] = "2.2.6"
    ver_json["build_number"] = "26"
    with open(client_ver_path, "w", encoding="utf-8") as f:
        json.dump(ver_json, f, indent=2)
    print("[PASS] Updated client/version.json to 2.2.6 (Build 26)")

# 10. Update mobile/web/version.json
web_ver_path = os.path.join(ROOT_DIR, "mobile", "web", "version.json")
if os.path.exists(web_ver_path):
    with open(web_ver_path, "r", encoding="utf-8") as f:
        ver_json = json.load(f)
    ver_json["version"] = "2.2.6"
    ver_json["build_number"] = "26"
    with open(web_ver_path, "w", encoding="utf-8") as f:
        json.dump(ver_json, f, indent=2)
    print("[PASS] Updated mobile/web/version.json to 2.2.6 (Build 26)")

print("\nALL SYSTEM VERSION BUMP COMPLETED TO v2.2.6 (Build 26)!")

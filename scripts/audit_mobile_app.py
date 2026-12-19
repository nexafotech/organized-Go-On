import os
import sys
import json

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
TEST_RESULTS_DIR = os.path.join(EVIDENCE_BASE, "TEST_RESULTS")
os.makedirs(TEST_RESULTS_DIR, exist_ok=True)

MOBILE_DIR = r"e:\originalam\mobile"

def audit_mobile_codebase():
    results = {}
    print("=== MOBILE APPLICATION CODEBASE AUDIT ===")

    # 1. pubspec.yaml inspection
    pubspec_path = os.path.join(MOBILE_DIR, "pubspec.yaml")
    if os.path.exists(pubspec_path):
        with open(pubspec_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        name_line = [l.strip() for l in lines if l.startswith("name:")]
        version_line = [l.strip() for l in lines if l.startswith("version:")]
        deps = [l.strip().split(":")[0] for l in lines if l.startswith("  ") and ":" in l and not l.startswith("    ")]
        results["pubspec"] = {
            "name": name_line[0] if name_line else "unknown",
            "version": version_line[0] if version_line else "unknown",
            "total_dependencies": len(deps),
            "key_packages": [d for d in deps if any(k in d for k in ["firebase", "http", "shared_preferences", "camera", "provider", "flutter_local_notifications"])]
        }
        print(f"1. pubspec.yaml: {results['pubspec']['version']}, {len(deps)} dependencies")

    # 2. AndroidManifest.xml inspection
    manifest_path = os.path.join(MOBILE_DIR, r"android\app\src\main\AndroidManifest.xml")
    if os.path.exists(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest_text = f.read()
        permissions = [l.split('android:name="')[1].split('"')[0] for l in manifest_text.splitlines() if "uses-permission" in l]
        results["manifest"] = {
            "permissions": permissions,
            "has_internet": "android.permission.INTERNET" in permissions,
            "has_camera": "android.permission.CAMERA" in permissions,
            "has_notifications": "android.permission.POST_NOTIFICATIONS" in permissions
        }
        print(f"2. AndroidManifest.xml: {len(permissions)} permissions configured (Internet: {results['manifest']['has_internet']}, Camera: {results['manifest']['has_camera']}, Notifications: {results['manifest']['has_notifications']})")

    # 3. Mobile screen structure
    screens_dir = os.path.join(MOBILE_DIR, r"lib")
    screens = []
    for root, dirs, files in os.walk(screens_dir):
        for file in files:
            if file.endswith(".dart"):
                p = os.path.relpath(os.path.join(root, file), screens_dir)
                screens.append(p)
    results["dart_files"] = {
        "total_files": len(screens),
        "screens_count": len([s for s in screens if "screen" in s.lower()]),
        "services_count": len([s for s in screens if "service" in s.lower()]),
        "models_count": len([s for s in screens if "model" in s.lower()]),
        "widgets_count": len([s for s in screens if "widget" in s.lower()])
    }
    print(f"3. Flutter Codebase: {len(screens)} Dart files ({results['dart_files']['screens_count']} screens, {results['dart_files']['services_count']} services)")

    out_file = os.path.join(TEST_RESULTS_DIR, "mobile_app_audit.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Saved mobile audit results to {out_file}")

if __name__ == "__main__":
    audit_mobile_codebase()

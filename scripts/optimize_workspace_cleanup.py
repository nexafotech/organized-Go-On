import os
import shutil
import glob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
deleted_items = []
freed_bytes = 0

def safe_remove_file(filepath):
    global freed_bytes
    if os.path.exists(filepath) and os.path.isfile(filepath):
        sz = os.path.getsize(filepath)
        try:
            os.remove(filepath)
            deleted_items.append((filepath, sz))
            freed_bytes += sz
            print(f"Deleted file: {os.path.relpath(filepath, BASE_DIR)} ({sz/(1024*1024):.2f} MB)")
        except Exception as e:
            print(f"Error removing {filepath}: {e}")

def safe_remove_dir(dirpath):
    global freed_bytes
    if os.path.exists(dirpath) and os.path.isdir(dirpath):
        sz = 0
        for root, dirs, files in os.walk(dirpath):
            for f in files:
                fp = os.path.join(root, f)
                try:
                    sz += os.path.getsize(fp)
                except Exception:
                    pass
        try:
            shutil.rmtree(dirpath)
            deleted_items.append((dirpath, sz))
            freed_bytes += sz
            print(f"Deleted folder: {os.path.relpath(dirpath, BASE_DIR)} ({sz/(1024*1024):.2f} MB)")
        except Exception as e:
            print(f"Error removing dir {dirpath}: {e}")

print("=== 1. CLEANING UNWANTED ROOT DIRECTORIES & FILES ===")
# 1. un-wanted folder
safe_remove_dir(os.path.join(BASE_DIR, "un-wanted"))

# 2. .quarantine folder
safe_remove_dir(os.path.join(BASE_DIR, ".quarantine"))

# 3. jeson demo folder (typo duplicate)
safe_remove_dir(os.path.join(BASE_DIR, "jeson demo"))

# 4. Root duplicate APKs and old DB backups
safe_remove_file(os.path.join(BASE_DIR, "go-on-v2.2.4.apk"))
safe_remove_file(os.path.join(BASE_DIR, "go-On-latest.apk")) # Canonical copy in release/
safe_remove_file(os.path.join(BASE_DIR, "attendance_system_backup_pre_quarantine.db"))

# 5. Root duplicate audit reports (already archived in reports/ and GO-ON_FINAL_AUDIT/)
safe_remove_file(os.path.join(BASE_DIR, "GO-ON_COMPLETE_MOBILE_AND_APPLICATION_AUDIT_REPORT.html"))
safe_remove_file(os.path.join(BASE_DIR, "GO-ON_FINAL_MOBILE_AND_COMPLETE_APPLICATION_AUDIT_REPORT.pdf"))
safe_remove_file(os.path.join(BASE_DIR, "GO-ON_FINAL_COMPREHENSIVE_PRODUCT_AUDIT_REPORT.pdf"))

# 6. Duplicate tool cf_edge.exe (exact duplicate of cloudflared.exe)
safe_remove_file(os.path.join(BASE_DIR, "tools", "cf_edge.exe"))

print("\n=== 2. PURGING data/apk_releases/staged/ (OBSOLETE TEST APKS) ===")
safe_remove_dir(os.path.join(BASE_DIR, "data", "apk_releases", "staged"))

# Clean up older staged APKs in data/apk_releases/ (keep only latest 2)
apk_releases_dir = os.path.join(BASE_DIR, "data", "apk_releases")
if os.path.exists(apk_releases_dir):
    for f in os.listdir(apk_releases_dir):
        if f.endswith(".apk") and not f.startswith("go-On-v2.2.14"):
            safe_remove_file(os.path.join(apk_releases_dir, f))

print("\n=== 3. CLEANING dist/ REDUNDANT BUILD ARTIFACTS ===")
dist_dir = os.path.join(BASE_DIR, "dist")
if os.path.exists(dist_dir):
    for f in os.listdir(dist_dir):
        # Keep go-On-latest.apk and go-on-latest.ipa and metadata
        if f.endswith(".apk") and f != "go-On-latest.apk":
            safe_remove_file(os.path.join(dist_dir, f))

print("\n=== 4. CLEANING release/ OBSOLETE BUILDS ===")
release_dir = os.path.join(BASE_DIR, "release")
if os.path.exists(release_dir):
    safe_remove_file(os.path.join(release_dir, "app-debug.apk"))
    safe_remove_file(os.path.join(release_dir, "Go-On-Final.apk"))

print("\n=== 5. CLEANING backups/ STALE SCRATCH DUMPS & DUPLICATES ===")
backups_dir = os.path.join(BASE_DIR, "backups")
stale_backup_files = [
    "attendance_system_backup_audit_20261024_094200.db",
    "attendance_system_backup_before_cleanup_20261024_103700.db",
    "attendance_system_pre_cleanup_20261020.db",
    "attendance_system_pre_compact.db",
    "attendance_system_corrupted_by_test_admin_panel.db",
    "attendance_system_old_dev.db",
    "attendance_system_test_backup_2026-08-19.db",
    "temp_check.db",
    "test_shrink.db",
    "test_compact.db",
    "test_1mb.dat",
    "deploy_bundle_nov08_bak.zip",
    "client_bundle_nov08_bak.zip",
    "deploy_bundle_temp.zip",
    "crop_dash_content.png",
    "crop_dash_header.png",
    "crop_dash_sidebar.png",
    "crop_test.png",
    "screenshot_flutter_mounted.png",
    "screenshot_login_attempt.png",
    "screenshot_stale_recovery_verified.png",
    "screenshot_verified_final.png",
    "screenshot_verified_goon_portal.png",
    "screenshot_webclient_app.png"
]
for bf in stale_backup_files:
    safe_remove_file(os.path.join(backups_dir, bf))

# Clean playwright browser cache in backups
safe_remove_dir(os.path.join(backups_dir, "playwright_browser_cache"))

print("\n=== 6. CLEANING PYTHON __pycache__ AND .pytest_cache ===")
for root, dirs, files in os.walk(BASE_DIR):
    for d in list(dirs):
        if d in ["__pycache__", ".pytest_cache"]:
            dp = os.path.join(root, d)
            safe_remove_dir(dp)

print(f"\n==========================================")
print(f"CLEANUP SUMMARY:")
print(f"Total items removed: {len(deleted_items)}")
print(f"Total space freed: {freed_bytes / (1024*1024):.2f} MB ({freed_bytes / (1024*1024*1024):.2f} GB)")
print(f"==========================================")

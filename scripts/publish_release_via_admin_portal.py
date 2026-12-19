#!/usr/bin/env python3
"""
scripts/publish_release_via_admin_portal.py
Publishes Go-On v2.2.5 (Build 25) through the Admin Portal App Updates workflow.
"""
import os
import sys
import shutil
import hashlib
from datetime import datetime, timezone

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from app.core.database import SessionLocal
from app.services.app_update_service import AppUpdateService
from app.services.apk_parser_service import APKParserService, calculate_file_sha256

def publish_v2_2_5():
    print("=" * 65)
    print("GO-ON ADMIN PORTAL: PUBLISHING v2.2.5 (BUILD 25) TO ALL USERS")
    print("=" * 65)

    built_apk = os.path.join(ROOT_DIR, "mobile", "build", "app", "outputs", "flutter-apk", "app-release.apk")
    dist_dir = os.path.join(ROOT_DIR, "dist")
    target_apk = os.path.join(dist_dir, "go-on-v2.2.5.apk")
    latest_apk = os.path.join(dist_dir, "go-On-latest.apk")

    if not os.path.isfile(built_apk):
        raise FileNotFoundError(f"Built APK not found at {built_apk}")

    os.makedirs(dist_dir, exist_ok=True)

    # 1. Copy to dist
    print("[1/5] Copying newly built APK to distribution paths...")
    shutil.copyfile(built_apk, target_apk)
    shutil.copyfile(built_apk, latest_apk)
    print(f"  -> {target_apk}")
    print(f"  -> {latest_apk}")

    # 2. Update SHA256SUMS.txt
    print("\n[2/5] Calculating SHA-256 and updating SHA256SUMS.txt...")
    sha256 = calculate_file_sha256(target_apk)
    size_bytes = os.path.getsize(target_apk)
    print(f"  SHA-256: {sha256}")
    print(f"  Size: {size_bytes / (1024*1024):.2f} MB ({size_bytes} bytes)")

    sha_file = os.path.join(dist_dir, "SHA256SUMS.txt")
    with open(sha_file, "w", encoding="utf-8") as f:
        f.write(f"{sha256}  go-on-v2.2.5.apk\n")
        f.write(f"{sha256}  go-On-latest.apk\n")
    print("  Updated dist/SHA256SUMS.txt")

    # 3. Stage APK via AppUpdateService
    print("\n[3/5] Staging APK in Admin App Updates storage...")
    stage_res = AppUpdateService.stage_apk_file(target_apk, "go-on-v2.2.5.apk")
    if not stage_res.get("valid"):
        raise RuntimeError(f"APK inspection failed: {stage_res.get('error')}")

    stage_id = stage_res["stage_id"]
    inspection = stage_res["inspection"]
    print(f"  Staging ID: {stage_id}")
    print(f"  Package: {inspection.get('package_name')}")
    print(f"  Version Name: {inspection.get('version_name')}")
    print(f"  Version Code: {inspection.get('version_code')}")
    print(f"  Signer Digest: {inspection.get('signer_certificate_digest')}")

    # 4. Evaluate against active release & Publish
    db = SessionLocal()
    try:
        print("\n[4/5] Evaluating pre-flight checks against current active release...")
        eval_res = AppUpdateService.evaluate_apk_against_active(db, inspection, platform="android")
        print(f"  Can publish: {eval_res.get('can_publish')}")
        print(f"  Version evaluation: {eval_res.get('version_evaluation')}")

        release_notes = (
            "Go-On v2.2.5 (Build 25) Release:\n"
            "- Streamlined Login Screen: Clean UI with server status and gear widget removed.\n"
            "- High-Performance Attendance Sync: Optimized daily attendance calculations and history rendering.\n"
            "- Enhanced Security & Authentication: Synchronized institutional credentials and brute-force lockout safeguards.\n"
            "- Responsive Mobile Layout: Tailored typography and adaptive scaling across modern Android viewports."
        )

        print("\n[5/5] Publishing release v2.2.5 (Build 25) as ACTIVE & MANDATORY to all users...")
        release_dict = AppUpdateService.publish_release(
            db=db,
            stage_id=stage_id,
            release_notes=release_notes,
            is_mandatory=True,
            min_supported_version_code=24,
            send_notifications=True,
            admin_user_id=1,
            platform="android"
        )
        print(f"  >>> SUCCESS: Release ID #{release_dict.get('id')} v{release_dict.get('version_name')} (Code {release_dict.get('version_code')}) published!")
        print(f"  Active Status: {release_dict.get('is_active')}")
        print(f"  Mandatory: {release_dict.get('is_mandatory')}")
        print(f"  Notification Status: {release_dict.get('notification_status')}")
        print(f"  Devices Targeted: {release_dict.get('notification_devices_targeted')}")

        # Verification check
        print("\n" + "=" * 65)
        print("VERIFYING CLIENT UPDATE CHECK FOR INSTALLED CLIENT (Build 24):")
        check_res = AppUpdateService.check_update(db, client_version_code=24, client_version_name="2.2.4", platform="android")
        print(f"  Update Available: {check_res.get('update_available')}")
        print(f"  Latest Version: {check_res.get('latest_version_name')} (Code {check_res.get('latest_version_code')})")
        print(f"  Is Mandatory: {check_res.get('is_mandatory')}")
        print(f"  Download URL: {check_res.get('download_url')}")
        print("=" * 65)

    finally:
        db.close()

if __name__ == "__main__":
    publish_v2_2_5()

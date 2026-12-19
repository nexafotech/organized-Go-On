import asyncio
import os
import sys
import time
from datetime import datetime
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "http://127.0.0.1:3000/admin"

async def main():
    print("=== LIVE E2E: PUBLISH APK v2.2.3 VIA ADMIN PORTAL ===")
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        page.on("console", lambda msg: print(f"  [Browser Console] {msg.type}: {msg.text}"))

        # -------------------------------------------------------------
        # STEP 1: Log in to Super Admin Portal
        # -------------------------------------------------------------
        print("\n[Step 1] Navigating to Admin Portal...")
        await page.goto(BASE_URL, wait_until="networkidle")
        await page.wait_for_timeout(1000)

        if await page.locator("#adminLoginModal").is_visible():
            print("  Logging in as admin...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)
            print("  Admin logged in successfully.")

        # -------------------------------------------------------------
        # STEP 2: Navigate to APK Updates Tab (#app-updates)
        # -------------------------------------------------------------
        print("\n[Step 2] Navigating to #app-updates tab...")
        await page.evaluate("switchTab('app-updates')")
        await page.wait_for_selector("#tab-app-updates.active", timeout=6000)
        await page.wait_for_timeout(1500)

        # Baseline Screenshot: Previous version (v2.2.2)
        shot1_path = os.path.join(ARTIFACT_DIR, "01_app_updates_initial_v222.png")
        await page.screenshot(path=shot1_path, full_page=False)
        print(f"  [Saved Screenshot 1] -> {shot1_path}")

        initial_active = await page.locator("#appUpdatesStatActiveVersion").text_content()
        print(f"  Initial active app version: {initial_active.strip()}")

        # -------------------------------------------------------------
        # STEP 3: Stage Latest Workspace APK (dist/go-On-latest.apk)
        # -------------------------------------------------------------
        print("\n[Step 3] Staging latest workspace APK...")
        btn_stage = page.locator("#stageLocalApkBtn")
        await btn_stage.click()

        # Wait for automated pre-flight checks to complete
        validation_results = page.locator("#apkValidationResults")
        await validation_results.wait_for(state="visible", timeout=12000)
        print("  Pre-flight validation checklist loaded.")

        val_text = await validation_results.text_content()
        print(f"  Validation Summary:\n{val_text.strip()[:300]}...")
        assert "2.2.3" in val_text, "Validation does not show version 2.2.3"
        assert "23" in val_text, "Validation does not show version code 23"
        assert "com.aifaceattendance.mobile_app" in val_text, "Package mismatch"

        # -------------------------------------------------------------
        # STEP 4: Fill Release Notes & Verify Notification Settings
        # -------------------------------------------------------------
        print("\n[Step 4] Filling Release Notes and checking broadcast...")
        release_notes = (
            "• Go-On v2.2.3 (Build 23) Production Release\n"
            "• Real-time in-app support message popup notifications with instant thread routing\n"
            "• Bidirectional CentralSyncBus real-time cross-portal event propagation\n"
            "• Biometric facial movement guidance and enrollment verification updates\n"
            "• Mobile offline session resilience and timetable rendering optimizations"
        )
        await page.fill("#apkReleaseNotes", release_notes)
        await page.wait_for_timeout(500)

        # Ensure Send Notifications checkbox is checked
        is_notif_checked = await page.locator("#apkSendNotifications").is_checked()
        if not is_notif_checked:
            await page.click("#apkSendNotifications")
        print("  Send FCM Push Notification: ENABLED (All users targeted).")

        # Capture Screenshot 2: Staged & Validated v2.2.3 APK
        shot2_path = os.path.join(ARTIFACT_DIR, "02_apk_staged_and_validated_v223.png")
        await page.screenshot(path=shot2_path, full_page=False)
        print(f"  [Saved Screenshot 2] -> {shot2_path}")

        # -------------------------------------------------------------
        # STEP 5: Publish Update to Mobile Devices
        # -------------------------------------------------------------
        print("\n[Step 5] Publishing update to all users...")
        publish_btn = page.locator("#publishApkBtn")
        assert await publish_btn.is_enabled(), "Publish button is disabled!"
        await publish_btn.click()

        # Wait for publish to complete and active release card to refresh
        print("  Waiting for release publication and FCM broadcast...")
        await page.wait_for_timeout(3500)

        # Verify active release updated to 2.2.3
        updated_active_stat = await page.locator("#appUpdatesStatActiveVersion").text_content()
        print(f"  Updated active version stat: {updated_active_stat.strip()}")
        assert "2.2.3" in updated_active_stat, f"Active stat did not update to 2.2.3! Found: {updated_active_stat}"

        # Capture Screenshot 3: Active Published Version v2.2.3
        shot3_path = os.path.join(ARTIFACT_DIR, "03_apk_v223_published_active.png")
        await page.screenshot(path=shot3_path, full_page=False)
        print(f"  [Saved Screenshot 3] -> {shot3_path}")

        # -------------------------------------------------------------
        # STEP 6: Verify Release History Table and Audit Log
        # -------------------------------------------------------------
        print("\n[Step 6] Inspecting Release History Table...")
        # Scroll down to table
        await page.locator("#appReleasesTable").scroll_into_view_if_needed()
        await page.wait_for_timeout(800)

        first_row = page.locator("#appReleasesTable tbody tr").first
        first_row_text = await first_row.text_content()
        print(f"  Top Release Row: {first_row_text.strip()}")
        assert "2.2.3" in first_row_text, "Release table top row is not 2.2.3"
        assert "23" in first_row_text, "Release table top row does not show code 23"
        assert "Active" in first_row_text, "Release table top row does not show Active status"

        # Capture Screenshot 4: Release History Table showing Active v2.2.3
        shot4_path = os.path.join(ARTIFACT_DIR, "04_apk_v223_release_history_table.png")
        await page.screenshot(path=shot4_path, full_page=False)
        print(f"  [Saved Screenshot 4] -> {shot4_path}")

        # -------------------------------------------------------------
        # STEP 7: Verify Client Check Endpoint
        # -------------------------------------------------------------
        print("\n[Step 7] Testing Client App Update Check Endpoint (/api/v1/app-updates/check)...")
        check_res = await page.evaluate("""
            async () => {
                const r = await fetch('/api/v1/app-updates/check?platform=android&current_version_code=22');
                return await r.json();
            }
        """)
        print(f"  Client Check Response for device on v2.2.2 (code 22):\n  {check_res}")
        assert check_res.get("update_available") is True, "Client check returned update_available=False"
        assert check_res.get("version_name") == "2.2.3", f"Wrong version_name: {check_res.get('version_name')}"
        assert check_res.get("version_code") == 23, f"Wrong version_code: {check_res.get('version_code')}"
        assert "/api/v1/app-updates/download" in check_res.get("download_url", ""), "Missing download URL"

        print("\n=== ALL APK v2.2.3 PUBLICATION CHECKS COMPLETED SUCCESSFULLY ===")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())

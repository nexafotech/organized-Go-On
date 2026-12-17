import asyncio
import os
import sys
import json
from PIL import Image
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "http://127.0.0.1:3000/admin"

async def main():
    print("=== CAPTURING FINAL v2.2.3 UI VERIFICATION SCREENSHOTS ===")
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 960},
            device_scale_factor=1,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # Step 1: Login
        print("[Step 1] Navigating to admin panel...")
        await page.goto(BASE_URL, wait_until="networkidle")
        await page.wait_for_timeout(1000)

        if await page.locator("#adminLoginModal").is_visible():
            print("  Logging in...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)

        # Step 2: Open App Updates Tab
        print("[Step 2] Navigating to #app-updates tab...")
        await page.evaluate("switchTab('app-updates')")
        await page.wait_for_selector("#tab-app-updates.active", timeout=6000)
        await page.wait_for_timeout(1500)

        # Verify active version
        active_stat = await page.locator("#appUpdatesStatActiveVersion").text_content()
        print(f"  Active Version Stat: {active_stat.strip()}")
        assert "2.2.3" in active_stat, f"Expected 2.2.3, found {active_stat}"

        # Capture Screenshot 3: Active Published Release Banner & KPIs
        shot3_path = os.path.join(ARTIFACT_DIR, "03_apk_v223_published_active.png")
        await page.screenshot(path=shot3_path, full_page=False)
        print(f"  [Saved] 03_apk_v223_published_active.png -> {shot3_path}")

        # Crop: Active Release Card
        active_card = page.locator("#activeReleaseCardContainer")
        box = await active_card.bounding_box()
        if box:
            im = Image.open(shot3_path)
            # Add padding
            crop_box = (
                max(0, int(box["x"]) - 10),
                max(0, int(box["y"]) - 10),
                min(im.width, int(box["x"] + box["width"]) + 10),
                min(im.height, int(box["y"] + box["height"]) + 10)
            )
            cropped = im.crop(crop_box)
            crop_path = os.path.join(ARTIFACT_DIR, "crop_01_active_version_card.png")
            cropped.save(crop_path)
            print(f"  [Saved Crop] crop_01_active_version_card.png -> {crop_path}")

        # Step 3: Scroll to Release History Table
        print("[Step 3] Scrolling to Release History Table...")
        table_container = page.locator("#appReleasesTable")
        await table_container.scroll_into_view_if_needed()
        await page.wait_for_timeout(1000)

        # Capture Screenshot 4: Release History Table
        shot4_path = os.path.join(ARTIFACT_DIR, "04_apk_v223_release_history_table.png")
        await page.screenshot(path=shot4_path, full_page=False)
        print(f"  [Saved] 04_apk_v223_release_history_table.png -> {shot4_path}")

        # Crop: Release History Table First Row & Headers
        table_box = await table_container.bounding_box()
        if table_box:
            im = Image.open(shot4_path)
            crop_box = (
                max(0, int(table_box["x"]) - 10),
                max(0, int(table_box["y"]) - 10),
                min(im.width, int(table_box["x"] + table_box["width"]) + 10),
                min(im.height, int(table_box["y"] + min(table_box["height"], 300)) + 10)
            )
            cropped = im.crop(crop_box)
            crop_path = os.path.join(ARTIFACT_DIR, "crop_03_release_history_row.png")
            cropped.save(crop_path)
            print(f"  [Saved Crop] crop_03_release_history_row.png -> {crop_path}")

        # Step 4: Scroll to KPI grid & Broadcast Status
        print("[Step 4] Capturing Broadcast & Distribution Metrics...")
        await page.evaluate("window.scrollTo(0, 0)")
        await page.wait_for_timeout(600)
        shot5_path = os.path.join(ARTIFACT_DIR, "05_apk_broadcast_fcm_success.png")
        await page.screenshot(path=shot5_path, full_page=False)
        print(f"  [Saved] 05_apk_broadcast_fcm_success.png -> {shot5_path}")

        # Also crop the preflight validation results from 02_apk_staged_and_validated_v223.png if it exists
        shot2_path = os.path.join(ARTIFACT_DIR, "02_apk_staged_and_validated_v223.png")
        if os.path.exists(shot2_path):
            im2 = Image.open(shot2_path)
            # The validation checklist is roughly centered/middle of page
            # Let's crop the center area
            w, h = im2.size
            crop2_box = (int(w * 0.15), int(h * 0.35), int(w * 0.85), int(h * 0.88))
            cropped2 = im2.crop(crop2_box)
            crop2_path = os.path.join(ARTIFACT_DIR, "crop_02_preflight_validation_checklist.png")
            cropped2.save(crop2_path)
            print(f"  [Saved Crop] crop_02_preflight_validation_checklist.png -> {crop2_path}")

        await browser.close()
        print("=== ALL SCREENSHOTS AND CROPS CAPTURED SUCCESSFULLY ===")

if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import os
import sys
from PIL import Image
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "http://127.0.0.1:3000/admin"

def crop_image(src_path, dest_path, box):
    with Image.open(src_path) as img:
        cropped = img.crop(box)
        cropped.save(dest_path)
    print(f"  Cropped saved: {dest_path}")

async def main():
    print("=== LIVE E2E: SUPER ADMIN ATTENDANCE & SESSIONS ORDERING VERIFICATION ===")
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 960},
            device_scale_factor=1,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        page.on("console", lambda msg: print(f"  [Console] {msg.type}: {msg.text}"))

        # Step 1: Login to Super Admin Portal
        print("\n[Step 1] Navigating to Super Admin Portal...")
        await page.goto(BASE_URL, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        if await page.locator("#adminLoginModal").is_visible():
            print("  Logging in as Super Admin...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)
            print("  Admin logged in successfully.")
            await page.wait_for_timeout(1500)

        # Step 2: Open Attendance Records Tab (#tab-attendance)
        print("\n[Step 2] Navigating to #attendance tab...")
        await page.evaluate("switchTab('attendance')")
        await page.wait_for_selector("#tab-attendance.active", timeout=6000)
        await page.wait_for_timeout(2000)

        # Wait for attendance table rows
        await page.wait_for_selector("#attendanceTable tbody tr", timeout=8000)
        rows = page.locator("#attendanceTable tbody tr")
        row_count = await rows.count()
        print(f"  Attendance table loaded with {row_count} rows.")
        assert row_count > 0, "No rows rendered in attendanceTable"

        # Verify Top Row is Today's Date (2026-10-26) with Today Badge
        first_row = rows.first
        first_date_cell = await first_row.locator("td").first.inner_text()
        print(f"  First row date cell content: {repr(first_date_cell)}")
        assert "Today" in first_date_cell, f"Expected 'Today' badge in first row date cell, got: {first_date_cell}"
        assert "2026-10-26" in first_date_cell, f"Expected '2026-10-26' in first row date cell, got: {first_date_cell}"
        print("  SUCCESS: First attendance row is today's attendance (2026-10-26) with 'Today' badge!")

        # Verify Chronological Order across the top 10 rows
        extracted_dates = []
        for i in range(min(10, row_count)):
            row = rows.nth(i)
            cell_text = await row.locator("td").first.inner_text()
            # Extract date string YYYY-MM-DD
            import re
            m = re.search(r'\d{4}-\d{2}-\d{2}', cell_text)
            if m:
                extracted_dates.append(m.group(0))

        print(f"  Extracted dates from top {len(extracted_dates)} rows: {extracted_dates}")
        assert extracted_dates == sorted(extracted_dates, reverse=True), (
            f"Dates are NOT in chronological descending order: {extracted_dates}"
        )
        print("  SUCCESS: All attendance records are in chronological descending order (today at top, no mixing)!")

        # Screenshot 1: Full Attendance Tab
        shot1_path = os.path.join(ARTIFACT_DIR, "01_attendance_tab_today_at_top.png")
        await page.screenshot(path=shot1_path)
        print(f"  Screenshot 1 saved: {shot1_path}")

        # Crop Attendance Table Header & Top Rows
        table1 = page.locator("#attendanceTable")
        box1 = await table1.bounding_box()
        if box1:
            crop1_path = os.path.join(ARTIFACT_DIR, "crop_01_attendance_table_today_top.png")
            crop_image(shot1_path, crop1_path, (
                max(0, int(box1["x"]) - 10),
                max(0, int(box1["y"]) - 10),
                min(1440, int(box1["x"] + box1["width"]) + 10),
                min(960, int(box1["y"] + min(box1["height"], 450)) + 10)
            ))

        # Step 3: Open Class Sessions Tab (#tab-sessions)
        print("\n[Step 3] Navigating to #sessions tab...")
        await page.evaluate("switchTab('sessions')")
        await page.wait_for_selector("#tab-sessions.active", timeout=6000)
        await page.wait_for_timeout(2000)

        # Wait for sessions table rows
        await page.wait_for_selector("#sessionsTable tbody tr", timeout=8000)
        sess_rows = page.locator("#sessionsTable tbody tr")
        sess_count = await sess_rows.count()
        print(f"  Sessions table loaded with {sess_count} rows.")
        assert sess_count > 0, "No rows rendered in sessionsTable"

        # Verify Top Row is Today's Session (2026-10-26) with Today Badge
        first_sess_row = sess_rows.first
        sess_date_cell = await first_sess_row.locator("td").nth(1).inner_text()
        print(f"  First session row date cell: {repr(sess_date_cell)}")
        assert "Today" in sess_date_cell, f"Expected 'Today' badge in first session date cell, got: {sess_date_cell}"
        assert "2026-10-26" in sess_date_cell, f"Expected '2026-10-26' in first session date cell, got: {sess_date_cell}"
        print("  SUCCESS: First session row is today's session (2026-10-26) with 'Today' badge!")

        # Verify Chronological Order across the top 10 session rows
        sess_extracted_dates = []
        for i in range(min(10, sess_count)):
            row = sess_rows.nth(i)
            cell_text = await row.locator("td").nth(1).inner_text()
            m = re.search(r'\d{4}-\d{2}-\d{2}', cell_text)
            if m:
                sess_extracted_dates.append(m.group(0))

        print(f"  Extracted session dates: {sess_extracted_dates}")
        assert sess_extracted_dates == sorted(sess_extracted_dates, reverse=True), (
            f"Session dates are NOT in chronological descending order: {sess_extracted_dates}"
        )
        print("  SUCCESS: All class sessions are in chronological descending order (today at top, no mixing)!")

        # Screenshot 2: Full Sessions Tab
        shot2_path = os.path.join(ARTIFACT_DIR, "02_sessions_tab_today_at_top.png")
        await page.screenshot(path=shot2_path)
        print(f"  Screenshot 2 saved: {shot2_path}")

        # Crop Sessions Table Header & Top Rows
        table2 = page.locator("#sessionsTable")
        box2 = await table2.bounding_box()
        if box2:
            crop2_path = os.path.join(ARTIFACT_DIR, "crop_02_sessions_table_today_top.png")
            crop_image(shot2_path, crop2_path, (
                max(0, int(box2["x"]) - 10),
                max(0, int(box2["y"]) - 10),
                min(1440, int(box2["x"] + box2["width"]) + 10),
                min(960, int(box2["y"] + min(box2["height"], 450)) + 10)
            ))

        print("\n=== ALL E2E ATTENDANCE ORDERING TESTS PASSED! ===")

if __name__ == "__main__":
    asyncio.run(main())

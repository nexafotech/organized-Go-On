import asyncio
import os
import sys
from PIL import Image
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "http://127.0.0.1:3000/admin"

async def main():
    print("=== LIVE E2E: SUPER ADMIN FACULTY MOBILE COLUMN VERIFICATION ===")
    os.makedirs(ARTIFACT_DIR, exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        page.on("console", lambda msg: print(f"  [Console] {msg.type}: {msg.text}"))

        # Step 1: Login
        print("\n[Step 1] Navigating to Super Admin Portal...")
        await page.goto(BASE_URL, wait_until="networkidle")
        await page.wait_for_timeout(1000)

        if await page.locator("#adminLoginModal").is_visible():
            print("  Logging in as admin...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)
            print("  Admin logged in successfully.")

        # Step 2: Navigate to Faculty Tab
        print("\n[Step 2] Navigating to #faculty tab...")
        await page.evaluate("switchTab('faculty')")
        await page.wait_for_selector("#tab-faculty.active", timeout=6000)
        await page.wait_for_timeout(1500)

        # Step 3: Verify Table Headers contain Mobile Number
        print("\n[Step 3] Verifying table headers...")
        headers = await page.locator("#facultyTable thead th").all_text_contents()
        headers_cleaned = [h.strip() for h in headers]
        print(f"  Faculty Table Headers: {headers_cleaned}")
        assert "Mobile Number" in headers_cleaned, "Mobile Number column header is missing from facultyTable!"
        mobile_col_idx = headers_cleaned.index("Mobile Number")
        print(f"  'Mobile Number' column index: {mobile_col_idx} (0-based)")

        # Verify existing numbers in table
        rows = await page.locator("#facultyTable tbody tr").all_text_contents()
        print(f"  Total faculty rows loaded: {len(rows)}")
        assert any("+91 9600008480" in r for r in rows), "Expected HOD_MATHU phone +91 9600008480 not found in rows!"

        # Screenshot 1: Faculty Table with Mobile Number Column
        shot1_path = os.path.join(ARTIFACT_DIR, "01_faculty_table_with_mobile_column.png")
        await page.screenshot(path=shot1_path, full_page=False)
        print(f"  [Saved Screenshot 1] -> {shot1_path}")

        # Crop Table Header and Top Rows
        table_el = page.locator("#facultyTable")
        t_box = await table_el.bounding_box()
        if t_box:
            im = Image.open(shot1_path)
            crop_box = (
                max(0, int(t_box["x"]) - 10),
                max(0, int(t_box["y"]) - 10),
                min(im.width, int(t_box["x"] + t_box["width"]) + 10),
                min(im.height, int(t_box["y"] + min(t_box["height"], 340)) + 10)
            )
            cropped = im.crop(crop_box)
            crop1_path = os.path.join(ARTIFACT_DIR, "crop_01_faculty_table_mobile_column.png")
            cropped.save(crop1_path)
            print(f"  [Saved Crop 1] -> {crop1_path}")

        # Step 4: Open Edit Faculty Modal for FAC02
        print("\n[Step 4] Opening Edit Faculty Modal for FAC02...")
        # Find edit button in the row containing FAC02
        fac02_row = page.locator("#facultyTable tbody tr", has_text="FAC02")
        edit_btn = fac02_row.locator("button[title='Edit Faculty']")
        await edit_btn.click()
        await page.wait_for_selector("#editFacultyForm", timeout=5000)
        print("  Edit Faculty modal opened.")

        # Verify Phone field in Edit Modal
        phone_label = await page.locator("label:has-text('Mobile Number / Phone')").is_visible()
        assert phone_label, "Mobile Number / Phone label not found in edit modal!"
        phone_input = page.locator("#editFacPhone")
        assert await phone_input.is_visible(), "#editFacPhone input is not visible!"

        # Screenshot 2: Edit Faculty Modal
        shot2_path = os.path.join(ARTIFACT_DIR, "02_faculty_edit_modal_with_phone_input.png")
        await page.screenshot(path=shot2_path, full_page=False)
        print(f"  [Saved Screenshot 2] -> {shot2_path}")

        # Crop Modal Form
        modal_content = page.locator("#adminModal .modal-card")
        m_box = await modal_content.bounding_box()
        if m_box:
            im = Image.open(shot2_path)
            crop_box = (
                max(0, int(m_box["x"]) - 10),
                max(0, int(m_box["y"]) - 10),
                min(im.width, int(m_box["x"] + m_box["width"]) + 10),
                min(im.height, int(m_box["y"] + m_box["height"]) + 10)
            )
            cropped = im.crop(crop_box)
            crop2_path = os.path.join(ARTIFACT_DIR, "crop_02_edit_faculty_modal_phone.png")
            cropped.save(crop2_path)
            print(f"  [Saved Crop 2] -> {crop2_path}")

        # Step 5: Enter Mobile Number and Save
        test_mobile = "+91 98765 43212"
        print(f"\n[Step 5] Entering new mobile number: {test_mobile}...")
        await phone_input.fill(test_mobile)
        await page.wait_for_timeout(300)

        # Submit form
        save_btn = page.locator("#editFacultyForm button[type='submit']")
        await save_btn.click()
        print("  Submitted Edit Faculty Form. Waiting for modal to close...")
        await page.wait_for_selector("#adminModal", state="hidden", timeout=8000)
        await page.wait_for_timeout(1500)

        # Step 6: Verify Updated Row in Table
        print("\n[Step 6] Verifying updated row in Faculty Table...")
        fac02_row_updated = page.locator("#facultyTable tbody tr", has_text="FAC02")
        fac02_row_text = await fac02_row_updated.text_content()
        print(f"  FAC02 Row Content: {fac02_row_text}")
        assert test_mobile in fac02_row_text, f"Updated mobile {test_mobile} not found in FAC02 row!"

        # Screenshot 3: Table with Updated Mobile Number for FAC02
        shot3_path = os.path.join(ARTIFACT_DIR, "03_faculty_row_updated_with_phone.png")
        await page.screenshot(path=shot3_path, full_page=False)
        print(f"  [Saved Screenshot 3] -> {shot3_path}")

        # Crop Updated Row
        row_box = await fac02_row_updated.bounding_box()
        if row_box:
            im = Image.open(shot3_path)
            crop_box = (
                max(0, int(row_box["x"]) - 10),
                max(0, int(row_box["y"]) - 15),
                min(im.width, int(row_box["x"] + row_box["width"]) + 10),
                min(im.height, int(row_box["y"] + row_box["height"]) + 15)
            )
            cropped = im.crop(crop_box)
            crop3_path = os.path.join(ARTIFACT_DIR, "crop_03_updated_faculty_row.png")
            cropped.save(crop3_path)
            print(f"  [Saved Crop 3] -> {crop3_path}")

        # Step 7: Test Real-Time Search by Mobile Number
        print(f"\n[Step 7] Testing real-time search by mobile number '{test_mobile}'...")
        search_input = page.locator("#facultySearch")
        await search_input.fill("98765 43212")
        await page.wait_for_timeout(600)

        visible_rows = await page.locator("#facultyTable tbody tr").all_text_contents()
        print(f"  Rows matching '98765 43212': {len(visible_rows)}")
        assert len(visible_rows) == 1, f"Expected exactly 1 matching row, found {len(visible_rows)}"
        assert "FAC02" in visible_rows[0], "Matching row is not FAC02"
        print(f"  Matching Row: {visible_rows[0].strip()}")

        # Screenshot 4: Search Result by Mobile
        shot4_path = os.path.join(ARTIFACT_DIR, "04_faculty_search_by_mobile.png")
        await page.screenshot(path=shot4_path, full_page=False)
        print(f"  [Saved Screenshot 4] -> {shot4_path}")

        # Clear search
        await search_input.fill("")
        await page.wait_for_timeout(600)

        # Step 8: Verify Persistence Across Hard Browser Reload
        print("\n[Step 8] Testing persistence across page reload...")
        await page.reload(wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.evaluate("switchTab('faculty')")
        await page.wait_for_selector("#tab-faculty.active", timeout=6000)
        await page.wait_for_timeout(1500)

        fac02_row_reloaded = page.locator("#facultyTable tbody tr", has_text="FAC02")
        reloaded_text = await fac02_row_reloaded.text_content()
        print(f"  FAC02 Row after reload: {reloaded_text.strip()}")
        assert test_mobile in reloaded_text, "Mobile number did not persist after reload!"

        # Screenshot 5: Persistence after reload
        shot5_path = os.path.join(ARTIFACT_DIR, "05_faculty_mobile_persisted_after_reload.png")
        await page.screenshot(path=shot5_path, full_page=False)
        print(f"  [Saved Screenshot 5] -> {shot5_path}")

        # Step 9: Open "Add Faculty Member" Modal and Verify Phone Field
        print("\n[Step 9] Checking 'Add Faculty Member' modal...")
        await page.locator("#btnAddFaculty").click()
        await page.wait_for_selector("#createFacultyForm", timeout=5000)

        add_phone_label = await page.locator("#createFacultyForm label:has-text('Mobile Number / Phone')").is_visible()
        assert add_phone_label, "Mobile Number / Phone label not found in Add Faculty modal!"
        assert await page.locator("#facPhone").is_visible(), "#facPhone input is not visible!"

        # Screenshot 6: Add Faculty Modal
        shot6_path = os.path.join(ARTIFACT_DIR, "06_add_faculty_modal_with_mobile_field.png")
        await page.screenshot(path=shot6_path, full_page=False)
        print(f"  [Saved Screenshot 6] -> {shot6_path}")

        # Close modal
        await page.click("#createFacultyForm button[type='button']:has-text('Cancel')")
        await page.wait_for_selector("#adminModal", state="hidden", timeout=5000)

        await browser.close()
        print("\n=== ALL REAL APPLICATION UI CHECKS PASSED PERFECTLY ===")

if __name__ == "__main__":
    asyncio.run(main())

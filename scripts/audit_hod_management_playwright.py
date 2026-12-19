import os
import sys
import time
import requests
from playwright.sync_api import sync_playwright

SCREENSHOTS_DIR = os.path.abspath("report/screenshots_hod_audit")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"

def run_hod_audit():
    print("=== STEP 0: Obtain Admin Bearer Token ===", flush=True)
    res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    })
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    token_data = res.json()
    admin_token = token_data["access_token"]
    print(f"Admin token obtained successfully: {admin_token[:15]}...", flush=True)

    print("=== LAUNCHING PLAYWRIGHT CHROME SESSION ===", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 960})
        page = context.new_page()

        # Step 1: Open Admin Panel and set authentication token
        print("\n[Step 1] Loading Admin Panel with Bearer Token...", flush=True)
        page.goto(f"{BASE_URL}/admin#hod-management", wait_until="domcontentloaded", timeout=15000)
        page.evaluate(f"""
            localStorage.setItem('access_token', '{admin_token}');
            localStorage.setItem('token', '{admin_token}');
            document.cookie = 'am_token={admin_token}; path=/; max-age=86400; SameSite=Lax';
            document.cookie = 'attendance_session={admin_token}; path=/; max-age=86400; SameSite=Lax';
        """)
        page.reload(wait_until="networkidle", timeout=15000)
        time.sleep(2)

        # Ensure we are on hod-management tab
        page.evaluate("switchTab('hod-management'); loadHodManagementTab();")
        time.sleep(2)

        # Step 2: Verify HOD Accounts Table loaded
        print("\n[Step 2] Verifying HOD accounts table...", flush=True)
        page.wait_for_selector("#hodAccountsTable tbody tr", timeout=10000)
        
        # Check table contents
        table_html = page.inner_html("#hodAccountsTable tbody")
        assert "Loading HOD accounts..." not in table_html, "BUG: Still showing infinite loading spinner!"
        assert "Dr. A. Meenakshi" in table_html or "hod_cse" in table_html, "Expected Dr. A. Meenakshi in table"
        assert "madhu" in table_html or "hods" in table_html, "Expected madhu in table"
        print("  -> Table loaded successfully with real HOD records. No infinite spinner!", flush=True)

        shot1 = os.path.join(SCREENSHOTS_DIR, "01_hod_accounts_table_populated.png")
        page.screenshot(path=shot1, full_page=False)
        print(f"  -> Captured: {shot1}", flush=True)

        # Step 3: Check Department Filter
        print("\n[Step 3] Checking Department Filter options...", flush=True)
        dept_options = page.evaluate("""
            Array.from(document.querySelectorAll('#hodDeptFilter option')).map(o => o.value)
        """)
        print(f"  -> Department filter options: {dept_options}", flush=True)
        assert len(dept_options) > 2, "Expected multiple department options including institutional depts"
        assert "CSE Cyber Security" in dept_options, "CSE Cyber Security should be present"
        assert any(d in dept_options for d in ["I Year", "II Year", "III Year", "Main Campus"]), "Institutional departments should be present"
        print("  -> Department filter correctly includes institutional departments!", flush=True)

        # Step 4: Test Department Filtering (Select a dept with 0 HODs to verify empty state)
        print("\n[Step 4] Testing Department Filter empty state...", flush=True)
        zero_dept = next((d for d in dept_options if d and d not in ["CSE Cyber Security", "II Year CSE Cyber Security"]), "I Year")
        page.select_option("#hodDeptFilter", zero_dept)
        time.sleep(1)
        empty_html = page.inner_html("#hodAccountsTable tbody")
        print(f"  -> Filtered by '{zero_dept}', result text: {page.inner_text('#hodAccountsTable tbody').strip()}", flush=True)
        assert "No HOD accounts match the selected filters" in empty_html, "Expected filter empty state message"

        shot2 = os.path.join(SCREENSHOTS_DIR, "02_hod_department_filter_empty_state.png")
        page.screenshot(path=shot2, full_page=False)
        print(f"  -> Captured: {shot2}", flush=True)

        # Reset department filter to All Departments
        page.select_option("#hodDeptFilter", "")
        time.sleep(1)
        table_html_restored = page.inner_html("#hodAccountsTable tbody")
        assert "Dr. A. Meenakshi" in table_html_restored, "Records should be restored after clearing filter"
        print("  -> Filter reset to All Departments successfully.", flush=True)

        # Step 5: Test Search Filter
        print("\n[Step 5] Testing Search Filter...", flush=True)
        page.fill("#hodSearchInput", "Meenakshi")
        time.sleep(1)
        search_html = page.inner_html("#hodAccountsTable tbody")
        assert "Dr. A. Meenakshi" in search_html, "Search for Meenakshi should match"
        assert "madhu" not in search_html, "Search for Meenakshi should not match madhu"
        print("  -> Search matches Dr. A. Meenakshi specifically.", flush=True)

        shot3 = os.path.join(SCREENSHOTS_DIR, "03_hod_search_filter_active.png")
        page.screenshot(path=shot3, full_page=False)
        print(f"  -> Captured: {shot3}", flush=True)

        # Test non-matching search
        page.fill("#hodSearchInput", "nomatchingaccountxyz")
        time.sleep(1)
        no_match_html = page.inner_html("#hodAccountsTable tbody")
        assert "No HOD accounts match the selected filters" in no_match_html
        print("  -> Non-matching search shows appropriate empty state message.", flush=True)

        # Clear search
        page.fill("#hodSearchInput", "")
        time.sleep(1)

        # Step 6: Test Provision HOD Modal
        print("\n[Step 6] Testing Provision HOD modal...", flush=True)
        page.click("button:has-text('Provision HOD')")
        time.sleep(1)
        page.wait_for_selector("#createHodForm", timeout=5000)
        assert page.is_visible("#newHodName"), "Full name input visible"
        assert page.is_visible("#newHodEmpId"), "Employee ID input visible"
        assert page.is_visible("#newHodUsername"), "Username input visible"
        assert page.is_visible("#newHodDeptSelect"), "Department scope dropdown visible"
        assert page.is_visible("#newHodDeptCustom"), "Department custom input visible"
        assert page.is_visible("#newHodAutoPw"), "Auto password checkbox visible"

        modal_dept_options = page.evaluate("""
            Array.from(document.querySelectorAll('#newHodDeptSelect option')).map(o => o.value)
        """)
        print(f"  -> Provision modal department options: {modal_dept_options}", flush=True)

        shot4 = os.path.join(SCREENSHOTS_DIR, "04_provision_hod_modal.png")
        page.screenshot(path=shot4, full_page=False)
        print(f"  -> Captured: {shot4}", flush=True)

        # Close modal
        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Provision modal verified and closed.", flush=True)

        # Step 7: Test Edit HOD Modal
        print("\n[Step 7] Testing Edit HOD modal...", flush=True)
        edit_btn = page.locator("#hodAccountsTable button[title='Edit Details']").first
        edit_btn.click()
        time.sleep(1.5)
        page.wait_for_selector("#editHodForm", timeout=5000)
        assert page.is_visible("#editHodFullName"), "Edit Full Name input visible"
        assert page.is_visible("#editHodDepartment"), "Edit Department input visible"

        shot5 = os.path.join(SCREENSHOTS_DIR, "05_edit_hod_modal.png")
        page.screenshot(path=shot5, full_page=False)
        print(f"  -> Captured: {shot5}", flush=True)

        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Edit modal verified and closed.", flush=True)

        # Step 8: Test Reassign Department Modal
        print("\n[Step 8] Testing Reassign Department modal...", flush=True)
        reassign_btn = page.locator("#hodAccountsTable button[title='Reassign Department']").first
        reassign_btn.click()
        time.sleep(1.5)
        page.wait_for_selector("#reassignDeptForm", timeout=5000)
        assert page.is_visible("#reassignDeptInput"), "Reassign department input visible"
        assert page.is_visible("#reassignDeptSelect"), "Reassign department select dropdown visible"

        shot6 = os.path.join(SCREENSHOTS_DIR, "06_reassign_department_modal.png")
        page.screenshot(path=shot6, full_page=False)
        print(f"  -> Captured: {shot6}", flush=True)

        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Reassign modal verified and closed.", flush=True)

        # Step 9: Test Deactivate Confirmation Dialog
        print("\n[Step 9] Testing Deactivate Confirmation dialog...", flush=True)
        deact_btn = page.locator("#hodAccountsTable button[title*='Deactivate']").first
        deact_btn.click()
        time.sleep(1)
        page.wait_for_selector("#btnConfirmHodToggle", timeout=5000)
        modal_text = page.inner_text("#adminModal")
        assert "Access will be revoked immediately" in modal_text, "Expected revocation warning text"
        print("  -> Deactivate confirmation dialog shows security revocation warning.", flush=True)

        shot7 = os.path.join(SCREENSHOTS_DIR, "07_confirm_deactivate_hod_modal.png")
        page.screenshot(path=shot7, full_page=False)
        print(f"  -> Captured: {shot7}", flush=True)

        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Deactivate modal canceled safely.", flush=True)

        # Step 10: Test Delete Confirmation Dialog
        print("\n[Step 10] Testing Delete Confirmation dialog...", flush=True)
        del_btn = page.locator("#hodAccountsTable button[title='Delete HOD Account']").first
        del_btn.click()
        time.sleep(2)
        page.wait_for_selector("#adminModal", timeout=5000)
        del_modal_text = page.inner_text("#adminModal")
        print(f"  -> Account Deletion Dialog opened: {del_modal_text[:120]}...", flush=True)

        shot8 = os.path.join(SCREENSHOTS_DIR, "08_delete_hod_account_dialog.png")
        page.screenshot(path=shot8, full_page=False)
        print(f"  -> Captured: {shot8}", flush=True)

        # Close deletion dialog safely
        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Delete dialog safely canceled.", flush=True)

        # Step 11: Test Reset Password Dialog
        print("\n[Step 11] Testing Reset Password dialog...", flush=True)
        pw_btn = page.locator("#hodAccountsTable button[title='Reset Password']").first
        pw_btn.click()
        time.sleep(1.5)
        page.wait_for_selector("#resetUserPwForm", timeout=5000)
        print("  -> Reset Password dialog opened successfully.", flush=True)

        shot9 = os.path.join(SCREENSHOTS_DIR, "09_reset_password_modal.png")
        page.screenshot(path=shot9, full_page=False)
        print(f"  -> Captured: {shot9}", flush=True)

        page.evaluate("closeAdminModal();")
        time.sleep(1)
        print("  -> Reset Password dialog closed.", flush=True)

        # Step 12: Test Refresh Button
        print("\n[Step 12] Testing Refresh button...", flush=True)
        refresh_btn = page.locator("button:has-text('Refresh')").first
        refresh_btn.click()
        time.sleep(1.5)
        table_html_after_refresh = page.inner_html("#hodAccountsTable tbody")
        assert "Loading HOD accounts..." not in table_html_after_refresh
        assert "Dr. A. Meenakshi" in table_html_after_refresh
        print("  -> Refresh button cleanly reloads accounts table without getting stuck in spinner.", flush=True)

        shot10 = os.path.join(SCREENSHOTS_DIR, "10_after_refresh_clean_state.png")
        page.screenshot(path=shot10, full_page=False)
        print(f"  -> Captured: {shot10}", flush=True)

        browser.close()

    print("\n=== ALL HOD MANAGEMENT VISUAL AND FUNCTIONAL TESTS PASSED! ===", flush=True)

if __name__ == "__main__":
    run_hod_audit()

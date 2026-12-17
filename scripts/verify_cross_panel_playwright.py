import os
import time
import requests
from playwright.sync_api import sync_playwright

SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"

def run_verification():
    print("=== STEP 0: Obtain Admin Bearer Token ===", flush=True)
    res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    })
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    admin_token = res.json()["access_token"]
    print("Admin token obtained.", flush=True)

    print("=== LAUNCHING PLAYWRIGHT CHROME SESSION ===", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # -------------------------------------------------------------
        # STEP 1: Super Admin Login & Dashboard
        # -------------------------------------------------------------
        print("\n[Step 1] Loading Super Admin Panel with Token...", flush=True)
        page.goto(f"{BASE_URL}/admin", wait_until="domcontentloaded", timeout=15000)
        page.evaluate(f"localStorage.setItem('access_token', '{admin_token}'); localStorage.setItem('token', '{admin_token}');")
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)

        shot1 = os.path.join(SCREENSHOTS_DIR, "01_super_admin_dashboard.png")
        page.screenshot(path=shot1)
        print(f"  -> Captured: {shot1}", flush=True)

        # -------------------------------------------------------------
        # STEP 2: Verify HOD Management Tab
        # -------------------------------------------------------------
        print("\n[Step 2] Navigating to HOD Management Tab...", flush=True)
        page.evaluate("switchTab('hod-management'); loadHodManagementTab();")
        time.sleep(3)
        shot2 = os.path.join(SCREENSHOTS_DIR, "02_hod_management_tab.png")
        page.screenshot(path=shot2)
        print(f"  -> Captured: {shot2}", flush=True)

        body_text = page.inner_text("body")
        has_meenakshi = "Meenakshi" in body_text or "hod_cse" in body_text
        print(f"  -> Official HOD (Dr. A. Meenakshi) visible in table: {has_meenakshi}", flush=True)

        # Click Deletion diagnostics on HOD
        del_btn = page.query_selector("#hodAccountsTableBody button.btn-outline-danger, #hodAccountsTableBody button[onclick*='promptDeleteHodAccount']")
        if del_btn:
            print("  -> Clicking HOD Safe Deletion button to open proactive diagnostics modal...", flush=True)
            del_btn.click()
            time.sleep(1.5)
            shot3 = os.path.join(SCREENSHOTS_DIR, "03_hod_safe_deletion_modal.png")
            page.screenshot(path=shot3)
            print(f"  -> Captured: {shot3}", flush=True)
            # Dismiss modal
            page.evaluate("const m = document.getElementById('deleteHodModal'); if (m) { $(m).modal('hide'); }")
            time.sleep(1)

        # -------------------------------------------------------------
        # STEP 3: Verify Principal Management Tab
        # -------------------------------------------------------------
        print("\n[Step 3] Navigating to Principal Management Tab...", flush=True)
        page.evaluate("switchTab('principal-management'); loadPrincipalManagementTab();")
        time.sleep(3)
        shot4 = os.path.join(SCREENSHOTS_DIR, "04_principal_management_tab.png")
        page.screenshot(path=shot4)
        print(f"  -> Captured: {shot4}", flush=True)

        body_text = page.inner_text("body")
        has_ramanathan = "Ramanathan" in body_text or "principal" in body_text
        print(f"  -> Official Principal (Dr. K. S. Ramanathan) visible in table: {has_ramanathan}", flush=True)

        # -------------------------------------------------------------
        # STEP 4: Verify Support Tickets Tab & Filter
        # -------------------------------------------------------------
        print("\n[Step 4] Navigating to Support Tickets Tab...", flush=True)
        page.evaluate("switchTab('support-tickets'); loadSupportTicketsTab();")
        time.sleep(3)
        shot5 = os.path.join(SCREENSHOTS_DIR, "05_support_tickets_inbox.png")
        page.screenshot(path=shot5)
        print(f"  -> Captured: {shot5}", flush=True)

        body_text = page.inner_text("body")
        has_ticket = "PRIN-2026-00011" in body_text or "Semester Examination" in body_text
        print(f"  -> Ticket PRIN-2026-00011 visible in Support Inbox: {has_ticket}", flush=True)

        # Filter by role
        if page.query_selector("#ticketRoleFilter"):
            page.select_option("#ticketRoleFilter", "PRINCIPAL")
            time.sleep(1)
            shot6 = os.path.join(SCREENSHOTS_DIR, "06_support_tickets_filtered_principal.png")
            page.screenshot(path=shot6)
            print(f"  -> Captured: {shot6}", flush=True)

        # Open ticket modal
        print("  -> Opening Support Ticket Detail Thread Modal for PRIN-2026-00011...", flush=True)
        page.evaluate("if (typeof openSupportTicketModal === 'function') openSupportTicketModal(1);")
        time.sleep(2)
        shot7 = os.path.join(SCREENSHOTS_DIR, "07_support_ticket_thread_modal.png")
        page.screenshot(path=shot7)
        print(f"  -> Captured: {shot7}", flush=True)
        page.evaluate("const m = document.getElementById('supportTicketDetailModal'); if (m && typeof $ !== 'undefined') { $(m).modal('hide'); }")
        time.sleep(1)

        # -------------------------------------------------------------
        # STEP 5: Verify Timetable Bulk Import Tab
        # -------------------------------------------------------------
        print("\n[Step 5] Navigating to Bulk Import Tab...", flush=True)
        page.evaluate("switchTab('bulk-import');")
        time.sleep(3)
        shot8 = os.path.join(SCREENSHOTS_DIR, "08_timetable_bulk_import.png")
        page.screenshot(path=shot8)
        print(f"  -> Captured: {shot8}", flush=True)

        browser.close()
        print("\n=== PLAYWRIGHT RUN COMPLETED SUCCESSFULLY ===", flush=True)

if __name__ == "__main__":
    run_verification()

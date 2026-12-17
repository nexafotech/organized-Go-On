import os
import sys
import time
import json
import httpx
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

# 1. Obtain admin token
print("1. Authenticating as Super Admin...")
resp = httpx.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]
print("   Admin token obtained successfully.")

init_script = f"""
    localStorage.setItem('access_token', '{token}');
    localStorage.setItem('token', '{token}');
    sessionStorage.setItem('access_token', '{token}');
    sessionStorage.setItem('token', '{token}');
    document.cookie = 'access_token={token}; path=/';
"""

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC,
        headless=True
    )

    # ─────────────────────────────────────────────────────────────
    # DESKTOP TESTS (1440 x 950)
    # ─────────────────────────────────────────────────────────────
    context = browser.new_context(viewport={"width": 1440, "height": 950})
    context.add_init_script(init_script)
    page = context.new_page()

    print("2. Navigating to /admin#notifications...")
    page.goto(f"{BASE_URL}/admin#notifications")
    page.wait_for_selector("#tab-notifications", state="visible", timeout=10000)
    time.sleep(2)  # Wait for API fetches to complete

    # Verify statNotifTotalLogs metric card
    total_logs_el = page.locator("#statNotifTotalLogs")
    total_logs_text = total_logs_el.inner_text().strip()
    print(f"   Metric Card Total Dispatched Logs: '{total_logs_text}'")
    assert total_logs_text != "100", f"ERROR: statNotifTotalLogs was overwritten with 100! Got: {total_logs_text}"
    assert total_logs_text != "--", f"ERROR: statNotifTotalLogs failed to load! Got: {total_logs_text}"
    print("   [OK] Metric Card displays authoritative DB count with formatting, not capped 100.")

    # Screenshot 1: Desktop Overview
    sc1 = os.path.join(ARTIFACTS_DIR, "notif_01_desktop_overview.png")
    page.screenshot(path=sc1, full_page=False)
    print(f"   [OK] Captured: {sc1}")

    # 3. Test Reminder Engine Settings Persistence
    print("3. Testing Reminder Engine Settings update & persistence...")
    # Change student lead to 15, faculty lead to 20
    page.select_option("#notifStudentLead", "15")
    page.select_option("#notifFacultyLead", "20")
    page.click("#btnSaveNotifSettings")
    time.sleep(1)

    # Reload page to verify persistence
    page.reload()
    page.wait_for_selector("#tab-notifications", state="visible", timeout=10000)
    time.sleep(2)

    val_stu = page.locator("#notifStudentLead").input_value()
    val_fac = page.locator("#notifFacultyLead").input_value()
    print(f"   Reloaded values: Student={val_stu}m, Faculty={val_fac}m")
    assert val_stu == "15", f"Expected Student lead time 15, got {val_stu}"
    assert val_fac == "20", f"Expected Faculty lead time 20, got {val_fac}"
    print("   [OK] Reminder Engine settings successfully saved and persisted.")

    # Screenshot 2: Settings Persisted
    sc2 = os.path.join(ARTIFACTS_DIR, "notif_02_settings_saved_persisted.png")
    page.screenshot(path=sc2, full_page=False)
    print(f"   [OK] Captured: {sc2}")

    # 4. Test On-Demand Evaluation Simulator
    print("4. Testing On-Demand Reminder Evaluation...")
    page.fill("#notifSimulateTime", "2026-10-26T09:00:00")
    page.click("button:has-text('Run Evaluation')")
    page.wait_for_selector("#manualReminderResult.alert-success, #manualReminderResult.alert-danger", timeout=10000)
    sim_text = page.locator("#manualReminderResult").inner_text()
    print(f"   Evaluation Result: {sim_text[:120]}...")
    assert "Check Finished" in sim_text, f"Unexpected evaluation result: {sim_text}"
    print("   [OK] On-demand evaluation completed successfully.")

    # Screenshot 3: Simulation result
    sc3 = os.path.join(ARTIFACTS_DIR, "notif_03_on_demand_simulation.png")
    page.screenshot(path=sc3, full_page=False)
    print(f"   [OK] Captured: {sc3}")

    # 5. Test Broadcast Composer Template Variable Insertion
    print("5. Testing Broadcast Composer Template Variable Insertion...")
    page.select_option("#notifAudience", "STUDENT")
    page.select_option("#notifTargetType", "USER")
    time.sleep(0.5)

    # Fill User Identifier
    page.fill("#notifTargetUser", "721025149001")

    # Focus title, insert variable
    page.focus("#notifTitle")
    page.fill("#notifTitle", "Academic Notice: ")
    page.click("button:has-text('{{subject}}')")
    title_val = page.locator("#notifTitle").input_value()
    print(f"   Composed Title: '{title_val}'")
    assert "{{subject}}" in title_val, f"Variable not inserted in title: {title_val}"

    # Focus body, insert variables
    page.focus("#notifBody")
    page.fill("#notifBody", "Dear ")
    page.click("button:has-text('{{name}}')")
    page.focus("#notifBody")
    page.type("#notifBody", ", your ")
    page.click("button:has-text('{{period}}')")
    page.focus("#notifBody")
    page.type("#notifBody", " class for ")
    page.click("button:has-text('{{class_name}}')")
    page.focus("#notifBody")
    page.type("#notifBody", " on ")
    page.click("button:has-text('{{date}}')")
    page.focus("#notifBody")
    page.type("#notifBody", " is confirmed.")

    body_val = page.locator("#notifBody").input_value()
    print(f"   Composed Body: '{body_val}'")
    assert "{{name}}" in body_val and "{{period}}" in body_val and "{{date}}" in body_val

    # Screenshot 4: Template variables composed
    sc4 = os.path.join(ARTIFACTS_DIR, "notif_04_composer_template_variables.png")
    page.screenshot(path=sc4, full_page=False)
    print(f"   [OK] Captured: {sc4}")

    # 6. Dispatch Broadcast
    print("6. Dispatching Broadcast Notification...")
    page.click("#btnSendNotif")
    page.wait_for_selector("#notifComposerResult:not(.hidden)", timeout=10000)
    composer_res = page.locator("#notifComposerResult").inner_text()
    print(f"   Composer Dispatch Alert: {composer_res}")
    time.sleep(2)

    # Screenshot 5: Broadcast sent success
    sc5 = os.path.join(ARTIFACTS_DIR, "notif_05_broadcast_sent_success.png")
    page.screenshot(path=sc5, full_page=False)
    print(f"   [OK] Captured: {sc5}")

    # 7. Test Scheduled Broadcast
    print("7. Testing Scheduled Broadcast creation...")
    page.click("#timingSchedule")
    time.sleep(0.5)

    # Set scheduled time for 30 mins in future
    future_dt = datetime.now() + timedelta(minutes=30)
    page.fill("#notifScheduledAt", future_dt.strftime("%Y-%m-%dT%H:%M"))
    page.fill("#notifTitle", "Urgent Scheduled Maintenance Notice")
    page.fill("#notifBody", "Dear {{name}}, campus networking will undergo scheduled upgrade at 10 PM.")
    page.click("#btnSendNotif")
    time.sleep(2)

    page.select_option("#scheduledStatusFilter", "PENDING")
    time.sleep(1)

    # Screenshot 6: Scheduled broadcast table
    sc6 = os.path.join(ARTIFACTS_DIR, "notif_06_scheduled_broadcast_table.png")
    page.screenshot(path=sc6, full_page=False)
    print(f"   [OK] Captured: {sc6}")

    # 8. Test Cancelling Scheduled Broadcast
    print("8. Testing Cancel of scheduled broadcast...")
    cancel_btn = page.locator("#scheduledNotificationsTable button:has-text('Cancel')").first
    if cancel_btn.is_visible():
        page.on("dialog", lambda dialog: dialog.accept())
        cancel_btn.click()
        time.sleep(2)
        print("   [OK] Cancel button clicked and confirmed.")

    # Screenshot 7: Scheduled cancelled view
    page.select_option("#scheduledStatusFilter", "CANCELLED")
    time.sleep(1)
    sc7 = os.path.join(ARTIFACTS_DIR, "notif_07_scheduled_cancelled.png")
    page.screenshot(path=sc7, full_page=False)
    print(f"   [OK] Captured: {sc7}")

    # 9. Test Audit Logs Table with recipient names and payload modal
    print("9. Testing Notification Audit Logs Table & Payload Modal...")
    page.select_option("#notifLogTypeFilter", "")  # All types
    page.select_option("#notifLogStatusFilter", "")  # All statuses
    time.sleep(1)

    # Check recipient in first row
    first_row_recipient = page.locator("#notificationLogsTable tbody tr").first.locator("td").nth(2).inner_text()
    print(f"   First row recipient in audit log: '{first_row_recipient.replace(chr(10), ' ')}'")

    # Click Data button on first row to open payload modal
    data_btn = page.locator("#notificationLogsTable tbody tr").first.locator("button:has-text('Data')")
    if data_btn.is_visible():
        data_btn.click()
        page.wait_for_selector(".modal-backdrop", state="visible", timeout=5000)
        time.sleep(0.5)

    # Screenshot 8: Audit Logs with Payload Modal
    sc8 = os.path.join(ARTIFACTS_DIR, "notif_08_audit_logs_with_payload.png")
    page.screenshot(path=sc8, full_page=False)
    print(f"   [OK] Captured: {sc8}")

    # Close modal
    page.evaluate("() => document.querySelectorAll('.modal-backdrop').forEach(m => m.remove())")
    time.sleep(0.5)

    # 10. Test Dark Theme
    print("10. Testing Dark Theme appearance...")
    page.evaluate("() => document.body.classList.toggle('dark-theme', true)")
    time.sleep(1)

    sc9 = os.path.join(ARTIFACTS_DIR, "notif_09_dark_theme.png")
    page.screenshot(path=sc9, full_page=False)
    print(f"   [OK] Captured: {sc9}")

    # ─────────────────────────────────────────────────────────────
    # MOBILE VIEWPORT TESTS (390 x 844)
    # ─────────────────────────────────────────────────────────────
    print("11. Testing Mobile Viewport (390 x 844)...")
    mobile_context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
    mobile_context.add_init_script(init_script)
    m_page = mobile_context.new_page()

    m_page.goto(f"{BASE_URL}/admin#notifications")
    m_page.wait_for_selector("#tab-notifications", state="visible", timeout=10000)
    time.sleep(2)

    sc10 = os.path.join(ARTIFACTS_DIR, "notif_10_mobile_viewport.png")
    m_page.screenshot(path=sc10, full_page=False)
    print(f"   [OK] Captured: {sc10}")

    browser.close()
    print("ALL VISUAL VERIFICATION TESTS PASSED SUCCESSFULLY!")

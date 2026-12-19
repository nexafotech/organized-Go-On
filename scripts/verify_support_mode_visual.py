import os, sys, time, json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
API_URL = "http://127.0.0.1:8000"
LOCAL_SHOTS_DIR = os.path.abspath("reports/screenshots_support_mode")
os.makedirs(LOCAL_SHOTS_DIR, exist_ok=True)

# 1. Obtain admin token
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Admin login failed: {resp.text}"
token = resp.json()["access_token"]
print("Admin token obtained.")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" and "favicon" not in msg.text else None)

    print("Opening /admin...")
    page.goto(f"{BASE_URL}/admin", wait_until="networkidle")

    # Set auth tokens in localStorage and cookies
    page.evaluate(f"""(tok) => {{
        localStorage.setItem('access_token', tok);
        localStorage.setItem('token', tok);
        sessionStorage.setItem('token', tok);
        document.cookie = `am_token=${{tok}}; path=/; max-age=86400; SameSite=Lax`;
    }}""", token)

    page.reload(wait_until="networkidle")
    time.sleep(3)

    # Clean any leftover support sessions in DB/storage first
    page.evaluate("() => { sessionStorage.removeItem('activeSupportSession'); }")

    # Navigate to Students Tab
    print("Navigating to Students tab...")
    page.evaluate("() => switchTab('students')")
    time.sleep(2)

    # Search for ABISHEK A
    search_input = page.locator("#studentSearch").first
    if search_input.is_visible():
        search_input.fill("ABISHEK")
        time.sleep(1)

    shot1 = os.path.join(LOCAL_SHOTS_DIR, "01_students_table_abishek.png")
    page.screenshot(path=shot1)
    print(f"Captured: {shot1}")

    # Find the Support Mode button on ABISHEK A's row
    support_btn = page.locator("button[title='Admin Support Mode']").first
    assert support_btn.is_visible(), "Support button for ABISHEK A not found!"

    # Open Modal
    support_btn.click()
    time.sleep(1)

    # Viewport 1: Desktop View
    shot2 = os.path.join(LOCAL_SHOTS_DIR, "02_modal_desktop_view.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}")

    # Viewport 2: Narrow/Mobile View (375x812)
    page.set_viewport_size({"width": 375, "height": 812})
    time.sleep(1)
    shot3 = os.path.join(LOCAL_SHOTS_DIR, "03_modal_narrow_view.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}")

    # Restore Desktop Viewport
    page.set_viewport_size({"width": 1440, "height": 900})
    time.sleep(1)

    # Test F (Regression): Test Cancel Button closes modal cleanly
    cancel_btn = page.locator("#btnCancelSupport").first
    cancel_btn.click()
    time.sleep(1)
    is_hidden = page.evaluate("() => document.getElementById('adminModal').classList.contains('hidden')")
    assert is_hidden, "Modal did not close on cancel!"
    shot9 = os.path.join(LOCAL_SHOTS_DIR, "09_modal_cancelled.png")
    page.screenshot(path=shot9)
    print(f"Captured: {shot9}")

    # Re-open modal
    support_btn.click()
    time.sleep(1)

    # Test A: Validation - Submit without password
    print("Testing Test A: Validation (Empty password)...")
    submit_btn = page.locator("#btnSubmitSupport").first
    submit_btn.click()
    time.sleep(1)
    alert_text = page.locator("#supportModalAlert").inner_text()
    print("Alert text on empty submit:", alert_text)
    assert "required" in alert_text.lower(), "Empty password validation alert not shown!"
    shot4 = os.path.join(LOCAL_SHOTS_DIR, "04_validation_empty_password.png")
    page.screenshot(path=shot4)
    print(f"Captured: {shot4}")

    # Test B: Incorrect credentials
    print("Testing Test B: Incorrect password...")
    pwd_input = page.locator("#adminReauthPassword").first
    pwd_input.fill("IncorrectAdminPass999!")
    reason_input = page.locator("#supportReason").first
    reason_input.fill("Support ticket audit test")
    submit_btn.click()
    time.sleep(2)
    err_alert = page.locator("#supportModalAlert").inner_text()
    print("Error alert on wrong password:", err_alert)
    assert "incorrect admin password" in err_alert.lower(), "Expected re-auth failure message!"
    shot5 = os.path.join(LOCAL_SHOTS_DIR, "05_incorrect_password_denied.png")
    page.screenshot(path=shot5)
    print(f"Captured: {shot5}")

    # Test C: Successful Entry
    print("Testing Test C: Successful entry with valid credentials...")
    pwd_input.fill("AdminPass123!")
    reason_input.fill("Audited timetable inspection for ABISHEK A (Ticket #1042)")
    submit_btn.click()
    time.sleep(3)

    # Confirm modal is closed and banner is visible
    modal_closed = page.evaluate("() => document.getElementById('adminModal').classList.contains('hidden')")
    banner_visible = page.evaluate("() => !document.getElementById('supportBanner').classList.contains('hidden')")
    desc_text = page.evaluate("() => document.getElementById('supportTargetDesc').innerText")
    timer_text = page.evaluate("() => document.getElementById('supportCountdown').innerText")
    print(f"Modal closed: {modal_closed}, Banner visible: {banner_visible}")
    print(f"Target description: '{desc_text}', Timer: '{timer_text}'")
    assert banner_visible, "Support mode banner is NOT visible!"
    assert "ABISHEK A" in desc_text, "Target student name missing from banner!"

    shot6 = os.path.join(LOCAL_SHOTS_DIR, "06_support_mode_active_banner.png")
    page.screenshot(path=shot6)
    print(f"Captured: {shot6}")

    # Test D: Read-only inspection workflow
    print("Testing Test D: View Target Data inspection...")
    view_data_btn = page.locator("#supportBanner button:has-text('View Target Data')").first
    view_data_btn.click()
    time.sleep(2)

    inspect_title = page.locator("#modalTitle").inner_text()
    print("Inspection modal title:", inspect_title)
    assert "ABISHEK A" in inspect_title, "Inspection modal title does not match target student!"

    shot7 = os.path.join(LOCAL_SHOTS_DIR, "07_support_mode_inspection_modal.png")
    page.screenshot(path=shot7)
    print(f"Captured: {shot7}")

    # Close inspection modal
    page.evaluate("() => closeAdminModal()")
    time.sleep(1)

    # Test E: Exit Support Mode
    print("Testing Test E: Exit Support Mode...")
    exit_btn = page.locator("#supportBanner button:has-text('Exit Support Mode')").first
    exit_btn.click()
    time.sleep(2)

    banner_hidden_after_exit = page.evaluate("() => document.getElementById('supportBanner').classList.contains('hidden')")
    session_cleared = page.evaluate("() => sessionStorage.getItem('activeSupportSession') === null")
    print(f"Banner hidden after exit: {banner_hidden_after_exit}, Storage cleared: {session_cleared}")
    assert banner_hidden_after_exit, "Banner was not hidden after exit!"
    assert session_cleared, "Session storage was not cleared after exit!"

    shot8 = os.path.join(LOCAL_SHOTS_DIR, "08_support_mode_ended.png")
    page.screenshot(path=shot8)
    print(f"Captured: {shot8}")

    # Check for unexpected console errors
    print("Console errors logged during test:", console_errors)
    browser.close()

print("Visual verification completed successfully!")

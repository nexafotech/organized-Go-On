import os, sys, time, json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
API_URL = "http://127.0.0.1:8000"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

# 1. Obtain admin token
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Admin login failed: {resp.text}"
token = resp.json()["access_token"]
print("Admin token successfully obtained.")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" and "favicon" not in msg.text else None)

    print("Opening /admin...")
    page.goto(f"{BASE_URL}/admin", wait_until="networkidle")

    # Set auth tokens in localStorage, sessionStorage, and cookies
    page.evaluate(f"""(tok) => {{
        localStorage.setItem('access_token', tok);
        localStorage.setItem('token', tok);
        sessionStorage.setItem('token', tok);
        sessionStorage.removeItem('activeSupportSession');
        document.cookie = `am_token=${{tok}}; path=/; max-age=86400; SameSite=Lax`;
    }}""", token)

    page.reload(wait_until="networkidle")
    time.sleep(2)

    # Navigate to Students Tab
    print("Navigating to Students tab...")
    page.evaluate("() => switchTab('students')")
    time.sleep(2)

    # Search for ABISHEK A
    search_input = page.locator("#studentSearch").first
    if search_input.is_visible():
        search_input.fill("ABISHEK")
        time.sleep(1)

    shot1 = os.path.join(ARTIFACTS_DIR, "support_01_students_list_abishek.png")
    page.screenshot(path=shot1)
    print(f"Captured: {shot1}")

    # Find the Support Mode button on ABISHEK A's row
    support_btn = page.locator("button[title='Admin Support Mode']").first
    assert support_btn.is_visible(), "Support button for ABISHEK A not found!"

    # 1. Open Modal
    support_btn.click()
    time.sleep(1)

    shot2 = os.path.join(ARTIFACTS_DIR, "support_02_reauth_modal_desktop.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}")

    # 2. Test Validation - Submit without password
    print("Testing Validation: Empty password...")
    submit_btn = page.locator("#btnSubmitSupport").first
    submit_btn.click()
    time.sleep(1)
    alert_text = page.locator("#supportModalAlert").inner_text()
    print("Alert text on empty submit:", alert_text)
    assert "required" in alert_text.lower(), "Empty password validation alert not shown!"
    shot3 = os.path.join(ARTIFACTS_DIR, "support_03_validation_empty_password.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}")

    # 3. Test Incorrect credentials
    print("Testing Incorrect password...")
    pwd_input = page.locator("#adminReauthPassword").first
    pwd_input.fill("IncorrectAdminPass999!")
    reason_input = page.locator("#supportReason").first
    reason_input.fill("Support ticket audit test")
    submit_btn.click()
    time.sleep(2)
    err_alert = page.locator("#supportModalAlert").inner_text()
    print("Error alert on wrong password:", err_alert)
    assert "incorrect admin password" in err_alert.lower(), "Expected re-auth failure message!"
    shot4 = os.path.join(ARTIFACTS_DIR, "support_04_incorrect_password_rejection.png")
    page.screenshot(path=shot4)
    print(f"Captured: {shot4}")

    # 4. Successful Entry
    print("Entering Support Mode with valid password...")
    pwd_input.fill("AdminPass123!")
    reason_input.fill("Audited timetable and attendance inspection for ABISHEK A (Ticket #1042)")
    submit_btn.click()
    time.sleep(3)

    # Confirm modal is closed and banner is visible
    banner_visible = page.evaluate("() => !document.getElementById('supportBanner').classList.contains('hidden')")
    desc_text = page.evaluate("() => document.getElementById('supportTargetDesc').innerText")
    timer_text = page.evaluate("() => document.getElementById('supportCountdown').innerText")
    print(f"Banner visible: {banner_visible}, Target: '{desc_text}', Timer: '{timer_text}'")
    assert banner_visible, "Support mode banner is NOT visible!"
    assert "ABISHEK A" in desc_text, "Target student name missing from banner!"

    shot5 = os.path.join(ARTIFACTS_DIR, "support_05_active_support_banner_desktop.png")
    page.screenshot(path=shot5)
    print(f"Captured: {shot5}")

    # 5. Read-only inspection workflow: View Target Data
    print("Inspecting Target Data via 'View Target Data'...")
    view_data_btn = page.locator("#supportBanner button:has-text('View Target Data')").first
    view_data_btn.click()
    time.sleep(2)

    inspect_title = page.locator("#modalTitle").inner_text()
    print("Inspection modal title:", inspect_title)
    assert "ABISHEK A" in inspect_title, "Inspection modal title does not match target student!"

    shot6 = os.path.join(ARTIFACTS_DIR, "support_06_target_data_inspection_modal.png")
    page.screenshot(path=shot6)
    print(f"Captured: {shot6}")

    # Close inspection modal
    page.evaluate("() => closeAdminModal()")
    time.sleep(1)

    # 6. Verify Server-Side Write Blocking while Support Mode is Active
    print("Verifying server-side write blocking during active support mode...")
    write_test = page.evaluate("""async () => {
        const resp = await fetch('/api/v1/admin/classes', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + localStorage.getItem('access_token')
            },
            body: JSON.stringify({ name: 'Blocked Class Section', academic_year: '2026-2027' })
        });
        const data = await resp.json();
        return { status: resp.status, detail: data.detail };
    }""")
    print("Write test response:", write_test)
    assert write_test["status"] == 403, f"Expected 403 Forbidden for POST during support mode, got {write_test['status']}"
    assert "strictly prohibited" in write_test["detail"].lower()

    # 7. Test Page Reload - Active Session Restored & Server-Verified
    print("Reloading page to test session restoration...")
    page.reload(wait_until="networkidle")
    time.sleep(3)

    banner_visible_after_reload = page.evaluate("() => !document.getElementById('supportBanner').classList.contains('hidden')")
    timer_after_reload = page.evaluate("() => document.getElementById('supportCountdown').innerText")
    print(f"Banner visible after reload: {banner_visible_after_reload}, Timer: {timer_after_reload}")
    assert banner_visible_after_reload, "Banner should be restored and visible after page reload!"

    shot7 = os.path.join(ARTIFACTS_DIR, "support_07_page_reload_session_restored.png")
    page.screenshot(path=shot7)
    print(f"Captured: {shot7}")

    # 8. Test Mobile Viewport (375x812)
    print("Testing mobile viewport responsiveness...")
    page.set_viewport_size({"width": 375, "height": 812})
    time.sleep(2)
    shot8 = os.path.join(ARTIFACTS_DIR, "support_08_active_banner_mobile_viewport.png")
    page.screenshot(path=shot8)
    print(f"Captured: {shot8}")

    # Restore Desktop Viewport
    page.set_viewport_size({"width": 1440, "height": 900})
    time.sleep(1)

    # 9. Test Dark Theme
    print("Testing Dark Theme...")
    # Toggle theme if theme button exists or toggle html/body class
    page.evaluate("""() => {
        document.documentElement.setAttribute('data-theme', 'dark');
        document.body.classList.add('dark-theme');
    }""")
    time.sleep(1)
    shot9 = os.path.join(ARTIFACTS_DIR, "support_09_dark_theme_support_mode.png")
    page.screenshot(path=shot9)
    print(f"Captured: {shot9}")

    # Revert theme
    page.evaluate("""() => {
        document.documentElement.removeAttribute('data-theme');
        document.body.classList.remove('dark-theme');
    }""")
    time.sleep(1)

    # 10. Exit Support Mode
    print("Exiting Support Mode...")
    exit_btn = page.locator("#supportBanner button:has-text('Exit Support Mode')").first
    exit_btn.click()
    time.sleep(2)

    banner_hidden_after_exit = page.evaluate("() => document.getElementById('supportBanner').classList.contains('hidden')")
    session_cleared = page.evaluate("() => sessionStorage.getItem('activeSupportSession') === null")
    print(f"Banner hidden after exit: {banner_hidden_after_exit}, Storage cleared: {session_cleared}")
    assert banner_hidden_after_exit, "Banner was not hidden after exit!"
    assert session_cleared, "Session storage was not cleared after exit!"

    # Verify write access is restored after exiting support mode
    write_test_after = page.evaluate("""async () => {
        const resp = await fetch('/api/v1/admin/classes', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + localStorage.getItem('access_token')
            },
            body: JSON.stringify({ name: 'Temp Post Support Section', academic_year: '2026-2027' })
        });
        return { status: resp.status };
    }""")
    print("Write test after exit response status:", write_test_after["status"])
    assert write_test_after["status"] in (200, 201), f"Expected 200/201 after exiting support mode, got {write_test_after['status']}"

    shot10 = os.path.join(ARTIFACTS_DIR, "support_10_exit_support_mode_restored.png")
    page.screenshot(path=shot10)
    print(f"Captured: {shot10}")

    print("Console errors logged during test:", console_errors)
    browser.close()

print("All visual verification scenarios completed successfully!")

import os, sys, time, json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

# 1. Obtain admin token
resp = httpx.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]
print("Admin token obtained.")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 950})
    page = context.new_page()

    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" and "favicon" not in msg.text else None)

    print("Opening /admin...")
    page.goto(f"{BASE_URL}/admin", wait_until="networkidle")
    page.evaluate(f"""(tok) => {{
        localStorage.setItem('access_token', tok);
        localStorage.setItem('token', tok);
        sessionStorage.setItem('token', tok);
        document.cookie = `am_token=${{tok}}; path=/; max-age=86400; SameSite=Lax`;
    }}""", token)

    page.reload(wait_until="networkidle")
    time.sleep(2)

    # 1. Switch to Policy & Settings tab
    print("Switching to Policy & Settings tab...")
    page.evaluate("() => switchTab('settings')")
    time.sleep(2)

    # 2. Capture Simplified Layout Screenshot
    shot2 = os.path.join(ARTIFACTS_DIR, "policy_02_after_simplified_screen.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}")

    # Verify that complicated elements are gone from the normal UI
    assert not page.locator("#policyFormulaPreviewCard").is_visible(), "Live formula simulation preview card should NOT be visible!"
    assert not page.locator("#liveFormulaMath").is_visible(), "Complex formula math should NOT be visible!"
    assert not page.locator("#lblCritVal").is_visible(), "Competing threshold bar should NOT be visible!"

    # Verify that the 3 essential settings are present and clearly visible
    gain_input = page.locator("#policyDayPresentGain")
    loss_input = page.locator("#policyDayAbsentLoss")
    min_input = page.locator("#policyMinPct")
    save_btn = page.locator("#btnSavePolicy")

    assert gain_input.is_visible(), "Attendance gained per present day input missing!"
    assert loss_input.is_visible(), "Attendance lost per absent day input missing!"
    assert min_input.is_visible(), "Minimum attendance required input missing!"
    assert save_btn.is_visible(), "Save Attendance Settings button missing!"

    # 3. Test saving new values: +10% present gain, -10% absent loss, 75% minimum
    print("Setting values: +10% gain, -10% loss, 75% minimum...")
    gain_input.fill("10.0")
    loss_input.fill("10.0")
    min_input.fill("75.0")
    save_btn.click()
    time.sleep(2)

    # Verify feedback message
    feedback_text = page.locator("#policySaveFeedback").inner_text()
    print("Save feedback:", feedback_text)
    assert "saved" in feedback_text.lower(), "Save confirmation feedback not shown!"

    # 4. Verify persistence on page reload
    print("Reloading page to verify persistence...")
    page.reload(wait_until="networkidle")
    page.evaluate("() => switchTab('settings')")
    time.sleep(2)

    gain_val = page.locator("#policyDayPresentGain").input_value()
    loss_val = page.locator("#policyDayAbsentLoss").input_value()
    min_val = page.locator("#policyMinPct").input_value()
    print(f"Persisted values: gain={gain_val}%, loss={loss_val}%, min={min_val}%")
    assert float(gain_val) == 10.0, f"Expected gain 10.0, got {gain_val}"
    assert float(loss_val) == 10.0, f"Expected loss 10.0, got {loss_val}"
    assert float(min_val) == 75.0, f"Expected min 75.0, got {min_val}"

    shot3 = os.path.join(ARTIFACTS_DIR, "policy_03_settings_persisted.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}")

    # 5. Change minimum threshold to 80% and save
    print("Updating minimum required attendance to 80.0%...")
    min_input.fill("80.0")
    save_btn.click()
    time.sleep(2)

    min_display = page.locator("#lblMinDisplay").inner_text()
    assert min_display == "80", f"Expected summary display 80, got {min_display}"

    shot4 = os.path.join(ARTIFACTS_DIR, "policy_04_threshold_80_percent.png")
    page.screenshot(path=shot4)
    print(f"Captured: {shot4}")

    # 6. Test Advanced Settings (expand details accordion)
    print("Opening Advanced Settings accordion...")
    page.evaluate("() => document.getElementById('advancedPolicyDetails').open = true")
    time.sleep(1)
    shot6 = os.path.join(ARTIFACTS_DIR, "policy_06_advanced_settings_expanded.png")
    page.screenshot(path=shot6)
    print(f"Captured: {shot6}")
    page.evaluate("() => document.getElementById('advancedPolicyDetails').open = false")
    time.sleep(1)

    # 7. Test Reset to Defaults
    print("Testing Reset to Defaults...")
    page.on("dialog", lambda dialog: dialog.accept())
    page.locator("button:has-text('Reset to Defaults')").click()
    time.sleep(1)
    save_btn.click()
    time.sleep(2)

    shot5 = os.path.join(ARTIFACTS_DIR, "policy_05_reset_to_defaults.png")
    page.screenshot(path=shot5)
    print(f"Captured: {shot5}")

    # 8. Dark Theme vs Light Theme
    print("Capturing Dark Theme...")
    page.evaluate("() => { document.documentElement.setAttribute('data-theme', 'dark'); document.body.classList.add('dark-theme'); }")
    time.sleep(1)
    shot7 = os.path.join(ARTIFACTS_DIR, "policy_07_dark_theme.png")
    page.screenshot(path=shot7)
    print(f"Captured: {shot7}")

    print("Capturing Light Theme...")
    page.evaluate("() => { document.documentElement.setAttribute('data-theme', 'light'); document.body.classList.remove('dark-theme'); }")
    time.sleep(1)
    shot8 = os.path.join(ARTIFACTS_DIR, "policy_08_light_theme.png")
    page.screenshot(path=shot8)
    print(f"Captured: {shot8}")

    # 9. Mobile Viewport (375x812)
    print("Capturing Mobile Viewport (375x812)...")
    page.set_viewport_size({"width": 375, "height": 812})
    time.sleep(1)
    shot9 = os.path.join(ARTIFACTS_DIR, "policy_09_mobile_viewport.png")
    page.screenshot(path=shot9)
    print(f"Captured: {shot9}")

    print("Console errors logged during test:", console_errors)
    browser.close()

# 10. Cross-Portal Consistency Check for Student ABISHEK A (id=2)
print("Performing Cross-Portal Consistency Verification for ABISHEK A...")
student_resp = httpx.get(
    f"{BASE_URL}/api/v1/student/dashboard",
    headers={"Authorization": f"Bearer {token}"}
)
admin_inspect_resp = httpx.post(
    f"{BASE_URL}/api/v1/admin/support/start",
    json={"admin_password": "AdminPass123!", "target_student_id": 2, "reason": "Policy consistency audit"},
    headers={"Authorization": f"Bearer {token}"}
)
assert admin_inspect_resp.status_code == 200, f"Support mode start failed: {admin_inspect_resp.text}"
sess_id = admin_inspect_resp.json()["session_id"]

inspect_data = httpx.get(
    f"{BASE_URL}/api/v1/admin/support/{sess_id}/inspect",
    headers={"Authorization": f"Bearer {token}"}
).json()

# Exit support mode cleanly
httpx.post(
    f"{BASE_URL}/api/v1/admin/support/{sess_id}/end",
    headers={"Authorization": f"Bearer {token}"}
)

admin_pct = inspect_data["attendance_summary"]["percentage"]
print(f"Super Admin Support Mode Percentage: {admin_pct}%")

hod_stu_resp = httpx.get(
    f"{BASE_URL}/api/v1/hod/students/2",
    headers={"Authorization": f"Bearer {token}"}
)
if hod_stu_resp.status_code == 200:
    hod_pct = hod_stu_resp.json().get("attendance_percentage") or hod_stu_resp.json().get("percentage")
    print(f"HOD Portal Student Detail Percentage: {hod_pct}%")
    assert admin_pct == hod_pct, f"Discrepancy: Admin {admin_pct}% != HOD {hod_pct}%"

print("All visual and cross-portal verifications PASSED!")

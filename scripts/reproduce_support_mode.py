import os, sys, time, json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
API_URL = "http://127.0.0.1:8000"
REPORTS_DIR = os.path.abspath("reports/support_mode_reproduce")
os.makedirs(REPORTS_DIR, exist_ok=True)

# 1. Login as admin to get token
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]
print("Admin token obtained.")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    # Capture console logs and network requests
    page.on("console", lambda msg: print(f"[CONSOLE {msg.type}] {msg.text}"))
    page.on("pageerror", lambda err: print(f"[PAGE ERROR] {err}"))
    page.on("request", lambda req: print(f"[REQ] {req.method} {req.url}") if "support" in req.url else None)
    page.on("response", lambda res: print(f"[RES] {res.status} {res.url} -> {res.text()[:200]}") if "support" in res.url else None)

    print("Opening /admin page...")
    page.goto(f"{BASE_URL}/admin", wait_until="networkidle")

    # Set token in localStorage and cookies
    page.evaluate(f"""(tok) => {{
        localStorage.setItem('access_token', tok);
        localStorage.setItem('token', tok);
        sessionStorage.setItem('token', tok);
        document.cookie = `am_token=${{tok}}; path=/; max-age=86400; SameSite=Lax`;
    }}""", token)

    page.reload(wait_until="networkidle")
    time.sleep(3)

    # Click on Students navigation tab
    print("Navigating to Students tab...")
    students_nav = page.locator("[data-tab='students'], a[href='#students'], button:has-text('Students')").first
    if students_nav.is_visible():
        students_nav.click()
    else:
        page.evaluate("() => switchTab('students')")
    time.sleep(2)

    page.screenshot(path=os.path.join(REPORTS_DIR, "01_students_tab.png"))
    print("Saved 01_students_tab.png")

    # Check if ABISHEK A is in the table
    print("Searching for ABISHEK A...")
    search_input = page.locator("#studentSearch").first
    if search_input.is_visible():
        search_input.fill("ABISHEK")
        time.sleep(1)

    page.screenshot(path=os.path.join(REPORTS_DIR, "02_abishek_search.png"))
    print("Saved 02_abishek_search.png")

    # Find the Support Mode button for ABISHEK A
    # The button has title="Admin Support Mode"
    support_btn = page.locator("button[title='Admin Support Mode']").first
    print("Support button visible:", support_btn.is_visible())
    assert support_btn.is_visible(), "Support button for ABISHEK A not found!"

    # Click Support Mode button
    support_btn.click()
    time.sleep(1)

    # 1. Inspect modal visually
    page.screenshot(path=os.path.join(REPORTS_DIR, "03_modal_open_desktop.png"))
    print("Saved 03_modal_open_desktop.png")

    # Smaller viewport check (mobile/tablet 375x812)
    page.set_viewport_size({"width": 375, "height": 812})
    time.sleep(1)
    page.screenshot(path=os.path.join(REPORTS_DIR, "04_modal_open_mobile.png"))
    print("Saved 04_modal_open_mobile.png")

    # Restore viewport
    page.set_viewport_size({"width": 1440, "height": 900})
    time.sleep(1)

    # 2. Test Cancel button
    cancel_btn = page.locator("#supportAuthForm button:has-text('Cancel')").first
    print("Cancel button visible:", cancel_btn.is_visible())
    cancel_btn.click()
    time.sleep(1)
    modal_hidden = page.evaluate("() => document.getElementById('adminModal').classList.contains('hidden')")
    print("Modal hidden after Cancel:", modal_hidden)

    # Re-open modal
    support_btn.click()
    time.sleep(1)

    # Test close icon if present
    close_icon = page.locator("#adminModal .modal-close, #adminModal .close, #adminModal [aria-label='Close']").first
    if close_icon.is_visible():
        close_icon.click()
        time.sleep(1)
        modal_hidden_close = page.evaluate("() => document.getElementById('adminModal').classList.contains('hidden')")
        print("Modal hidden after Close Icon:", modal_hidden_close)
        # Re-open modal
        support_btn.click()
        time.sleep(1)

    # 3. Submit with password field empty
    print("Submitting with empty password...")
    submit_btn = page.locator("#supportAuthForm button[type='submit']").first
    submit_btn.click()
    time.sleep(1)
    # Check browser validation or toast
    modal_still_open = not page.evaluate("() => document.getElementById('adminModal').classList.contains('hidden')")
    print("Modal remains open on empty password:", modal_still_open)

    # 4. Submit with WRONG password
    print("Submitting with wrong password...")
    page.locator("#adminReauthPassword").fill("WrongPassword123!")
    page.locator("#supportReason").fill("Testing incorrect password rejection")
    submit_btn.click()
    time.sleep(2)
    page.screenshot(path=os.path.join(REPORTS_DIR, "05_wrong_password_toast.png"))
    print("Saved 05_wrong_password_toast.png")

    # 5. Submit with VALID password
    print("Submitting with valid password...")
    page.locator("#adminReauthPassword").fill("AdminPass123!")
    page.locator("#supportReason").fill("Audit and support testing #1042")
    submit_btn.click()
    time.sleep(3)

    page.screenshot(path=os.path.join(REPORTS_DIR, "06_after_start_support.png"))
    print("Saved 06_after_start_support.png")

    # Check banner state
    banner_info = page.evaluate("""() => {
        const b = document.getElementById('supportBanner');
        const d = document.getElementById('supportTargetDesc');
        const c = document.getElementById('supportCountdown');
        return {
            bannerVisible: b ? !b.classList.contains('hidden') : false,
            descText: d ? d.innerText : '',
            countdownText: c ? c.innerText : '',
            activeSessionStored: sessionStorage.getItem('activeSupportSession')
        };
    }""")
    print("Banner info after start:", banner_info)

    # Click "View Target Data" if banner is visible
    view_data_btn = page.locator("#supportBanner button:has-text('View Target Data')").first
    if view_data_btn.is_visible():
        print("Clicking View Target Data...")
        view_data_btn.click()
        time.sleep(2)
        page.screenshot(path=os.path.join(REPORTS_DIR, "07_inspection_modal.png"))
        print("Saved 07_inspection_modal.png")

    browser.close()
print("Reproduction script finished.")

import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
WEB_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

login_res = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "fac01", "password": "FacultyPass123!"})
assert login_res.status_code == 200
token = login_res.json()["access_token"]
user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 1340, "height": 900})
    page = context.new_page()

    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.clear();
        sessionStorage.clear();
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('auth_access_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")

    page.reload(wait_until="domcontentloaded", timeout=20000)
    time.sleep(6)

    # Click the notification bell
    page.mouse.click(1115, 45)
    time.sleep(3)

    # Click on the first notification card at (400, 370)
    print("Clicking first notification card at (400, 370)...", flush=True)
    page.mouse.click(400, 370)
    time.sleep(3)

    c2_path = os.path.join(ARTIFACT_DIR, "test_c2_faculty_forwarded_announcement_details.png")
    page.screenshot(path=c2_path)
    print("Test C2 screenshot saved:", c2_path)

    browser.close()

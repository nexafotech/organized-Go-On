import os
import sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("reports/screenshots_hod")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 1. Login as mathu
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "HodPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]

# 2. Get user info
resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert resp_me.status_code == 200, f"auth/me failed: {resp_me.text}"
user_data = resp_me.json()
print("HOD user data:", user_data)
user_json_str = json.dumps(user_data)

# 3. Launch browser and set localStorage
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()

    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")

    print("Reloading page with HOD credentials...", flush=True)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(8)

    shot = os.path.join(SCREENSHOTS_DIR, "01_hod_portal_initial.png")
    page.screenshot(path=shot)
    print(f"Captured screenshot: {shot}", flush=True)

    browser.close()

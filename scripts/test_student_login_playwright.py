import os
import sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
import requests
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Use active session token from student 1
token = os.getenv("GOON_TEST_TOKEN", "").strip()
if not token:
    sys.exit("[ERROR] Missing GOON_TEST_TOKEN environment variable.")

# Fetch auth/me
res = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert res.status_code == 200, f"auth/me failed: {res.text}"
user_data = res.json()
print("User data fetched:", user_data["username"], user_data["full_name"])

user_json_str = json.dumps(user_data)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 420, "height": 840})
    page = context.new_page()

    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    # Set keys in localStorage exactly as SharedPreferencesWeb does (JSON-encoded)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    print("Reloading with session keys...", flush=True)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot = os.path.join(SCREENSHOTS_DIR, "flutter_web_student_session.png")
    page.screenshot(path=shot)
    print(f"Captured screenshot: {shot}", flush=True)

    browser.close()

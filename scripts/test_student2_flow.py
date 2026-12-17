import os
import sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
import requests
from playwright.sync_api import sync_playwright
from app.core.security import create_access_token

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Student 2 token (user 13)
token = create_access_token(13, role="STUDENT")

res = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_json_str = json.dumps(res.json())

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 420, "height": 840})
    page = context.new_page()

    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(4)

    # Click Profile tab
    page.mouse.click(367, 810)
    time.sleep(2)

    # Scroll 350px down
    page.mouse.move(210, 400)
    page.mouse.wheel(0, 350)
    time.sleep(2)

    # Click Biometric Face Enrollment at (210, 725)
    page.mouse.click(210, 725)
    time.sleep(2)

    # Click "Start Enrollment" at (210, 735)
    print("Clicking Start Enrollment at (210, 735)...", flush=True)
    page.mouse.click(210, 735)
    time.sleep(3)

    shot = os.path.join(SCREENSHOTS_DIR, "flutter_student2_biometric_completed.png")
    page.screenshot(path=shot)
    print(f"Captured screen: {shot}", flush=True)

    browser.close()

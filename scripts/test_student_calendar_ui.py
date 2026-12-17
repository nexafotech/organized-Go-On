import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_auth_session(username, password):
    res = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
    data = res.json()
    token = data["access_token"]
    me_res = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user = me_res.json()
    return token, user

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 412, "height": 915})
    page = context.new_page()

    token, user = get_auth_session("721025149001", "StudentPass123!")
    user_json = json.dumps(user)

    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify("{API_URL}"));
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="domcontentloaded", timeout=15000)
    time.sleep(5)

    print("Tapping Attendance in Bottom Nav at x=154, y=875...")
    page.click("body", position={"x": 154, "y": 875})
    time.sleep(2)

    print("Tapping Overall Attendance toggle at x=280, y=180...")
    page.click("body", position={"x": 280, "y": 180})
    time.sleep(3)

    shot = os.path.join(ARTIFACT_DIR, "debug_student_overall_screen.png")
    page.screenshot(path=shot)
    print("Saved student overall screen:", shot)

    browser.close()

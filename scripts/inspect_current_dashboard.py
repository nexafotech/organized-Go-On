import os
import time
import json
from playwright.sync_api import sync_playwright
import httpx

API_URL = "http://127.0.0.1:8000"
BASE_URL = "http://127.0.0.1:3000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\dashboard_audit"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def main():
    print("1. Authenticating as fac02 (Showmiya)...")
    resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "fac02", "password": "FacultyPass123!"})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]

    resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user_data = resp_me.json()
    print(f"Authenticated user: {user_data.get('full_name')} ({user_data.get('role')})")

    resp_sched = httpx.get(f"{API_URL}/api/v1/faculty/schedule", headers={"Authorization": f"Bearer {token}"})
    sched_data = resp_sched.json()
    print(f"Schedule items: {len(sched_data.get('timetable', []))}")

    resp_active = httpx.get(f"{API_URL}/api/v1/faculty/active-class", headers={"Authorization": f"Bearer {token}"})
    print(f"Active class response: {resp_active.json()}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 430, "height": 932})
        page = context.new_page()

        print("Opening app...")
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(2)

        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(json.dumps(user_data))}));
        }}""")

        page.reload(wait_until="networkidle")
        time.sleep(4)

        # Take screenshot of current dashboard
        page.screenshot(path=os.path.join(OUTPUT_DIR, "01_current_dashboard_initial.png"))
        print("Captured 01_current_dashboard_initial.png")

        # Scroll down to see the long schedule list
        page.mouse.wheel(0, 500)
        time.sleep(1)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "02_current_dashboard_scrolled.png"))
        print("Captured 02_current_dashboard_scrolled.png")

        # Scroll further down
        page.mouse.wheel(0, 500)
        time.sleep(1)
        page.screenshot(path=os.path.join(OUTPUT_DIR, "03_current_dashboard_scrolled_more.png"))
        print("Captured 03_current_dashboard_scrolled_more.png")

        browser.close()

if __name__ == "__main__":
    main()

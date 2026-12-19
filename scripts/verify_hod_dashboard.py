import os
import sys
import time
import json
from playwright.sync_api import sync_playwright
import httpx

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\dashboard_audit"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def main():
    print("--- HOD Dashboard Compact Preview & Timetable Navigation ---")
    db = SessionLocal()
    hod_user = db.query(User).filter_by(username="mathu").first()
    token = create_access_token(str(hod_user.id), "HOD")
    db.close()

    resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_me.status_code == 200
    user_data = resp_me.json()
    user_json_str = json.dumps(user_data)
    print(f"Authenticated HOD: {user_data.get('full_name')} ({user_data.get('role')}) - Dept: {user_data.get('department')}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        page = browser.new_page(viewport={"width": 430, "height": 932})
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(1)

        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
        }}""")

        page.reload(wait_until="networkidle")
        time.sleep(4)

        # 1. Capture HOD Dashboard showing compact Upcoming Classes Today preview with View Timetable action
        shot8 = os.path.join(OUTPUT_DIR, "08_hod_dashboard_compact.png")
        page.screenshot(path=shot8)
        print(f"Captured: {shot8}")

        # Scroll slightly to see the Upcoming Classes card clearly
        page.mouse.wheel(0, 250)
        time.sleep(1)
        shot8b = os.path.join(OUTPUT_DIR, "08b_hod_dashboard_scrolled.png")
        page.screenshot(path=shot8b)
        print(f"Captured: {shot8b}")

        # 2. Click Timetable navigation (index 2 on HOD bottom navigation: 5 items -> index 2 is centered around x = 430 * (2.5/5) = 215, y = 900)
        page.mouse.click(215, 900)
        time.sleep(3)

        shot9 = os.path.join(OUTPUT_DIR, "09_hod_timetable_transition.png")
        page.screenshot(path=shot9)
        print(f"Captured: {shot9}")

        # 3. Return to HOD Dashboard via bottom navigation (index 0 at x = 430 * (0.5/5) = 43, y = 900)
        page.mouse.click(43, 900)
        time.sleep(2)
        shot10 = os.path.join(OUTPUT_DIR, "10_hod_return_dashboard.png")
        page.screenshot(path=shot10)
        print(f"Captured: {shot10}")

        browser.close()

    print("HOD verification completed successfully!")

if __name__ == "__main__":
    main()

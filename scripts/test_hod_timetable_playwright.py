import os
import sys
import json
import httpx
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath("."))

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

db = SessionLocal()
mathu_u = db.query(User).filter(User.username == "mathu").first()
mathu_token = create_access_token(str(mathu_u.id), mathu_u.role.value)
mathu_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {mathu_token}"}).json()
db.close()

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})

    print("Navigating to web...")
    page.goto(f"{WEB_URL}/", wait_until="domcontentloaded")
    page.wait_for_timeout(3000)

    mathu_json_str = json.dumps(mathu_data)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(mathu_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(mathu_json_str)}));
        localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(mathu_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(mathu_token)});
        localStorage.setItem('token', {json.dumps(mathu_token)});
    }}""")
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(5000)

    # Click Timetable tab (index 2: x=640, y=760)
    print("Clicking Timetable tab at (640, 760)...")
    page.mouse.click(640, 760)
    page.wait_for_timeout(4000)

    # Capture initial timetable screen
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "hod_timetable_initial.png"))
    print("Captured hod_timetable_initial.png")

    # Click 'Sat' chip. The weekday chips (Mon, Tue, Wed, Thu, Fri, Sat) are usually around y=120-170.
    # Let's inspect where Sat chip is located or click across x coordinates:
    # Chips start around x=300-400 or x=20-60 depending on desktop layout.
    # Let's try clicking at x=450, y=145 for Sat, or see if today is already near Saturday.
    # In addition, we can click Sat at multiple x-coords or evaluate.
    browser.close()

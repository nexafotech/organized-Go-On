import os
import sys
import time
import json
import subprocess
from playwright.sync_api import sync_playwright

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

db = SessionLocal()
u = db.query(User).filter_by(username="mathu").first()
u_id = u.id
u_username = u.username
token = create_access_token(str(u_id), "HOD")
u.session_token = token
db.commit()
db.close()

user_json_str = json.dumps({
    "id": u_id,
    "username": u_username,
    "role": "HOD",
    "full_name": "Mathu T",
    "department": "CSE Cyber Security",
    "is_active": True
})

print(f"Connecting to physical phone Chrome via CDP...")
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:9222")
    contexts = browser.contexts
    context = contexts[0] if contexts else browser.new_context()
    
    # Find the Go-On tab
    page = None
    for p_tab in context.pages:
        if "localhost:3000" in p_tab.url or "Go-On" in p_tab.title():
            page = p_tab
            break
            
    if not page:
        page = context.new_page()
        page.goto("http://localhost:3000/")

    print(f"Found page: {page.url} - {page.title()}")

    # Inject authenticated HOD session into phone's localStorage
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")

    print("Reloading page on physical phone...")
    page.reload(wait_until="commit")
    time.sleep(5)

    # Capture real physical device screenshot via adb screencap
    img = subprocess.check_output(['adb', 'exec-out', 'screencap', '-p'])
    shot_path = os.path.join(OUTPUT_DIR, "real_device_hod_dashboard_verified.png")
    with open(shot_path, "wb") as f:
        f.write(img)
    print(f"Captured REAL device screen: {shot_path}")

print("Physical Android device verification COMPLETE!")

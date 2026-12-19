import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
import time
from playwright.sync_api import sync_playwright

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

db = SessionLocal()
principal_user = db.query(User).filter(User.username == "principal").first()
assert principal_user is not None, "Principal user not found!"
token = create_access_token(str(principal_user.id), principal_user.role.value)

user_data = {
    "id": principal_user.id,
    "username": principal_user.username,
    "email": principal_user.email,
    "role": "PRINCIPAL",
    "is_active": True,
    "faculty_profile_id": 11,
    "full_name": "Dr. K. S. Ramanathan",
    "department": "Main Campus",
    "institution": "Main Campus",
    "employee_id": "PRIN001",
    "avatar_id": "avatar_admin",
}
user_json_str = json.dumps(user_data)
db.close()

print(f"[Baseline] Principal User: {principal_user.username} (ID: {principal_user.id})")
print(f"[Baseline] Generated Token: {token[:20]}...")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    
    # --------------------------------------------------------------------------
    # 1. Desktop Viewport (1280x900)
    # --------------------------------------------------------------------------
    context = browser.new_context(
        viewport={"width": 1280, "height": 900},
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
    )
    # Add cookie
    context.add_cookies([{
        "name": "attendance_session",
        "value": token,
        "domain": "127.0.0.1",
        "path": "/"
    }])
    
    page = context.new_page()
    page.goto(WEB_URL, wait_until="domcontentloaded")
    
    # Inject localStorage credentials
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }}""")
    
    page.reload(wait_until="domcontentloaded")
    time.sleep(5)
    
    # Overview (Dark Theme)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_01_overview_dark.png"))
    print("[Baseline] Saved principal_baseline_01_overview_dark.png")
    
    # Overview (Light Theme)
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }""")
    page.reload(wait_until="domcontentloaded")
    time.sleep(5)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_02_overview_light.png"))
    print("[Baseline] Saved principal_baseline_02_overview_light.png")
    
    # Switch back to dark theme to match screenshots
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page.reload(wait_until="domcontentloaded")
    time.sleep(5)
    
    # Click Departments Tab
    print("[Baseline] Clicking Departments tab...")
    page.locator("text=Departments").first.click()
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_03_departments_collapsed.png"))
    print("[Baseline] Saved principal_baseline_03_departments_collapsed.png")
    
    # Expand CSE Cyber Security
    print("[Baseline] Expanding CSE Cyber Security...")
    page.locator("text=CSE Cyber Security").first.click()
    time.sleep(2)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_04_departments_expanded.png"))
    print("[Baseline] Saved principal_baseline_04_departments_expanded.png")
    
    # Click Attendance Tab
    print("[Baseline] Clicking Attendance tab...")
    page.locator("text=Attendance").first.click()
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_05_attendance_desktop.png"))
    print("[Baseline] Saved principal_baseline_05_attendance_desktop.png")
    
    context.close()
    
    # --------------------------------------------------------------------------
    # 2. Mobile Viewport (390x844)
    # --------------------------------------------------------------------------
    mobile_context = browser.new_context(
        viewport={"width": 390, "height": 844},
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 Chrome/120.0.0.0 Mobile Safari/537.36"
    )
    mobile_context.add_cookies([{
        "name": "attendance_session",
        "value": token,
        "domain": "127.0.0.1",
        "path": "/"
    }])
    mobile_page = mobile_context.new_page()
    mobile_page.goto(WEB_URL, wait_until="domcontentloaded")
    mobile_page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }}""")
    mobile_page.reload(wait_until="domcontentloaded")
    time.sleep(5)
    
    mobile_page.locator("text=Attendance").first.click()
    time.sleep(3)
    mobile_page.screenshot(path=os.path.join(ARTIFACT_DIR, "principal_baseline_06_attendance_mobile.png"))
    print("[Baseline] Saved principal_baseline_06_attendance_mobile.png")
    
    mobile_context.close()
    browser.close()
    print("[Baseline] All baseline screenshots successfully captured!")

import os
import sys
import time
import json
import shutil
import requests
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath('.'))
from app.core.security import create_access_token

token = create_access_token(5, role='FACULTY')
res_user = requests.get('http://127.0.0.1:8000/api/v1/auth/me', headers={'Authorization': f'Bearer {token}'}).json()

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
SUBDIR = os.path.join(ARTIFACT_DIR, "remove_half_day_statuses")
os.makedirs(SUBDIR, exist_ok=True)

def save_both(page, name):
    p1 = os.path.join(SUBDIR, name)
    p2 = os.path.join(ARTIFACT_DIR, name)
    page.screenshot(path=p1)
    shutil.copyfile(p1, p2)
    print(f"Saved: {name}")

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        headless=True,
        args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage']
    )

    # 1. Desktop 1440x900
    print("Capturing Desktop Attendance Status Legend...")
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = ctx.new_page()
    page.goto('http://127.0.0.1:3000', wait_until='networkidle', timeout=30000)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(res_user))}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")
    page.reload(wait_until='networkidle', timeout=30000)
    time.sleep(5)

    # Switch to Class Advisor tab
    page.mouse.click(720, 860)
    time.sleep(2)

    # Click Attendance Reports icon at top right (1390, 30)
    page.mouse.click(1390, 30)
    time.sleep(4)

    # Move mouse to center (720, 500) and scroll down past all 55 students
    page.mouse.move(720, 500)
    for _ in range(16):
        page.mouse.wheel(0, 500)
        time.sleep(0.2)
    time.sleep(2)

    save_both(page, "01_class_advisor_attendance_matrix_legend_desktop.png")

    # 2. Mobile 375x812
    print("Capturing Mobile Attendance Status Legend...")
    ctx_m = browser.new_context(viewport={'width': 375, 'height': 812})
    page_m = ctx_m.new_page()
    page_m.goto('http://127.0.0.1:3000', wait_until='networkidle', timeout=30000)
    page_m.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(res_user))}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")
    page_m.reload(wait_until='networkidle', timeout=30000)
    time.sleep(5)

    # Switch to Class Advisor tab
    page_m.mouse.click(187, 780)
    time.sleep(2)

    # Click Attendance Reports icon at (335, 35)
    page_m.mouse.click(335, 35)
    time.sleep(4)

    # Move mouse to center (187, 450) and scroll down past all 55 students
    page_m.mouse.move(187, 450)
    for _ in range(25):
        page_m.mouse.wheel(0, 500)
        time.sleep(0.2)
    time.sleep(2)

    save_both(page_m, "02_class_advisor_attendance_matrix_legend_mobile.png")
    print("Complete!")

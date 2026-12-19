import os, sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("reports/screenshots_announcements")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# 1. Login as student 721025149003
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

db = SessionLocal()
student_user = db.query(User).filter(User.username == "721025149003").first()
assert student_user is not None
token = create_access_token(str(student_user.id), student_user.role.value)

resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert resp_me.status_code == 200, f"auth/me failed: {resp_me.text}"
user_data = resp_me.json()
print("Student user data:", user_data["username"], user_data["full_name"])
user_json_str = json.dumps(user_data)
db.close()

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    # Use standard mobile/tablet viewport or desktop viewport
    context = browser.new_context(viewport={"width": 430, "height": 932})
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

    print("Reloading with Student credentials...", flush=True)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(8)

    shot3 = os.path.join(SCREENSHOTS_DIR, "03_student_dashboard_overview.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}", flush=True)

    # Click the Notification Bell (top right corner, around x=330, y=55 or via tooltip)
    print("Clicking Notification Bell...", flush=True)
    bell = page.locator("[aria-label*='Notifications']").first
    if bell.is_visible():
        bell.click()
    else:
        # Fallback to tap in header area
        page.mouse.click(335, 52)
    time.sleep(5)

    shot4 = os.path.join(SCREENSHOTS_DIR, "04_student_notifications_list.png")
    page.screenshot(path=shot4)
    print(f"Captured: {shot4}", flush=True)

    # Click on the announcement card (the holiday announcement)
    print("Clicking on holiday announcement card...", flush=True)
    holiday_card = page.get_by_text("holiday", exact=False).first
    if holiday_card.is_visible():
        holiday_card.click()
    else:
        # Tap first notification item in list (around y=150)
        page.mouse.click(215, 160)
    time.sleep(3)

    shot5 = os.path.join(SCREENSHOTS_DIR, "05_student_notification_detail_modal.png")
    page.screenshot(path=shot5)
    print(f"Captured: {shot5}", flush=True)

    # Close modal sheet by tapping outside or on close
    page.mouse.click(215, 80)
    time.sleep(2)

    # Click 'Unread' filter tab if present
    unread_tab = page.get_by_text("Unread", exact=False).first
    if unread_tab.is_visible():
        unread_tab.click()
        time.sleep(2)
        shot6 = os.path.join(SCREENSHOTS_DIR, "06_student_notifications_unread_filter.png")
        page.screenshot(path=shot6)
        print(f"Captured: {shot6}", flush=True)

    browser.close()

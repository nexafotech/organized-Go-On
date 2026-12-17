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

# 1. Login as principal
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]

resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert resp_me.status_code == 200, f"auth/me failed: {resp_me.text}"
user_data = resp_me.json()
print("Principal user data:", user_data["username"], user_data["role"])
user_json_str = json.dumps(user_data)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 1440, "height": 900})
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

    print("Reloading with Principal credentials...", flush=True)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(8)

    shot1 = os.path.join(SCREENSHOTS_DIR, "01_principal_portal_overview.png")
    page.screenshot(path=shot1)
    print(f"Captured: {shot1}", flush=True)

    # Click Announcements tab
    print("Clicking Announcements tab...", flush=True)
    ann_tab = page.get_by_text("Announcements", exact=False).first
    if ann_tab.is_visible():
        ann_tab.click()
    else:
        # Fallback to coordinate or icon
        page.mouse.click(650, 75)
    time.sleep(4)

    shot2 = os.path.join(SCREENSHOTS_DIR, "02_principal_announcements_tab.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}", flush=True)

    browser.close()

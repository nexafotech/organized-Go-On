import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def capture_edge_cases():
    print("=" * 70, flush=True)
    print("CAPTURING EDGE CASES & MOBILE PREVIEWS", flush=True)
    print("=" * 70, flush=True)

    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # 1. Desktop Empty State & Date Validation
        context = browser.new_context(viewport={"width": 1340, "height": 1800})
        page = context.new_page()
        page.goto(WEB_URL, wait_until="domcontentloaded")
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        page.reload(wait_until="domcontentloaded")
        time.sleep(8)

        # Switch to Reports
        page.mouse.click(360, 95)
        time.sleep(4)

        # Click Year of Study dropdown at (830, 825)
        print("Clicking Year dropdown at (830, 825)...", flush=True)
        page.mouse.click(830, 825)
        time.sleep(1.5)
        
        # Click "4th Year" (appears in popup menu below or above)
        # In Flutter menu, items are ~48px tall. Let's see if get_by_text works or click 4th item
        fourth_year_item = page.get_by_text("4th Year", exact=True)
        if fourth_year_item.count() > 0:
            fourth_year_item.first.click()
        else:
            # Menu item 5 (All Years, 1st, 2nd, 3rd, 4th)
            page.mouse.click(830, 825 + 48 * 4)
        time.sleep(1.5)

        # Click Generate Preview
        page.mouse.click(108, 985)
        time.sleep(4)

        shot_empty = os.path.join(ARTIFACT_DIR, "principal_reports_03_empty_state.png")
        page.screenshot(path=shot_empty)
        print(f"Captured Empty State: {shot_empty}", flush=True)

        # 2. Mobile Responsive View (412x1400)
        print("\nCapturing Mobile Viewport...", flush=True)
        mobile_ctx = browser.new_context(
            viewport={"width": 412, "height": 1400, "is_mobile": True, "has_touch": True},
            user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
        )
        mob_page = mobile_ctx.new_page()
        mob_page.goto(WEB_URL, wait_until="domcontentloaded")
        mob_page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        mob_page.reload(wait_until="domcontentloaded")
        time.sleep(8)

        # On mobile, the tabs are in an AppBar TabBar or bottom navigation.
        # Let's see where Reports tab is on mobile width 412:
        # In TabBar with 6 tabs, Reports is the 4th tab: 412 / 6 = ~68px per tab. Tab 3 is around x = 68*3.5 = 240, y = 80.
        print("Clicking Reports tab on mobile...", flush=True)
        mob_rep = mob_page.get_by_text("Reports", exact=True)
        if mob_rep.count() > 0:
            mob_rep.first.click()
        else:
            mob_page.mouse.click(240, 80)
        time.sleep(4)

        shot_mob = os.path.join(ARTIFACT_DIR, "principal_reports_04_mobile_view.png")
        mob_page.screenshot(path=shot_mob)
        print(f"Captured Mobile View: {shot_mob}", flush=True)

        browser.close()
    print("Edge cases captured successfully!", flush=True)

if __name__ == "__main__":
    capture_edge_cases()

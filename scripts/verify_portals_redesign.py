import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\portal_redesign"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def login(username, password):
    resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
    if resp.status_code != 200:
        raise Exception(f"Failed to login {username}: {resp.status_code} {resp.text}")
    token = resp.json()["access_token"]
    resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user_data = resp_me.json()
    return token, json.dumps(user_data)

print("[1/4] Authenticating Principal & HOD...")
principal_token, principal_user_json = login("principal", "PrincipalPass123!")
hod_token, hod_user_json = login("hod_cse", "HodPass123!")
print("Authentication successful!")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])

    # -------------------------------------------------------------
    # 1. PRINCIPAL PORTAL TESTS
    # -------------------------------------------------------------
    print("[2/4] Testing Principal Portal...")
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(2000)

    # Inject Principal session (Light Theme)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(principal_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(principal_user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(principal_token)});
        localStorage.setItem('token', {json.dumps(principal_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(9000)

    # Capture Principal Light Overview
    shot_p_light = os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DASHBOARD_LIGHT.png")
    page.screenshot(path=shot_p_light)
    print(f"Captured: {shot_p_light}")

    # Switch Principal to Dark Theme
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(9000)

    # Capture Principal Dark Overview
    shot_p_dark = os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DASHBOARD_DARK.png")
    page.screenshot(path=shot_p_dark)
    print(f"Captured: {shot_p_dark}")

    # Principal Mobile Viewport (375x812)
    ctx_mobile_p = browser.new_context(viewport={"width": 375, "height": 812})
    page_mobile_p = ctx_mobile_p.new_page()
    page_mobile_p.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page_mobile_p.wait_for_timeout(2000)
    page_mobile_p.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(principal_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(principal_user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(principal_token)});
        localStorage.setItem('token', {json.dumps(principal_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    page_mobile_p.reload(wait_until="domcontentloaded", timeout=30000)
    page_mobile_p.wait_for_timeout(9000)

    shot_p_mobile = os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DASHBOARD_MOBILE.png")
    page_mobile_p.screenshot(path=shot_p_mobile)
    print(f"Captured: {shot_p_mobile}")
    ctx_mobile_p.close()

    ctx.close()

    # -------------------------------------------------------------
    # 2. HOD PORTAL TESTS
    # -------------------------------------------------------------
    print("[3/4] Testing HOD Portal...")
    ctx_hod = browser.new_context(viewport={"width": 1280, "height": 800})
    page_hod = ctx_hod.new_page()

    page_hod.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page_hod.wait_for_timeout(2000)

    # Inject HOD session (Light Theme)
    page_hod.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(hod_token)});
        localStorage.setItem('token', {json.dumps(hod_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    page_hod.reload(wait_until="domcontentloaded", timeout=30000)
    page_hod.wait_for_timeout(9000)

    # Capture HOD Light Overview
    shot_hod_light = os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_LIGHT.png")
    page_hod.screenshot(path=shot_hod_light)
    print(f"Captured: {shot_hod_light}")

    # Switch HOD to Dark Theme
    page_hod.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page_hod.reload(wait_until="domcontentloaded", timeout=30000)
    page_hod.wait_for_timeout(9000)

    # Capture HOD Dark Overview
    shot_hod_dark = os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_DARK.png")
    page_hod.screenshot(path=shot_hod_dark)
    print(f"Captured: {shot_hod_dark}")

    # HOD Mobile Viewport (375x812)
    ctx_mobile_hod = browser.new_context(viewport={"width": 375, "height": 812})
    page_mobile_hod = ctx_mobile_hod.new_page()
    page_mobile_hod.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page_mobile_hod.wait_for_timeout(2000)
    page_mobile_hod.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(hod_token)});
        localStorage.setItem('token', {json.dumps(hod_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }}""")
    page_mobile_hod.reload(wait_until="domcontentloaded", timeout=30000)
    page_mobile_hod.wait_for_timeout(9000)

    shot_hod_mobile = os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_MOBILE.png")
    page_mobile_hod.screenshot(path=shot_hod_mobile)
    print(f"Captured: {shot_hod_mobile}")
    ctx_mobile_hod.close()

    ctx_hod.close()
    browser.close()

print("[4/4] Portal redesign visual verification completed successfully!")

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
    token = resp.json()["access_token"]
    resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    return token, json.dumps(resp_me.json())

print("Logging in...", flush=True)
p_token, p_user = login("principal", "PrincipalPass123!")
h_token, h_user = login("hod_cse", "HodPass123!")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])

    # =========================================================================
    # 1. PRINCIPAL PORTAL COMPREHENSIVE
    # =========================================================================
    print("Testing Principal...", flush=True)
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(2000)

    # Light Theme
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(p_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(p_user)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(p_token)});
        localStorage.setItem('token', {json.dumps(p_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(12000)

    page.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DASHBOARD_LIGHT.png"))
    print("Captured Principal Light Dashboard", flush=True)

    # Click on Departments tab in Principal (tab 2)
    # The top tabs in Principal are: Overview (0), Departments (1), Attendance (2), Reports (3), Announcements (4), Support (5)
    page.mouse.click(185, 80)
    page.wait_for_timeout(3000)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DEPARTMENTS_LIGHT.png"))
    print("Captured Principal Departments Tab", flush=True)

    # Click on Attendance tab in Principal (tab 3)
    page.mouse.click(270, 80)
    page.wait_for_timeout(3000)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_ATTENDANCE_LIGHT.png"))
    print("Captured Principal Attendance Tab", flush=True)

    # Switch Principal to Dark
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(12000)

    page.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DASHBOARD_DARK.png"))
    print("Captured Principal Dark Dashboard", flush=True)

    # Principal Dark Departments
    page.mouse.click(185, 80)
    page.wait_for_timeout(3000)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_PRINCIPAL_DEPARTMENTS_DARK.png"))
    print("Captured Principal Departments Dark", flush=True)

    ctx.close()

    # =========================================================================
    # 2. HOD PORTAL COMPREHENSIVE
    # =========================================================================
    print("Testing HOD...", flush=True)
    ctx_h = browser.new_context(viewport={"width": 1280, "height": 800})
    page_h = ctx_h.new_page()

    page_h.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page_h.wait_for_timeout(2000)

    page_h.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(h_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(h_user)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(h_token)});
        localStorage.setItem('token', {json.dumps(h_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    page_h.reload(wait_until="domcontentloaded", timeout=30000)
    page_h.wait_for_timeout(12000)

    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_LIGHT.png"))
    print("Captured HOD Light Dashboard", flush=True)

    # Click on Students tab (bottom nav index 1: ~300px from left at y=760)
    page_h.mouse.click(384, 940) # Wait, viewport is 800 height! Bottom nav is around y=760
    page_h.mouse.click(300, 760)
    page_h.wait_for_timeout(4000)
    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_STUDENTS_LIGHT.png"))
    print("Captured HOD Students Tab Light", flush=True)

    # Click on Timetable tab (index 2: ~500px at y=760)
    page_h.mouse.click(500, 760)
    page_h.wait_for_timeout(4000)
    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_TIMETABLE_LIGHT.png"))
    print("Captured HOD Timetable Tab Light", flush=True)

    # Click on Substitute tab (index 3: ~700px at y=760)
    page_h.mouse.click(700, 760)
    page_h.wait_for_timeout(4000)
    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_SUBSTITUTE_LIGHT.png"))
    print("Captured HOD Substitute Tab Light", flush=True)

    # Switch HOD to Dark
    page_h.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page_h.reload(wait_until="domcontentloaded", timeout=30000)
    page_h.wait_for_timeout(12000)

    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_DARK.png"))
    print("Captured HOD Dark Dashboard", flush=True)

    # HOD Dark Timetable
    page_h.mouse.click(500, 760)
    page_h.wait_for_timeout(4000)
    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_TIMETABLE_DARK.png"))
    print("Captured HOD Timetable Dark", flush=True)

    # HOD Dark Substitute
    page_h.mouse.click(700, 760)
    page_h.wait_for_timeout(4000)
    page_h.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_SUBSTITUTE_DARK.png"))
    print("Captured HOD Substitute Dark", flush=True)

    # Mobile HOD View
    ctx_m = browser.new_context(viewport={"width": 375, "height": 812})
    p_m = ctx_m.new_page()
    p_m.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    p_m.wait_for_timeout(2000)
    p_m.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(h_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(h_user)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(h_token)});
        localStorage.setItem('token', {json.dumps(h_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }}""")
    p_m.reload(wait_until="domcontentloaded", timeout=30000)
    p_m.wait_for_timeout(13000)

    p_m.screenshot(path=os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_DASHBOARD_MOBILE.png"))
    print("Captured HOD Mobile Dark Dashboard", flush=True)
    ctx_m.close()

    ctx_h.close()
    browser.close()

print("All tab verification captures completed!", flush=True)

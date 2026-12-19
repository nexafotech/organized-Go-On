import os
import time
import json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
BASE_URL = 'http://127.0.0.1:3000'
API_URL = 'http://127.0.0.1:8000'
ARTIFACT_DIR = r'C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d'

print('Authenticating test accounts...')
# 1. Login as HOD
r_hod = httpx.post(f'{API_URL}/api/v1/auth/login', json={'username_or_email': 'hod_cse', 'password': 'HodPass123!'})
assert r_hod.status_code == 200, f'HOD login failed: {r_hod.text}'
hod_token = r_hod.json()['access_token']
r_hod_me = httpx.get(f'{API_URL}/api/v1/auth/me', headers={'Authorization': f'Bearer {hod_token}'})
hod_user_str = json.dumps(r_hod_me.json())

# 2. Login as Principal
r_prin = httpx.post(f'{API_URL}/api/v1/auth/login', json={'username_or_email': 'principal', 'password': 'PrincipalPass123!'})
assert r_prin.status_code == 200, f'Principal login failed: {r_prin.text}'
prin_token = r_prin.json()['access_token']
r_prin_me = httpx.get(f'{API_URL}/api/v1/auth/me', headers={'Authorization': f'Bearer {prin_token}'})
prin_user_str = json.dumps(r_prin_me.json())

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=['--no-sandbox', '--disable-gpu']
    )

    # ─────────────────────────────────────────────────────────────
    # PART 1: MOBILE VIEWPORT (360 x 780)
    # ─────────────────────────────────────────────────────────────
    context_mobile = browser.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2)
    page = context_mobile.new_page()

    # 1. HOD Mobile Light Overview
    page.goto(BASE_URL, wait_until='networkidle')
    page.evaluate(f'''() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_theme_mode', 'light');
    }}''')
    page.reload(wait_until='networkidle')
    time.sleep(6)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'hod_mobile_after_light.png'))
    print('[1/8] Captured hod_mobile_after_light.png')

    # Toggle to dark mode by clicking Theme Toggle icon in AppBar (around x=295, y=30)
    page.mouse.click(295, 30)
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'hod_mobile_after_dark.png'))
    print('[2/8] Captured hod_mobile_after_dark.png')

    # 3. HOD Support Tab in Dark mode (5th bottom nav item: x ~ 324, y ~ 750)
    page.mouse.click(324, 750)
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'hod_support_tab_after_dark.png'))
    print('[3/8] Captured hod_support_tab_after_dark.png')

    # 4. Open "Raise Ticket" modal in Dark mode (button is at top-right of Support tab: x ~ 290, y ~ 85)
    page.mouse.click(290, 85)
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'hod_support_modal_after_dark.png'))
    print('[4/8] Captured hod_support_modal_after_dark.png')

    # Dismiss modal (tap barrier outside)
    page.mouse.click(180, 50)
    time.sleep(1)

    # 5. Switch to Light mode and capture Support modal in Light mode
    page.mouse.click(295, 30) # Theme toggle
    time.sleep(2)
    page.mouse.click(290, 85) # Raise Ticket button
    time.sleep(2)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'hod_support_modal_after_light.png'))
    print('[5/8] Captured hod_support_modal_after_light.png')

    # Dismiss modal
    page.mouse.click(180, 50)
    time.sleep(1)

    # 6. Principal Mobile Light Overview
    page.evaluate(f'''() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(prin_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(prin_user_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_theme_mode', 'light');
    }}''')
    page.reload(wait_until='networkidle')
    time.sleep(6)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'principal_mobile_after_light.png'))
    print('[6/8] Captured principal_mobile_after_light.png')

    # 7. Principal Mobile Dark Overview (Theme toggle is around x=295, y=30)
    page.mouse.click(295, 30)
    time.sleep(3)
    page.screenshot(path=os.path.join(ARTIFACT_DIR, 'principal_mobile_after_dark.png'))
    print('[7/8] Captured principal_mobile_after_dark.png')

    context_mobile.close()

    # ─────────────────────────────────────────────────────────────
    # PART 2: DESKTOP / TABLET VIEWPORT (1280 x 800)
    # ─────────────────────────────────────────────────────────────
    context_desktop = browser.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1)
    page_d = context_desktop.new_page()

    # Desktop HOD
    page_d.goto(BASE_URL, wait_until='networkidle')
    page_d.evaluate(f'''() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(hod_user_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_theme_mode', 'light');
    }}''')
    page_d.reload(wait_until='networkidle')
    time.sleep(5)
    page_d.screenshot(path=os.path.join(ARTIFACT_DIR, 'desktop_hod_after.png'))
    print('[8/8] Captured desktop_hod_after.png')

    # Desktop Principal
    page_d.evaluate(f'''() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(prin_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(prin_user_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_theme_mode', 'light');
    }}''')
    page_d.reload(wait_until='networkidle')
    time.sleep(5)
    page_d.screenshot(path=os.path.join(ARTIFACT_DIR, 'desktop_principal_after.png'))
    print('Captured desktop_principal_after.png')

    browser.close()

print('ALL AFTER SCREENSHOTS CAPTURED WITH REAL THEME SWITCHING!')

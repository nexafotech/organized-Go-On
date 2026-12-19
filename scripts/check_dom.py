from playwright.sync_api import sync_playwright
import json, time, os, httpx

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"

resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
token = resp.json()["access_token"]
resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_json_str = json.dumps(resp_me.json())

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
    )
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.goto(BASE_URL, wait_until="networkidle")
    time.sleep(2)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")
    page.reload(wait_until="networkidle")
    time.sleep(6)
    print("Page title:", page.title())
    # Check elements in DOM
    flt_views = page.locator("flt-glass-pane, flutter-view").count()
    print("Flutter views:", flt_views)
    browser.close()

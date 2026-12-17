import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:8000"

resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "hod_cse", "password": "HodPass123!"})
token = resp.json()["access_token"]
resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_data = resp_me.json()
user_json_str = json.dumps(user_data)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    page.on("console", lambda msg: print(f"[CONSOLE {msg.type}] {msg.text}"))
    page.on("requestfailed", lambda req: print(f"[REQ FAILED] {req.url}: {req.failure}"))

    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(2000)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")

    page.reload(wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(10000) # Give 10 seconds

    browser.close()

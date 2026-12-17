import os
import sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000/admin#hod-management"

from app.core.security import create_access_token

admin_token = create_access_token(1, role="ADMIN")

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.add_cookies([{
        "name": "am_token",
        "value": admin_token,
        "domain": "127.0.0.1",
        "path": "/"
    }])
    page = context.new_page()

    console_logs = []
    page.on("console", lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))
    page.on("pageerror", lambda err: console_logs.append(f"[PAGE ERROR] {err}"))

    response_logs = []
    page.on("response", lambda res: response_logs.append(f"{res.status} {res.request.method} {res.url}"))

    print("Navigating to:", BASE_URL)
    page.goto("http://127.0.0.1:8000/admin", wait_until="networkidle", timeout=30000)
    page.evaluate(f"""() => {{
        localStorage.setItem('access_token', {json.dumps(admin_token)});
        localStorage.setItem('token', {json.dumps(admin_token)});
        sessionStorage.setItem('token', {json.dumps(admin_token)});
    }}""")

    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(4)

    print("\n--- Console Logs ---")
    for log in console_logs:
        print(log)

    print("\n--- API Responses ---")
    for r in response_logs:
        if "api" in r:
            print(r)

    # Check table content
    table_html = page.evaluate("() => document.querySelector('#hodAccountsTable tbody')?.innerHTML")
    print("\n--- Table InnerHTML ---")
    print(table_html)

    # Save screenshot
    os.makedirs("report/screenshots", exist_ok=True)
    shot_path = os.path.abspath("report/screenshots/hod_accounts_debug.png")
    page.screenshot(path=shot_path)
    print("\nScreenshot saved to:", shot_path)

    browser.close()

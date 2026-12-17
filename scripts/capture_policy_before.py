import os, sys, time
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

resp = httpx.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None, headless=True)
    context = browser.new_context(viewport={"width": 1440, "height": 1100})
    page = context.new_page()

    page.goto(f"{BASE_URL}/admin", wait_until="networkidle")
    page.evaluate(f"""(tok) => {{
        localStorage.setItem('access_token', tok);
        localStorage.setItem('token', tok);
        sessionStorage.setItem('token', tok);
        document.cookie = `am_token=${{tok}}; path=/; max-age=86400; SameSite=Lax`;
    }}""", token)

    page.reload(wait_until="networkidle")
    time.sleep(2)

    # Switch to Policy & Settings tab
    print("Switching to Policy & Settings tab...")
    page.evaluate("() => switchTab('settings')")
    time.sleep(2)

    shot = os.path.join(ARTIFACTS_DIR, "policy_01_before_complicated_screen.png")
    page.screenshot(path=shot, full_page=False)
    print(f"Captured: {shot}")

    browser.close()

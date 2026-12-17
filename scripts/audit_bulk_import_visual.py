import os
import time
import requests
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"

def run_visual_audit():
    res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
    if res.status_code != 200:
        print(f"Login failed: {res.status_code}")
        return
    token = res.json()["access_token"]
    print("Admin token obtained.")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        
        # 1. Desktop inspection
        context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = context.new_page()
        page.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
        """)
        
        console_logs = []
        network_errors = []
        page.on("console", lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))
        page.on("response", lambda resp: network_errors.append(f"{resp.status} {resp.url}") if resp.status >= 400 else None)

        page.goto(f"{BASE_URL}/admin#bulk-import", wait_until="networkidle")
        time.sleep(2)
        page.evaluate("if (typeof switchTab === 'function') switchTab('bulk-import');")
        time.sleep(2)

        # Inspect elements
        print("Page Title:", page.title())
        sections = page.query_selector_all("section.tab-content, div.tab-pane, div[id*='import']")
        for s in sections:
            sid = s.get_attribute("id")
            sclass = s.get_attribute("class")
            if sid:
                print(f"Section id={sid}, class={sclass}, visible={s.is_visible()}")

        # Check the import cards / forms
        cards = page.query_selector_all("#bulk-import .card, #bulk-import .import-card, #bulk-import h2, #bulk-import h3, #bulk-import h4")
        print(f"Bulk import headings/cards found: {len(cards)}")
        for c in cards:
            txt = c.inner_text().strip().split("\n")[0]
            print(f"  Element: {txt}")

        shot_desktop = os.path.join(ARTIFACT_DIR, "bulk_import_audit_desktop.png")
        page.screenshot(path=shot_desktop, full_page=True)
        print("Desktop screenshot saved:", shot_desktop)

        # 2. Responsive mobile inspection
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        page_mobile = context_mobile.new_page()
        page_mobile.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
        """)
        page_mobile.goto(f"{BASE_URL}/admin#bulk-import", wait_until="networkidle")
        time.sleep(2)
        page_mobile.evaluate("if (typeof switchTab === 'function') switchTab('bulk-import');")
        time.sleep(2)
        shot_mobile = os.path.join(ARTIFACT_DIR, "bulk_import_audit_mobile.png")
        page_mobile.screenshot(path=shot_mobile, full_page=True)
        print("Mobile screenshot saved:", shot_mobile)

        print(f"Console logs: {len(console_logs)}")
        for l in console_logs:
            if "error" in l.lower() or "warn" in l.lower():
                print("  LOG:", l)

        print(f"Network errors: {len(network_errors)}")
        for err in network_errors:
            print("  ERR:", err)

        browser.close()
    print("Phase 1 visual audit complete.")

if __name__ == "__main__":
    run_visual_audit()

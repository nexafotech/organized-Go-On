import os
import time
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 420, "height": 840})
    page = context.new_page()

    print("Navigating to http://127.0.0.1:8000...", flush=True)
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(5)

    shot = os.path.join(SCREENSHOTS_DIR, "flutter_web_initial.png")
    page.screenshot(path=shot)
    print(f"Captured initial screenshot: {shot}", flush=True)

    # Let's inspect localStorage keys
    storage = page.evaluate("() => Object.keys(localStorage).map(k => ({key: k, val: localStorage.getItem(k)}))")
    print("LocalStorage entries:", len(storage), flush=True)
    for item in storage:
        # truncate val if long
        v = str(item['val'])
        if len(v) > 80:
            v = v[:80] + '...'
        print(f"  {item['key']}: {v}", flush=True)

    browser.close()

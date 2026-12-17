import os
import time
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://localhost:3000"
SCREENSHOTS_DIR = os.path.abspath("reports/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

print(f"Connecting to Flutter Web at {BASE_URL}...", flush=True)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 412, "height": 915})
    page = context.new_page()

    try:
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(6)

        shot = os.path.join(SCREENSHOTS_DIR, "flutter_web_live_browser.png")
        page.screenshot(path=shot)
        print(f"Captured live browser screenshot: {shot}", flush=True)
    except Exception as e:
        print(f"Error during browser verification: {e}", flush=True)
    finally:
        browser.close()

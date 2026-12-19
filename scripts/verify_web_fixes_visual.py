import os
from playwright.sync_api import sync_playwright

OUTPUT_DIR = r"e:\originalam\GO-ON_FINAL_AUDIT\SCREENSHOTS\WEB_FIXES"
os.makedirs(OUTPUT_DIR, exist_ok=True)

LOCAL_URL = "http://127.0.0.1:3000"

def test_web_screens():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        
        page.on("console", lambda msg: print(f"[CONSOLE {msg.type}] {msg.text}"))
        page.on("pageerror", lambda err: print(f"[PAGE ERROR] {err}"))
        page.on("requestfailed", lambda req: print(f"[REQUEST FAILED] {req.url} {req.failure}"))

        print(f"Navigating to {LOCAL_URL}...")
        page.goto(LOCAL_URL)
        
        # Wait up to 15 seconds for Flutter to finish initializing
        for i in range(15):
            page.wait_for_timeout(1000)
            text = page.evaluate("() => document.body.innerText")
            if text and ("Welcome" in text or "Server" in text):
                print(f"Flutter rendered after {i+1}s: {text[:60]}")
                break
        
        login_desktop = os.path.join(OUTPUT_DIR, "01_WEB_LOGIN_DESKTOP_FIXED.png")
        page.screenshot(path=login_desktop)
        print(f"Captured: {login_desktop}")

        # Server down test
        server_down_url = f"{LOCAL_URL}?server_unavailable=true&error=ClientException:+Failed+to+fetch,+uri=https://go-on-backend-50047183810.development.catalystappsail.in/health"
        print(f"Navigating to {server_down_url}...")
        page.goto(server_down_url)
        for i in range(15):
            page.wait_for_timeout(1000)
            text = page.evaluate("() => document.body.innerText")
            if text and ("Server" in text or "Connection" in text):
                print(f"Server down rendered after {i+1}s: {text[:60]}")
                break

        server_down_desktop = os.path.join(OUTPUT_DIR, "02_WEB_SERVER_UNAVAILABLE_DESKTOP_FIXED.png")
        page.screenshot(path=server_down_desktop)
        print(f"Captured: {server_down_desktop}")

        browser.close()

if __name__ == "__main__":
    test_web_screens()

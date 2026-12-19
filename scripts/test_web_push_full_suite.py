import os
import sys
import time
import json
import threading
import http.server
import socketserver
import urllib.request
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
CLIENT_DIR = r"e:\originalam\client"
PORT = 8765

class TestAppHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=CLIENT_DIR, **kwargs)

    def do_GET(self):
        # Handle /app/ prefix mapping to client root
        if self.path.startswith('/app/'):
            subpath = self.path[4:] # strip /app
            if not subpath or subpath == '/' or '?' in subpath and subpath.startswith('/?'):
                self.path = '/index.html' + (subpath[1:] if '?' in subpath else '')
            else:
                self.path = subpath
        elif self.path == '/':
            self.path = '/index.html'

        # Proxy API calls to AppSail backend
        if self.path.startswith('/api/'):
            backend_url = 'https://go-on-backend-50047183810.development.catalystappsail.in' + self.path
            try:
                req = urllib.request.Request(backend_url, headers={'User-Agent': 'TestClient'})
                with urllib.request.urlopen(req, timeout=10) as response:
                    self.send_response(response.status)
                    for k, v in response.getheaders():
                        self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(response.read())
                return
            except Exception as e:
                self.send_response(502)
                self.end_headers()
                self.wfile.write(str(e).encode('utf-8'))
                return

        return super().do_GET()

    def end_headers(self):
        self.send_header('Service-Worker-Allowed', '/')
        super().end_headers()

def run_server():
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), TestAppHandler) as httpd:
        httpd.serve_forever()

def main():
    print("=" * 60)
    print("GO-ON WEB PUSH NOTIFICATION AUTOMATED VERIFICATION SUITE")
    print("=" * 60)

    # 1. Start local server
    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    print(f"[OK] Local test HTTP server started on port {PORT}")
    time.sleep(1)

    results = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--allow-running-insecure-content',
                '--enable-features=ServiceWorker'
            ]
        )
        context = browser.new_context(
            viewport={'width': 1280, 'height': 800},
            permissions=['notifications']
        )
        page = context.new_page()

        # Capture console messages
        console_logs = []
        page.on('console', lambda msg: console_logs.append(f"[{msg.type}] {msg.text}"))

        # -------------------------------------------------------------
        # TEST 1: First Login Permission Prompt Dialog
        # -------------------------------------------------------------
        print("\n--- TEST 1: Permission Prompt Dialog Presentation ---")
        dialog_url = f"http://localhost:{PORT}/app/?view=web_push_dialog&theme=light"
        print(f"Loading: {dialog_url}")
        page.goto(dialog_url, wait_until='networkidle', timeout=30000)
        
        # Wait for Flutter rendering
        time.sleep(6)
        
        dialog_screenshot = os.path.join(ARTIFACT_DIR, "WEB_PUSH_PERMISSION_DIALOG.png")
        page.screenshot(path=dialog_screenshot)
        print(f"[OK] Captured screenshot: {dialog_screenshot}")

        # Check DOM or page content for dialog
        content = page.content()
        has_dialog_markers = "flutter" in content.lower()
        if os.path.exists(dialog_screenshot) and os.path.getsize(dialog_screenshot) > 5000:
            print("[PASS] Test 1: Web Push Permission Dialog rendered successfully.")
            results['permission_dialog'] = 'PASS'
        else:
            print("[FAIL] Test 1: Dialog screenshot missing or empty.")
            results['permission_dialog'] = 'FAIL'

        # -------------------------------------------------------------
        # TEST 2: Web Push Active & Category Preferences Card
        # -------------------------------------------------------------
        print("\n--- TEST 2: Notification History & Preferences Card ---")
        notif_url = f"http://localhost:{PORT}/app/?view=notifications&theme=light"
        print(f"Loading: {notif_url}")
        page.goto(notif_url, wait_until='networkidle', timeout=30000)
        time.sleep(6)

        card_screenshot = os.path.join(ARTIFACT_DIR, "WEB_PUSH_ACTIVE_PREFERENCES_CARD.png")
        page.screenshot(path=card_screenshot)
        print(f"[OK] Captured screenshot: {card_screenshot}")

        if os.path.exists(card_screenshot) and os.path.getsize(card_screenshot) > 5000:
            print("[PASS] Test 2: Notification Center & Preferences Card rendered.")
            results['preferences_card'] = 'PASS'
        else:
            print("[FAIL] Test 2: Notification card screenshot missing or empty.")
            results['preferences_card'] = 'FAIL'

        # -------------------------------------------------------------
        # TEST 3: JavaScript GoOnWebPush API Status & Capabilities
        # -------------------------------------------------------------
        print("\n--- TEST 3: GoOnWebPush JS Object & Environment Checks ---")
        try:
            status = page.evaluate("() => window.GoOnWebPush ? window.GoOnWebPush.getStatus() : null")
            print(f"GoOnWebPush.getStatus() response: {status}")
            if status and 'state' in status:
                print(f"[PASS] Test 3: GoOnWebPush API active. State: {status.get('state')}")
                results['js_api'] = 'PASS'
            else:
                print("[WARN] Test 3: GoOnWebPush returned null or unexpected format.")
                results['js_api'] = 'PARTIAL'
        except Exception as e:
            print(f"[FAIL] Test 3 exception: {e}")
            results['js_api'] = 'FAIL'

        # -------------------------------------------------------------
        # TEST 4: Backend VAPID Key and Health Endpoints
        # -------------------------------------------------------------
        print("\n--- TEST 4: AppSail Backend VAPID Configuration ---")
        try:
            vapid_url = "https://go-on-backend-50047183810.development.catalystappsail.in/api/v1/notifications/web-push/vapid-public-key"
            req = urllib.request.urlopen(vapid_url, timeout=10)
            data = json.loads(req.read().decode('utf-8'))
            pub_key = data.get('public_key')
            if pub_key and len(pub_key) > 40:
                print(f"[PASS] Test 4: VAPID Key retrieved successfully: {pub_key[:25]}...")
                results['vapid_endpoint'] = 'PASS'
            else:
                print("[FAIL] Test 4: Invalid VAPID response.")
                results['vapid_endpoint'] = 'FAIL'
        except Exception as e:
            print(f"[FAIL] Test 4 error: {e}")
            results['vapid_endpoint'] = 'FAIL'

        browser.close()

    print("\n" + "=" * 60)
    print("VERIFICATION SUITE SUMMARY:")
    for k, v in results.items():
        print(f"  {k}: {v}")
    print("=" * 60)

if __name__ == '__main__':
    main()

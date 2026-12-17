import os
import sys
import time
import json
import threading
import http.server
import socketserver
import urllib.request
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath("."))
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
CLIENT_DIR = r"e:\originalam\client"
PORT = 8766

class TestAppHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=CLIENT_DIR, **kwargs)

    def do_GET(self):
        if self.path.startswith('/app/'):
            subpath = self.path[4:]
            if not subpath or subpath == '/' or '?' in subpath and subpath.startswith('/?'):
                self.path = '/index.html' + (subpath[1:] if '?' in subpath else '')
            else:
                self.path = subpath
        elif self.path == '/':
            self.path = '/index.html'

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
    print("PLAYWRIGHT AUTHENTICATED WEB PUSH NOTIFICATION VERIFICATION")
    print("=" * 60)

    # Log in as admin to AppSail to get an authentic live session token
    login_payload = json.dumps({'username_or_email': 'admin', 'password': 'AdminPass123!'}).encode('utf-8')
    req = urllib.request.Request(
        'https://go-on-backend-50047183810.development.catalystappsail.in/api/v1/auth/login',
        data=login_payload,
        headers={'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req) as resp:
        login_res = json.loads(resp.read().decode('utf-8'))
    token = login_res['access_token']

    # Fetch authentic profile
    req_me = urllib.request.Request(
        'https://go-on-backend-50047183810.development.catalystappsail.in/api/v1/auth/me',
        headers={'Authorization': f'Bearer {token}'}
    )
    with urllib.request.urlopen(req_me) as resp:
        user_cache = json.loads(resp.read().decode('utf-8'))

    t = threading.Thread(target=run_server, daemon=True)
    t.start()
    time.sleep(1)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-web-security',
                '--enable-features=ServiceWorker'
            ]
        )
        context = browser.new_context(
            viewport={'width': 1280, 'height': 850},
            permissions=['notifications']
        )
        page = context.new_page()

        # Set local storage before navigating
        page.goto(f"http://localhost:{PORT}/app/?theme=light")
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', '"{token}"');
            localStorage.setItem('flutter.pref_cached_user', '{json.dumps(json.dumps(user_cache))}');
            localStorage.setItem('flutter.pref_web_push_prompt_dismissed', 'false');
            localStorage.setItem('flutter.pref_notif_cat_attendance', 'true');
            localStorage.setItem('flutter.pref_notif_cat_timetable', 'true');
            localStorage.setItem('flutter.pref_notif_cat_substitutions', 'true');
            localStorage.setItem('flutter.pref_notif_cat_announcements', 'true');
        }}""")

        # 1. Capture Dialog
        print("\n[1] Capturing Permission Dialog...")
        page.goto(f"http://localhost:{PORT}/app/?view=web_push_dialog&theme=light")
        time.sleep(6)
        dialog_path = os.path.join(ARTIFACT_DIR, "WEB_PUSH_PERMISSION_DIALOG.png")
        page.screenshot(path=dialog_path)
        print(f"Captured: {dialog_path}")

        # 2. Capture Notification History with WebPushNotificationCard
        print("\n[2] Capturing Notification History with WebPushNotificationCard...")
        page.goto(f"http://localhost:{PORT}/app/?view=notifications&theme=light")
        time.sleep(7)
        notif_path = os.path.join(ARTIFACT_DIR, "WEB_PUSH_ACTIVE_PREFERENCES_CARD.png")
        page.screenshot(path=notif_path)
        print(f"Captured: {notif_path}")

        browser.close()

    print("\n[DONE] Captured authenticated screenshots.")

if __name__ == '__main__':
    main()

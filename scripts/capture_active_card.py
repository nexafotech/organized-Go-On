import os
import sys
import threading
import http.server
import socketserver
import urllib.request
import json
import time
from playwright.sync_api import sync_playwright

CLIENT_DIR = r"e:\originalam\client"
PORT = 8770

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
                headers = {}
                for h in ['authorization', 'content-type', 'accept']:
                    if h in self.headers:
                        headers[h] = self.headers[h]
                req = urllib.request.Request(backend_url, headers=headers)
                try:
                    with urllib.request.urlopen(req, timeout=10) as response:
                        self.send_response(response.status)
                        for k, v in response.getheaders():
                            self.send_header(k, v)
                        self.end_headers()
                        self.wfile.write(response.read())
                    return
                except urllib.error.HTTPError as he:
                    self.send_response(he.code)
                    for k, v in he.headers.items():
                        self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(he.read())
                    return
            except Exception as e:
                self.send_response(502)
                self.end_headers()
                self.wfile.write(str(e).encode('utf-8'))
                return

        return super().do_GET()

def run_server():
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), TestAppHandler) as httpd:
        httpd.serve_forever()

def main():
    t_server = threading.Thread(target=run_server, daemon=True)
    t_server.start()
    time.sleep(1)

    req = urllib.request.Request(
        'https://go-on-backend-50047183810.development.catalystappsail.in/api/v1/auth/login',
        data=json.dumps({'username_or_email': 'admin', 'password': 'AdminPass123!'}).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    t = json.loads(urllib.request.urlopen(req).read())['access_token']

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width': 1280, 'height': 950})
        
        # Init script to mock GoOnWebPush.getStatus to enabled
        context.add_init_script("""
            Object.defineProperty(window, 'Notification', {
                value: { permission: 'granted', requestPermission: async () => 'granted' },
                writable: true
            });
            window.addEventListener('DOMContentLoaded', () => {
                if (window.GoOnWebPush) {
                    window.GoOnWebPush.getStatus = async () => ({
                        state: 'enabled',
                        platform: 'desktop_web',
                        permission: 'granted',
                        endpoint: 'https://fcm.googleapis.com/fcm/send/active-token-mock'
                    });
                }
            });
        """)
        
        page = context.new_page()
        page.goto('http://localhost:8770/app/?theme=light')
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_custom_backend_url', '"http://localhost:8770"');
            localStorage.setItem('flutter.pref_backup_auth_token', '"{t}"');
            localStorage.setItem('flutter.pref_cached_user', '{{"id": 1, "username": "admin", "role": "ADMIN"}}');
            localStorage.setItem('flutter.pref_notif_cat_attendance', 'true');
            localStorage.setItem('flutter.pref_notif_cat_timetable', 'true');
            localStorage.setItem('flutter.pref_notif_cat_substitutions', 'true');
            localStorage.setItem('flutter.pref_notif_cat_announcements', 'true');
        }}""")

        print("Navigating to notification center...")
        page.goto('http://localhost:8770/app/?view=notifications&theme=light')
        time.sleep(7)

        out_path = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\WEB_PUSH_ACTIVE_PREFERENCES_CARD.png'
        page.screenshot(path=out_path)
        print(f"Captured: {out_path}")
        browser.close()

if __name__ == '__main__':
    main()

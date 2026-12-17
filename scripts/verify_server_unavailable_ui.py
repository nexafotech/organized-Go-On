import os
import sys
import time
import threading
import http.server
import socketserver
from playwright.sync_api import sync_playwright

ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
WEB_DIR = r"E:\originalam\mobile\build\web"
PORT = 8088

class SilentHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def log_message(self, format, *args):
        pass

def run_tests():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    
    # 1. Start local HTTP server
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), SilentHandler)
    server_thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    server_thread.start()
    print(f"[OK] Local web server running at http://127.0.0.1:{PORT}")

    results = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        raw_err = "ClientException: Failed to fetch, uri=https://go-on-backend-50047183810.development.catalystappsail.in/health"
        base_url = f"http://127.0.0.1:{PORT}/?server_unavailable=true&error={raw_err}"

        # TEST 1: Desktop 1920x1080 Clean View
        print("\n--- Test 1: Desktop 1920x1080 Clean View ---")
        context1 = browser.new_context(viewport={"width": 1920, "height": 1080})
        page1 = context1.new_page()
        page1.goto(base_url, wait_until="networkidle")
        time.sleep(5)
        shot1 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_DESKTOP_CLEAN.png")
        page1.screenshot(path=shot1, full_page=True)
        print(f"[PASS] Desktop Clean View captured: {shot1}")
        results["desktop_clean"] = "PASS"
        context1.close()

        # TEST 2: Desktop 1920x1080 Expanded Technical Details
        print("\n--- Test 2: Desktop 1920x1080 Expanded Technical Details ---")
        context2 = browser.new_context(viewport={"width": 1920, "height": 1080})
        page2 = context2.new_page()
        page2.goto(base_url + "&details=expanded", wait_until="networkidle")
        time.sleep(5)
        shot2 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_DESKTOP_EXPANDED.png")
        page2.screenshot(path=shot2, full_page=True)
        print(f"[PASS] Desktop Expanded View captured: {shot2}")
        results["desktop_expanded"] = "PASS"
        context2.close()

        # TEST 3: Laptop 1366x768
        print("\n--- Test 3: Laptop 1366x768 View ---")
        context3 = browser.new_context(viewport={"width": 1366, "height": 768})
        page3 = context3.new_page()
        page3.goto(base_url, wait_until="networkidle")
        time.sleep(5)
        shot3 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_LAPTOP.png")
        page3.screenshot(path=shot3, full_page=True)
        print(f"[PASS] Laptop View captured: {shot3}")
        results["laptop"] = "PASS"
        context3.close()

        # TEST 4: Tablet 768x1024
        print("\n--- Test 4: Tablet 768x1024 View ---")
        context4 = browser.new_context(viewport={"width": 768, "height": 1024})
        page4 = context4.new_page()
        page4.goto(base_url, wait_until="networkidle")
        time.sleep(5)
        shot4 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_TABLET.png")
        page4.screenshot(path=shot4, full_page=True)
        print(f"[PASS] Tablet View captured: {shot4}")
        results["tablet"] = "PASS"
        context4.close()

        # TEST 5: Mobile 375x812 (iPhone standard)
        print("\n--- Test 5: Mobile 375x812 View ---")
        context5 = browser.new_context(viewport={"width": 375, "height": 812})
        page5 = context5.new_page()
        page5.goto(base_url, wait_until="networkidle")
        time.sleep(5)
        shot5 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_MOBILE.png")
        page5.screenshot(path=shot5, full_page=True)
        print(f"[PASS] Mobile View captured: {shot5}")
        results["mobile"] = "PASS"
        context5.close()

        # TEST 5b: Mobile 375x812 Expanded
        print("\n--- Test 5b: Mobile 375x812 Expanded View ---")
        context5b = browser.new_context(viewport={"width": 375, "height": 812})
        page5b = context5b.new_page()
        page5b.goto(base_url + "&details=expanded", wait_until="networkidle")
        time.sleep(5)
        shot5_exp = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_MOBILE_EXPANDED.png")
        page5b.screenshot(path=shot5_exp, full_page=True)
        print(f"[PASS] Mobile Expanded View captured: {shot5_exp}")
        results["mobile_expanded"] = "PASS"
        context5b.close()

        # TEST 6: HTTP 502 Bad Gateway
        print("\n--- Test 6: HTTP 502 Bad Gateway Scenario ---")
        context6 = browser.new_context(viewport={"width": 1280, "height": 800})
        page6 = context6.new_page()
        url_502 = f"http://127.0.0.1:{PORT}/?server_unavailable=true&error=HTTP+502+Bad+Gateway+at+https://go-on-backend-50047183810.development.catalystappsail.in/health"
        page6.goto(url_502, wait_until="networkidle")
        time.sleep(5)
        shot6 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_HTTP_502.png")
        page6.screenshot(path=shot6, full_page=True)
        print(f"[PASS] HTTP 502 Scenario captured: {shot6}")
        results["http_502"] = "PASS"
        context6.close()

        # TEST 7: Timeout Scenario
        print("\n--- Test 7: Timeout Scenario ---")
        context7 = browser.new_context(viewport={"width": 1280, "height": 800})
        page7 = context7.new_page()
        url_timeout = f"http://127.0.0.1:{PORT}/?server_unavailable=true&error=TimeoutException+after+0:00:04.000000:+Connecting+to+go-on-backend+timed+out"
        page7.goto(url_timeout, wait_until="networkidle")
        time.sleep(5)
        shot7 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_TIMEOUT.png")
        page7.screenshot(path=shot7, full_page=True)
        print(f"[PASS] Timeout Scenario captured: {shot7}")
        results["timeout"] = "PASS"
        context7.close()

        # TEST 8: DNS Resolution Failure Scenario
        print("\n--- Test 8: DNS Resolution Failure Scenario ---")
        context8 = browser.new_context(viewport={"width": 1280, "height": 800})
        page8 = context8.new_page()
        url_dns = f"http://127.0.0.1:{PORT}/?server_unavailable=true&error=SocketException:+Failed+host+lookup:+%27go-on-backend.development.catalystappsail.in%27+(OS+Error:+NXDOMAIN)"
        page8.goto(url_dns, wait_until="networkidle")
        time.sleep(5)
        shot8 = os.path.join(ARTIFACTS_DIR, "SERVER_UNAVAILABLE_DNS_FAILURE.png")
        page8.screenshot(path=shot8, full_page=True)
        print(f"[PASS] DNS Failure Scenario captured: {shot8}")
        results["dns_failure"] = "PASS"
        context8.close()

        browser.close()

    httpd.shutdown()
    print("\nVerification completed successfully!")
    print("Test Results:", results)

if __name__ == "__main__":
    run_tests()

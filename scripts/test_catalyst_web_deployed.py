from playwright.sync_api import sync_playwright
import os
import time

WEB_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"
OUTPUT_DIR = r"e:\originalam\GO_ON_MASTER_QA_EVIDENCE\web_testing"
os.makedirs(OUTPUT_DIR, exist_ok=True)

console_logs = []
network_errors = []

def run_web_audit():
    print("=" * 60)
    print("STARTING LIVE DEPLOYED ZOHO CATALYST WEB APPLICATION AUDIT")
    print(f"URL: {WEB_URL}")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # Resolutions to test as requested
        viewports = [
            ("desktop_1920x1080", 1920, 1080),
            ("laptop_1366x768", 1366, 768),
            ("tablet_768x1024", 768, 1024),
            ("mobile_375x812", 375, 812),
        ]

        for vp_name, width, height in viewports:
            print(f"\n[TESTING VIEWPORT] {vp_name} ({width}x{height})")
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()

            page.on("console", lambda msg: console_logs.append(f"[{vp_name}][{msg.type}] {msg.text}"))
            page.on("requestfailed", lambda req: network_errors.append(f"[{vp_name}] FAILED: {req.url} - {req.failure}"))

            # Navigate using domcontentloaded
            response = page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
            status = response.status if response else 0
            print(f"  Navigation response: HTTP {status}, Page Title: '{page.title()}'")
            
            # Wait for client JS to initialize
            page.wait_for_timeout(3000)
            
            # Screenshot Initial Load
            init_shot = os.path.join(OUTPUT_DIR, f"{vp_name}_01_initial_load.png")
            page.screenshot(path=init_shot, full_page=True)
            print(f"  Saved screenshot: {os.path.basename(init_shot)}")

            # If desktop, test tab switching
            if "desktop" in vp_name:
                tabs_to_test = [
                    "dashboard", "academic", "faculty", "students", 
                    "timetable", "attendance", "biometrics", "notifications", "settings"
                ]
                for t in tabs_to_test:
                    try:
                        page.evaluate(f"switchTab('{t}')")
                        page.wait_for_timeout(1000)
                        tab_shot = os.path.join(OUTPUT_DIR, f"desktop_tab_{t}.png")
                        page.screenshot(path=tab_shot, full_page=True)
                        print(f"    Saved tab screenshot: {os.path.basename(tab_shot)}")
                    except Exception as e:
                        print(f"    Error switching to tab {t}: {e}")
            
            # If mobile or tablet, test sidebar toggle
            if "mobile" in vp_name or "tablet" in vp_name:
                menu_btn = page.locator("#mobileMenuBtn")
                if menu_btn.is_visible():
                    menu_btn.click()
                    page.wait_for_timeout(1000)
                    sidebar_shot = os.path.join(OUTPUT_DIR, f"{vp_name}_sidebar_open.png")
                    page.screenshot(path=sidebar_shot)
                    print(f"  Saved sidebar screenshot: {os.path.basename(sidebar_shot)}")

            context.close()

        browser.close()

    print("\n" + "=" * 60)
    print("WEB AUDIT COMPLETE")
    print(f"Total console logs captured: {len(console_logs)}")
    print(f"Total network errors captured: {len(network_errors)}")
    if network_errors:
        print("Network Errors:")
        for err in network_errors[:5]:
            print(f"  {err}")
    print("=" * 60)

if __name__ == "__main__":
    run_web_audit()

from playwright.sync_api import sync_playwright
import os
import time

ADMIN_URL = "https://go-on-backend-50047183810.development.catalystappsail.in/admin"
OUTPUT_DIR = r"e:\originalam\GO_ON_MASTER_QA_EVIDENCE\web_admin"
os.makedirs(OUTPUT_DIR, exist_ok=True)

console_logs = []
network_errors = []

def run_admin_web_audit():
    print("=" * 60)
    print("STARTING LIVE ZOHO CATALYST SUPER ADMIN WEB PORTAL AUDIT")
    print(f"URL: {ADMIN_URL}")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        
        # 1. Desktop Test & Tab Walkthrough
        print("\n[TEST 1] Desktop Resolution (1920x1080)...")
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context.new_page()

        page.on("console", lambda msg: console_logs.append(f"[console.{msg.type}] {msg.text}"))
        page.on("requestfailed", lambda req: network_errors.append(f"FAILED: {req.url} - {req.failure}"))

        res = page.goto(ADMIN_URL, wait_until="domcontentloaded", timeout=25000)
        print(f"  Navigation HTTP {res.status if res else 0}, Title: '{page.title()}'")
        page.wait_for_timeout(2500)

        # Initial dashboard screenshot
        page.screenshot(path=os.path.join(OUTPUT_DIR, "admin_desktop_01_dashboard.png"), full_page=True)
        print("  Saved: admin_desktop_01_dashboard.png")

        # Test tabs
        tabs = [
            "dashboard", "academic", "advisors", "app-updates", "assignments",
            "attendance", "audit", "biometrics", "bulk-import", "faculty",
            "faculty-accountability", "hod-management", "notifications",
            "password-control", "principal-management", "sessions", "settings",
            "students", "support-tickets", "timetable", "users"
        ]

        for t in tabs:
            try:
                page.evaluate(f"switchTab('{t}')")
                page.wait_for_timeout(1200)
                shot_path = os.path.join(OUTPUT_DIR, f"admin_desktop_tab_{t}.png")
                page.screenshot(path=shot_path, full_page=True)
                print(f"  PASS: Tab '{t}' switched and screenshot saved: {os.path.basename(shot_path)}")
            except Exception as e:
                print(f"  FAIL: Tab '{t}' error: {e}")

        context.close()

        # 2. Responsive Viewports Test
        responsive_viewports = [
            ("laptop_1366x768", 1366, 768),
            ("tablet_768x1024", 768, 1024),
            ("mobile_375x812", 375, 812),
        ]

        for vp_name, w, h in responsive_viewports:
            print(f"\n[TEST] Responsive Viewport: {vp_name} ({w}x{h})...")
            context = browser.new_context(viewport={"width": w, "height": h})
            page = context.new_page()
            page.goto(ADMIN_URL, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(2000)
            
            shot_path = os.path.join(OUTPUT_DIR, f"admin_{vp_name}_view.png")
            page.screenshot(path=shot_path, full_page=True)
            print(f"  Saved: {os.path.basename(shot_path)}")

            # Test mobile sidebar toggle
            if "mobile" in vp_name or "tablet" in vp_name:
                try:
                    menu_btn = page.locator("#mobileMenuBtn")
                    if menu_btn.is_visible():
                        menu_btn.click()
                        page.wait_for_timeout(1000)
                        sb_shot = os.path.join(OUTPUT_DIR, f"admin_{vp_name}_sidebar_open.png")
                        page.screenshot(path=sb_shot)
                        print(f"  Saved sidebar open: {os.path.basename(sb_shot)}")
                except Exception as e:
                    print(f"  Mobile sidebar error: {e}")

            context.close()

        browser.close()

    print("\n" + "=" * 60)
    print("SUPER ADMIN WEB AUDIT COMPLETE")
    print(f"Console logs: {len(console_logs)}")
    print(f"Network errors: {len(network_errors)}")
    if network_errors:
        for err in network_errors[:5]:
            print(f"  {err}")
    print("=" * 60)

if __name__ == "__main__":
    run_admin_web_audit()

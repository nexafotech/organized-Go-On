import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def audit_portals(base_url="https://go-on-60091639007.development.catalystserverless.in/app/"):
    print(f"Starting visual audit on {base_url}...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1.0
        )
        page = context.new_page()

        # Step 1: Benchmark Initial Page Load
        t0 = time.time()
        print(f"Navigating to {base_url}...")
        page.goto(base_url, wait_until="commit", timeout=60000)
        
        # Wait for splash removal
        page.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        t_splash = time.time() - t0
        print(f"Splash dismissed in {t_splash:.2f}s!")
        time.sleep(3)

        # Step 2: Login as Principal
        print("Testing Principal Portal...")
        page.keyboard.press("Escape")
        time.sleep(0.5)

        # Focus Register Number / Username
        page.mouse.click(947, 350)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type("principal", delay=50)

        # Focus Password
        page.mouse.click(947, 437)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type("12345678", delay=50)

        # Click Sign In button
        page.mouse.click(947, 525)
        print("Clicked Sign In for Principal (947, 525). Waiting for dashboard...")
        time.sleep(12)

        # Capture Principal Dashboard
        pri_png = os.path.join(ARTIFACT_DIR, "catalyst_principal_dashboard_redesigned.png")
        page.screenshot(path=pri_png)
        print(f"Captured Principal Dashboard: {pri_png}")

        # Step 3: Logout
        print("Logging out Principal...")
        page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
        page.goto(base_url, wait_until="commit", timeout=60000)
        page.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        time.sleep(4)
        page.keyboard.press("Escape")

        # Step 4: Login as Faculty
        print("Testing Faculty Portal...")
        page.mouse.click(947, 350)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type("fac01", delay=50)

        page.mouse.click(947, 437)
        time.sleep(0.3)
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        page.keyboard.type("FacultyPass123!", delay=50)

        page.mouse.click(947, 525)
        print("Clicked Sign In for Faculty (947, 525). Waiting for dashboard...")
        time.sleep(12)

        # Capture Faculty Dashboard
        fac_png = os.path.join(ARTIFACT_DIR, "catalyst_faculty_dashboard_redesigned.png")
        page.screenshot(path=fac_png)
        print(f"Captured Faculty Dashboard: {fac_png}")

        browser.close()
        print("Visual audit finished successfully!")

if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "https://go-on-60091639007.development.catalystserverless.in/app/"
    audit_portals(url)

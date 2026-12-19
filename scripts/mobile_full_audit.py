import os
import time
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"

def run_mobile_audit():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # ==========================================
        # 1. AUDIT PRINCIPAL MOBILE DASHBOARD
        # ==========================================
        print("\n--- Auditing Principal Mobile Dashboard ---")
        ctx_p = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2.0
        )
        page_p = ctx_p.new_page()
        page_p.goto(BASE_URL, wait_until="commit", timeout=60000)
        page_p.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        time.sleep(3)
        page_p.keyboard.press("Escape")

        # Focus Username & Enter
        page_p.mouse.click(195, 454)
        time.sleep(0.3)
        page_p.keyboard.press("Control+A")
        page_p.keyboard.press("Backspace")
        page_p.keyboard.type("principal", delay=40)

        # Focus Password & Enter
        page_p.mouse.click(195, 537)
        time.sleep(0.3)
        page_p.keyboard.press("Control+A")
        page_p.keyboard.press("Backspace")
        page_p.keyboard.type("12345678", delay=40)

        # Click Sign In
        page_p.mouse.click(195, 620)
        time.sleep(12)

        # Reports Tab (tab 4: around x=310, y=85)
        # Note: tabs are: Overview (45), Departments (145), Attendance (240), Reports (325)
        # Click Reports tab
        page_p.mouse.click(320, 85)
        time.sleep(4)
        p_reports_path = os.path.join(ARTIFACT_DIR, "mobile_final_principal_reports_tab.png")
        page_p.screenshot(path=p_reports_path)
        print(f"Captured Principal Reports: {p_reports_path}")

        ctx_p.close()

        # ==========================================
        # 2. AUDIT HOD MOBILE DASHBOARD (FRESH CONTEXT)
        # ==========================================
        print("\n--- Auditing HOD Mobile Dashboard ---")
        ctx_h = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2.0
        )
        page_h = ctx_h.new_page()
        page_h.goto(BASE_URL, wait_until="commit", timeout=60000)
        page_h.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        time.sleep(3)
        page_h.keyboard.press("Escape")

        # Focus Username & Enter
        page_h.mouse.click(195, 454)
        time.sleep(0.3)
        page_h.keyboard.press("Control+A")
        page_h.keyboard.press("Backspace")
        page_h.keyboard.type("mathu", delay=40)

        # Focus Password & Enter
        page_h.mouse.click(195, 537)
        time.sleep(0.3)
        page_h.keyboard.press("Control+A")
        page_h.keyboard.press("Backspace")
        page_h.keyboard.type("12345678", delay=40)

        # Click Sign In
        page_h.mouse.click(195, 620)
        time.sleep(12)

        # HOD Overview Tab
        hod_overview_path = os.path.join(ARTIFACT_DIR, "mobile_final_hod_overview.png")
        page_h.screenshot(path=hod_overview_path)
        print(f"Captured HOD Overview: {hod_overview_path}")

        # Scroll down to verify bottom cards & bottom navigation bar clearance
        page_h.mouse.wheel(0, 500)
        time.sleep(2)
        hod_scrolled_path = os.path.join(ARTIFACT_DIR, "mobile_final_hod_scrolled.png")
        page_h.screenshot(path=hod_scrolled_path)
        print(f"Captured HOD Scrolled: {hod_scrolled_path}")

        # Click Students Tab in bottom navigation bar (x=115, y=810)
        page_h.mouse.click(115, 810)
        time.sleep(4)
        hod_students_path = os.path.join(ARTIFACT_DIR, "mobile_final_hod_students.png")
        page_h.screenshot(path=hod_students_path)
        print(f"Captured HOD Students: {hod_students_path}")

        # Click Timetable Tab in bottom navigation bar (x=195, y=810)
        page_h.mouse.click(195, 810)
        time.sleep(4)
        hod_timetable_path = os.path.join(ARTIFACT_DIR, "mobile_final_hod_timetable.png")
        page_h.screenshot(path=hod_timetable_path)
        print(f"Captured HOD Timetable: {hod_timetable_path}")

        ctx_h.close()
        browser.close()
        print("\nAll mobile audit screenshots captured successfully!")

if __name__ == "__main__":
    run_mobile_audit()

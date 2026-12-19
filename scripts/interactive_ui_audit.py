import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"

def run_interactive_audit():
    res = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
    token = res.json()["access_token"]
    print("Admin logged in successfully.")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # 1. Desktop UI Audit
        context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = context.new_page()
        page.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
        """)

        page.goto(f"{BASE_URL}/admin#bulk-import", wait_until="networkidle")
        time.sleep(2)
        page.evaluate("if (typeof switchTab === 'function') switchTab('bulk-import');")
        time.sleep(1)

        # Screenshot initial clean view
        shot1 = os.path.join(ARTIFACT_DIR, "bulk_import_desktop_clean.png")
        page.screenshot(path=shot1, full_page=True)
        print("Captured desktop clean view:", shot1)

        # Test A: Load Timetable Demo
        print("Testing Load Adapted Timetable Demo...")
        page.evaluate("loadAdaptedTimetableDemo();")
        time.sleep(3)
        shot2 = os.path.join(ARTIFACT_DIR, "bulk_import_timetable_demo_preview.png")
        page.screenshot(path=shot2, full_page=True)
        print("Captured timetable demo preview:", shot2)

        # Test B: Load Faculty Demo
        print("Testing Load Provisioned Faculty Demo...")
        page.evaluate("loadProvisionedFacultyDemo();")
        time.sleep(3)
        shot3 = os.path.join(ARTIFACT_DIR, "bulk_import_faculty_demo_preview.png")
        page.screenshot(path=shot3, full_page=True)
        print("Captured faculty demo preview:", shot3)

        # Test C: Test Invalid JSON (Syntax Error)
        print("Testing Malformed JSON syntax...")
        page.fill("#importStudentsJSON", "{invalid_json_missing_quotes: true,}")
        page.click("#btnPreviewStudents")
        time.sleep(1)
        shot4 = os.path.join(ARTIFACT_DIR, "bulk_import_invalid_json_toast.png")
        page.screenshot(path=shot4, full_page=True)
        print("Captured malformed JSON toast:", shot4)

        # Test D: Paste Valid Subjects & Classes Fixture
        print("Testing Subjects & Classes Fixture preview...")
        with open("docs/bulk_import_validation/go_on_subjects_classes_import_valid.json", "r", encoding="utf-8") as f:
            sub_classes_json = f.read()
        page.fill("#importSubjectsJSON", sub_classes_json)
        page.click("#btnPreviewSubjects")
        time.sleep(3)
        shot5 = os.path.join(ARTIFACT_DIR, "bulk_import_subjects_classes_preview.png")
        page.screenshot(path=shot5, full_page=True)
        print("Captured subjects/classes preview:", shot5)

        # Test E: Clear input action
        print("Testing Clear input...")
        page.evaluate("clearImportBox('students');")
        time.sleep(1)

        # 2. Narrow Responsive Mobile Width Audit
        context_mobile = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        page_mobile = context_mobile.new_page()
        page_mobile.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
        """)
        page_mobile.goto(f"{BASE_URL}/admin#bulk-import", wait_until="networkidle")
        time.sleep(2)
        page_mobile.evaluate("if (typeof switchTab === 'function') switchTab('bulk-import');")
        time.sleep(1)

        shot_mob = os.path.join(ARTIFACT_DIR, "bulk_import_mobile_responsive.png")
        page_mobile.screenshot(path=shot_mob, full_page=True)
        print("Captured mobile responsive view:", shot_mob)

        browser.close()
    print("Interactive UI audit completed successfully.")

if __name__ == "__main__":
    run_interactive_audit()

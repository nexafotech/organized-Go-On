import os
import sys
import io
import time
import json
import sqlite3
import requests
from openpyxl import load_workbook
import pdfplumber
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def run_full_verification():
    print("=" * 70, flush=True)
    print("PRINCIPAL PORTAL REPORTS — FULL VERIFICATION SUITE", flush=True)
    print("=" * 70, flush=True)

    # 1. Authenticate Principal
    print("\n[Step 1] Authenticating as Principal (principal / 12345678)...", flush=True)
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    print(f"  Authenticated: {user_data['full_name']} ({user_data['role']})", flush=True)
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Verify Backend Options & Previews
    print("\n[Step 2] Testing /api/v1/principal/reports/options...", flush=True)
    opt_resp = requests.get(f"{API_URL}/api/v1/principal/reports/options", headers=headers)
    assert opt_resp.status_code == 200, f"Options failed: {opt_resp.text}"
    opts = opt_resp.json()
    print(f"  Departments ({len(opts['departments'])}): {opts['departments']}", flush=True)
    print(f"  Classes ({len(opts['classes'])}): {[c['name'] for c in opts['classes']]}", flush=True)
    print(f"  Years: {opts['years']}", flush=True)
    print(f"  Statuses: {opts['statuses']}", flush=True)
    print(f"  Defaults: From={opts['default_from_date']}, To={opts['default_to_date']}", flush=True)

    # 3. Test Previews Across Different Filter Scenarios
    print("\n[Step 3] Testing Preview Endpoints Across Filter Combinations...", flush=True)
    
    # 3a. Single Day: 2026-10-24
    p_single = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-24&to_date=2026-10-24", headers=headers).json()
    print(f"  Single Day (2026-10-24): Students={p_single['total_students']}, Sessions={p_single['total_sessions']}, Present={p_single['present_count']}, Absent={p_single['absent_count']}, Rate={p_single['attendance_rate']}%, Records={p_single['records_count']}", flush=True)
    assert p_single['records_count'] == 190, f"Expected 190 records, got {p_single['records_count']}"
    assert p_single['present_count'] == 189
    assert p_single['absent_count'] == 1
    assert p_single['attendance_rate'] == 99.5

    # 3b. Multi-Day Range: 2026-10-22 to 2026-10-24
    p_multi = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-22&to_date=2026-10-24", headers=headers).json()
    print(f"  Multi-Day (2026-10-22 to 2026-10-24): Students={p_multi['total_students']}, Sessions={p_multi['total_sessions']}, Present={p_multi['present_count']}, Absent={p_multi['absent_count']}, Rate={p_multi['attendance_rate']}%, Records={p_multi['records_count']}", flush=True)
    assert p_multi['records_count'] == 1242, f"Expected 1242 records, got {p_multi['records_count']}"
    assert p_multi['present_count'] == 1035
    assert p_multi['absent_count'] == 207
    assert p_multi['attendance_rate'] == 83.3

    # 3c. Specific Class Filter: Class ID 4
    p_class4 = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-22&to_date=2026-10-24&class_id=4", headers=headers).json()
    print(f"  Class 4 Filter: Students={p_class4['total_students']}, Records={p_class4['records_count']}", flush=True)
    assert p_class4['records_count'] == 1132 and p_class4['total_students'] == 63

    # 3d. Specific Class Filter: Class ID 5
    p_class5 = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-22&to_date=2026-10-24&class_id=5", headers=headers).json()
    print(f"  Class 5 Filter: Students={p_class5['total_students']}, Records={p_class5['records_count']}", flush=True)
    assert p_class5['records_count'] == 110 and p_class5['total_students'] == 55

    # 3e. Year of Study: 2nd Year
    p_y2 = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-22&to_date=2026-10-24&year=2nd+Year", headers=headers).json()
    print(f"  2nd Year Filter: Students={p_y2['total_students']}, Records={p_y2['records_count']}", flush=True)
    assert p_y2['records_count'] == 1132 and p_y2['total_students'] == 63

    # 3f. Year of Study: 3rd Year
    p_y3 = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-22&to_date=2026-10-24&year=3rd+Year", headers=headers).json()
    print(f"  3rd Year Filter: Students={p_y3['total_students']}, Records={p_y3['records_count']}", flush=True)
    assert p_y3['records_count'] == 110 and p_y3['total_students'] == 55

    # 3g. Empty State: 4th Year (no students/records enrolled in 4th year)
    p_empty = requests.get(f"{API_URL}/api/v1/principal/reports/custom/preview?from_date=2026-10-24&to_date=2026-10-24&year=4th+Year", headers=headers).json()
    print(f"  Empty State Filter (4th Year): Students={p_empty['total_students']}, Records={p_empty['records_count']}", flush=True)
    assert p_empty['records_count'] == 0
    assert p_empty['total_students'] == 0

    # 4. Download and Inspect Actual Exported Files (Excel & PDF)
    print("\n[Step 4] Downloading and Inspecting Actual Files...", flush=True)
    
    # 4a. Custom Report Excel (.xlsx)
    xlsx_res = requests.get(f"{API_URL}/api/v1/principal/reports/custom/excel?from_date=2026-10-24&to_date=2026-10-24", headers=headers)
    assert xlsx_res.status_code == 200, f"Excel failed: {xlsx_res.status_code}"
    xlsx_path = os.path.join(ARTIFACT_DIR, "downloaded_custom_report_single_day.xlsx")
    with open(xlsx_path, "wb") as f:
        f.write(xlsx_res.content)
    print(f"  Saved Excel to: {xlsx_path} ({len(xlsx_res.content)} bytes)")
    
    # Inspect Excel with openpyxl
    wb = load_workbook(xlsx_path)
    sheet_names = wb.sheetnames
    print(f"  Excel Sheet Names: {sheet_names}")
    assert "Report Summary" in sheet_names and "Detailed Records" in sheet_names
    ws_sum = wb["Report Summary"]
    print(f"  Sheet 1 Title Cell (A1): '{ws_sum['A1'].value}'")
    print(f"  Sheet 1 Filter Cell (A2): '{ws_sum['A2'].value}'")
    print(f"  Sheet 1 Students: {ws_sum['C4'].value}, Sessions: {ws_sum['F4'].value}, Rate: {ws_sum['I4'].value}")
    assert ws_sum['C4'].value == p_single['total_students']
    assert ws_sum['F4'].value == p_single['total_sessions']
    assert ws_sum['I4'].value == f"{p_single['attendance_rate']}%"
    
    ws_det = wb["Detailed Records"]
    print(f"  Sheet 2 Detailed Records rows: {ws_det.max_row - 4} records")
    assert ws_det.max_row - 4 == p_single['records_count']

    # 4b. Custom Report PDF (.pdf) — Multi-day (testing multi-page document)
    pdf_res = requests.get(f"{API_URL}/api/v1/principal/reports/custom/pdf?from_date=2026-10-22&to_date=2026-10-24", headers=headers)
    assert pdf_res.status_code == 200, f"PDF failed: {pdf_res.status_code}"
    pdf_path = os.path.join(ARTIFACT_DIR, "downloaded_custom_report_multiday.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_res.content)
    print(f"  Saved Multi-Day PDF to: {pdf_path} ({len(pdf_res.content)} bytes)")
    
    # Inspect PDF with pdfplumber
    with pdfplumber.open(pdf_path) as pdf:
        page_count = len(pdf.pages)
        print(f"  PDF Page Count: {page_count} pages")
        assert page_count > 1, "Expected multi-page PDF for 1242 records"
        first_page_text = pdf.pages[0].extract_text()
        print(f"  First Page Snippet: {first_page_text[:120].strip()}...")
        assert "go-On Custom Attendance Report" in first_page_text
        assert "2026-10-22 to 2026-10-24" in first_page_text

    # 4c. Verify Existing Reports (College-wide & Comparative)
    print("\n[Step 5] Verifying Existing Report Buttons...", flush=True)
    r1 = requests.get(f"{API_URL}/api/v1/principal/reports/attendance/excel", headers=headers)
    assert r1.status_code == 200 and len(r1.content) > 1000
    r2 = requests.get(f"{API_URL}/api/v1/principal/reports/attendance/pdf", headers=headers)
    assert r2.status_code == 200 and len(r2.content) > 1000
    r3 = requests.get(f"{API_URL}/api/v1/principal/reports/departments/excel", headers=headers)
    assert r3.status_code == 200 and len(r3.content) > 1000
    r4 = requests.get(f"{API_URL}/api/v1/principal/reports/departments/pdf", headers=headers)
    assert r4.status_code == 200 and len(r4.content) > 1000
    print("  Existing reports (4/4 endpoints): ALL VERIFIED WORKING!")

    # 5. Playwright Visual UI Interaction & Screenshot Capture
    print("\n[Step 6] Operating Running UI via Playwright...", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # ── Desktop 1280x900 ──────────────────────────────────────────────────
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()

        print("  Navigating to:", WEB_URL, flush=True)
        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=15000)
        time.sleep(2)

        # Inject Principal auth state
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        print("  Reloading Principal Dashboard...", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        # Switch to Reports tab
        print("  Clicking Reports Tab...", flush=True)
        reports_tab = page.get_by_text("Reports", exact=True)
        if reports_tab.count() > 0:
            reports_tab.first.click()
        else:
            page.mouse.click(360, 95)
        time.sleep(6)

        # 1. Capture initial loaded Reports page showing existing cards + new Custom Attendance Report
        shot1 = os.path.join(ARTIFACT_DIR, "principal_reports_01_loaded.png")
        page.screenshot(path=shot1)
        print(f"  Captured loaded page screenshot: {shot1}", flush=True)

        # Scroll down to capture the Custom Attendance Report section clearly
        page.mouse.wheel(0, 500)
        time.sleep(2)
        shot2 = os.path.join(ARTIFACT_DIR, "principal_reports_02_custom_controls_preview.png")
        page.screenshot(path=shot2)
        print(f"  Captured controls and preview screenshot: {shot2}", flush=True)

        # Scroll down further to capture the detailed table
        page.mouse.wheel(0, 600)
        time.sleep(2)
        shot3 = os.path.join(ARTIFACT_DIR, "principal_reports_03_detailed_table.png")
        page.screenshot(path=shot3)
        print(f"  Captured detailed table screenshot: {shot3}", flush=True)

        # ── Mobile Responsive View (412x915) ──────────────────────────────────
        print("\n[Step 7] Checking Responsive UI on Mobile Viewport (412x915)...", flush=True)
        mobile_ctx = browser.new_context(
            viewport={"width": 412, "height": 915, "is_mobile": True, "has_touch": True},
            user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
        )
        mobile_page = mobile_ctx.new_page()
        mobile_page.goto(WEB_URL, wait_until="domcontentloaded", timeout=15000)
        time.sleep(2)

        mobile_page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        mobile_page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        # In mobile bottom nav or tab bar, click Reports
        mob_reports = mobile_page.get_by_text("Reports", exact=True)
        if mob_reports.count() > 0:
            mob_reports.first.click()
        else:
            mobile_page.mouse.click(206, 90)
        time.sleep(6)

        shot_mob1 = os.path.join(ARTIFACT_DIR, "principal_reports_04_mobile_overview.png")
        mobile_page.screenshot(path=shot_mob1)
        print(f"  Captured mobile overview: {shot_mob1}", flush=True)

        mobile_page.mouse.wheel(0, 500)
        time.sleep(2)
        shot_mob2 = os.path.join(ARTIFACT_DIR, "principal_reports_05_mobile_custom_section.png")
        mobile_page.screenshot(path=shot_mob2)
        print(f"  Captured mobile custom section: {shot_mob2}", flush=True)

        browser.close()

    print("\n" + "=" * 70, flush=True)
    print("ALL PRINCIPAL REPORTS VERIFICATION TESTS PASSED SUCCESSFULLY!", flush=True)
    print("=" * 70, flush=True)

if __name__ == "__main__":
    run_full_verification()

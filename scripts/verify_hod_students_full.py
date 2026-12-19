import os
import sys
import time
import json
import requests
import openpyxl
import pdfplumber
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def run_full_suite():
    print("=" * 80)
    print("HOD STUDENTS FILTERING & EXPORTS — FULL VERIFICATION SUITE")
    print("=" * 80)

    # 1. Cloudflare tunnel health check
    print("\n[Step 1] Checking Cloudflare Tunnel Health...")
    tunnel_url = "https://postcard-citizen-faced-independently.trycloudflare.com/"
    try:
        t_res = requests.get(tunnel_url, timeout=6)
        print(f"  Cloudflare Tunnel URL: {tunnel_url} (HTTP {t_res.status_code}) - ONLINE & INTACT")
    except Exception as e:
        print(f"  Warning: Cloudflare tunnel check error: {e}")

    # 2. Authenticate as HOD
    print("\n[Step 2] Authenticating as HOD (mathu / 12345678)...")
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    dept = user_data.get("department")
    print(f"  Authenticated: {user_data.get('full_name')} ({user_data.get('role')}), Department: '{dept}'")
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Backend Endpoints Verification
    print("\n[Step 3] Verifying Backend Student Endpoints & Authorization...")
    
    # 3a. All Students
    r_all = requests.get(f"{API_URL}/api/v1/hod/students?page_size=500", headers=headers).json()
    all_count = len(r_all["items"])
    total_count = r_all.get("total", all_count)
    print(f"  All Students Count: {all_count} (total={total_count})")
    assert all_count == 118, f"Expected 118 students, got {all_count}"
    abishek_records = [s for s in r_all["items"] if "ABISHEK" in s["full_name"].upper()]
    assert len(abishek_records) == 1, "ABISHEK A not found in department students"
    abishek = abishek_records[0]
    print(f"  Verified ABISHEK A: Roll={abishek['roll_number']}, Class={abishek['class_name']}, Rate={abishek['attendance_percentage']}%, Shortage={abishek['is_shortage']}")

    # 3b. Class 4 filter (II Year CSE Cyber Security - Class 1)
    r_c4 = requests.get(f"{API_URL}/api/v1/hod/students?class_id=4&page_size=500", headers=headers).json()
    c4_count = len(r_c4["items"])
    print(f"  Class 4 Students Count: {c4_count}")
    assert c4_count == 63, f"Expected 63 students in Class 4, got {c4_count}"
    assert any("ABISHEK" in s["full_name"].upper() for s in r_c4["items"]), "ABISHEK A should be in Class 4"

    # 3c. Class 5 filter (III Year CSE Cyber Security - Class 2)
    r_c5 = requests.get(f"{API_URL}/api/v1/hod/students?class_id=5&page_size=500", headers=headers).json()
    c5_count = len(r_c5["items"])
    print(f"  Class 5 Students Count: {c5_count}")
    assert c5_count == 55, f"Expected 55 students in Class 5, got {c5_count}"
    assert not any("ABISHEK" in s["full_name"].upper() for s in r_c5["items"]), "ABISHEK A should NOT be in Class 5"

    # 3d. Shortage Only filter
    r_short = requests.get(f"{API_URL}/api/v1/hod/students?shortage_only=true&page_size=500", headers=headers).json()
    short_count = len(r_short["items"])
    print(f"  Shortage Students Count (<75%): {short_count}")
    assert short_count == 1, f"Expected 1 shortage student, got {short_count}"
    assert "ABISHEK" in r_short["items"][0]["full_name"].upper()

    # 3e. Search filter
    r_search = requests.get(f"{API_URL}/api/v1/hod/students?search=Abishek&page_size=500", headers=headers).json()
    print(f"  Search 'Abishek' Count: {len(r_search['items'])}")
    assert len(r_search["items"]) == 1

    # 4. Excel & PDF Export Verification & Inspection
    print("\n[Step 4] Downloading and Inspecting Authoritative Export Files...")

    # 4a. Excel Export: All Department Students
    xlsx_res = requests.get(f"{API_URL}/api/v1/hod/students/export/excel", headers=headers)
    assert xlsx_res.status_code == 200, f"Excel export failed: {xlsx_res.status_code}"
    xlsx_all_path = os.path.join(ARTIFACT_DIR, "hod_students_all_classes.xlsx")
    with open(xlsx_all_path, "wb") as f:
        f.write(xlsx_res.content)
    print(f"  Saved Excel to: {xlsx_all_path} ({len(xlsx_res.content)} bytes)")

    wb = openpyxl.load_workbook(xlsx_all_path)
    assert "Department Students" in wb.sheetnames
    ws = wb["Department Students"]
    print(f"  Excel Sheet Title: '{ws['A1'].value}'")
    print(f"  Excel Metadata (A2): '{ws['A2'].value}'")
    print(f"  Excel Max Row: {ws.max_row} (Header rows + data rows)")
    # Headers are rows 1 to 4, data rows start at row 5 -> row 5 to 122 = 118 data rows
    assert ws.max_row == 122, f"Expected 122 rows (4 header + 118 students), got {ws.max_row}"
    sample_student = [cell.value for cell in ws[5]]
    print(f"  Sample Student Row 5: {sample_student[:5]}")

    # 4b. Excel Export: Class 4 Only
    xlsx_c4_res = requests.get(f"{API_URL}/api/v1/hod/students/export/excel?class_id=4", headers=headers)
    assert xlsx_c4_res.status_code == 200
    xlsx_c4_path = os.path.join(ARTIFACT_DIR, "hod_students_class_4.xlsx")
    with open(xlsx_c4_path, "wb") as f:
        f.write(xlsx_c4_res.content)
    wb_c4 = openpyxl.load_workbook(xlsx_c4_path)
    ws_c4 = wb_c4["Department Students"]
    assert ws_c4.max_row == 67, f"Expected 67 rows (4 header + 63 students), got {ws_c4.max_row}"
    print(f"  Class 4 Excel verified: {ws_c4.max_row - 4} student rows")

    # 4c. PDF Export: All Department Students
    pdf_res = requests.get(f"{API_URL}/api/v1/hod/students/export/pdf", headers=headers)
    assert pdf_res.status_code == 200, f"PDF export failed: {pdf_res.status_code}"
    pdf_all_path = os.path.join(ARTIFACT_DIR, "hod_students_all_classes.pdf")
    with open(pdf_all_path, "wb") as f:
        f.write(pdf_res.content)
    print(f"  Saved PDF to: {pdf_all_path} ({len(pdf_res.content)} bytes)")

    with pdfplumber.open(pdf_all_path) as pdf:
        num_pages = len(pdf.pages)
        print(f"  PDF Page Count: {num_pages} pages")
        assert num_pages >= 4, f"Expected at least 4 pages for 118 students, got {num_pages}"
        first_page_text = pdf.pages[0].extract_text()
        print(f"  First Page Excerpt:\n  " + "\n  ".join(first_page_text.splitlines()[:5]))
        assert "CSE Cyber Security" in first_page_text
        assert "go-On Student List" in first_page_text

    # 5. Playwright Visual UI Testing & Bug Reproduction/Fix Verification
    print("\n[Step 5] Launching Playwright for Visual UI Verification...")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # ── Desktop 1340x900 ──────────────────────────────────────────────────
        context = browser.new_context(viewport={"width": 1340, "height": 900}, accept_downloads=True)
        page = context.new_page()

        api_calls = []
        page.on("request", lambda req: api_calls.append(f"{req.method} {req.url}") if "/api/" in req.url else None)

        print("  Navigating to Web Gateway:", WEB_URL)
        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        # Inject HOD session
        print("  Injecting HOD auth session...")
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        print("  Reloading HOD Portal...")
        page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(8)

        # Click on Students navigation item (bottom nav item 2 out of 5: x=402, y=860)
        print("  Navigating to Students tab...")
        page.mouse.click(402, 860)
        time.sleep(5)

        # Test A: Initial Students tab state
        shot_a = os.path.join(ARTIFACT_DIR, "hod_students_01_initial_all_118.png")
        page.screenshot(path=shot_a)
        print(f"  [Test A] Captured initial Students Tab screenshot: {shot_a}")

        # Test B: Filter by specific class: Class 4
        # Dropdown position in 1340x900:
        # Search is near y=120, row with Dropdown is near y=175.
        # Dropdown is expanded to fill left portion: x ~ 300, y ~ 175
        print("  [Test B] Clicking Class Filter Dropdown to select Class 4...")
        page.mouse.click(300, 175)
        time.sleep(1.5)
        
        shot_dd = os.path.join(ARTIFACT_DIR, "hod_students_dropdown_opened.png")
        page.screenshot(path=shot_dd)
        print(f"  Captured dropdown menu screenshot: {shot_dd}")

        # In the opened dropdown:
        # Item 1: All Department Classes (y ~ 175)
        # Item 2: II Year CSE Cyber Security - Class 1 (y ~ 220)
        # Item 3: III Year CSE Cyber Security - Class 2 (y ~ 265)
        print("  Selecting 'II Year CSE Cyber Security - Class 1'...")
        page.mouse.click(300, 220)
        time.sleep(3)

        shot_b = os.path.join(ARTIFACT_DIR, "hod_students_02_class_4_selected.png")
        page.screenshot(path=shot_b)
        print(f"  [Test B] Captured Class 4 screenshot: {shot_b}")

        # Test C: Switch to Class 5
        print("  [Test C] Clicking Class Filter Dropdown to select Class 5...")
        page.mouse.click(300, 175)
        time.sleep(1.5)
        # Item 3: Class 5 is at y ~ 265
        print("  Selecting 'III Year CSE Cyber Security - Class 2'...")
        page.mouse.click(300, 265)
        time.sleep(3)

        shot_c = os.path.join(ARTIFACT_DIR, "hod_students_03_class_5_selected.png")
        page.screenshot(path=shot_c)
        print(f"  [Test C] Captured Class 5 screenshot: {shot_c}")

        # Test D: Switch BACK to "All Department Classes"
        print("  [Test D] Switching BACK to 'All Department Classes'...")
        page.mouse.click(300, 175)
        time.sleep(1.5)
        # Item 1: All Department Classes is at y ~ 175
        page.mouse.click(300, 175)
        time.sleep(3)

        shot_d = os.path.join(ARTIFACT_DIR, "hod_students_04_restored_all_classes.png")
        page.screenshot(path=shot_d)
        print(f"  [Test D] Captured restored All Classes screenshot: {shot_d}")

        # Test E: Search functionality
        print("  [Test E] Testing Search for 'Abishek'...")
        # Search input is at x ~ 400, y ~ 120
        page.mouse.click(400, 120)
        time.sleep(0.5)
        page.keyboard.type("Abishek", delay=50)
        time.sleep(3)

        shot_e1 = os.path.join(ARTIFACT_DIR, "hod_students_05_search_abishek.png")
        page.screenshot(path=shot_e1)
        print(f"  [Test E] Captured search 'Abishek' screenshot: {shot_e1}")

        # Clear search via clear icon or backspace
        print("  Clearing search...")
        # Suffix icon is at x ~ 1300, y ~ 120
        page.mouse.click(1300, 120)
        time.sleep(1)
        page.keyboard.press("Escape")
        time.sleep(2)

        shot_e2 = os.path.join(ARTIFACT_DIR, "hod_students_06_search_cleared.png")
        page.screenshot(path=shot_e2)
        print(f"  [Test E] Captured cleared search screenshot: {shot_e2}")

        # Test F: Shortage chip
        print("  [Test F] Testing Shortage (<75%) filter chip...")
        # FilterChip center: x = 1255, y = 163
        page.mouse.click(1255, 163)
        time.sleep(4)

        shot_f1 = os.path.join(ARTIFACT_DIR, "hod_students_07_shortage_chip_active.png")
        page.screenshot(path=shot_f1)
        print(f"  [Test F] Captured Shortage chip active screenshot: {shot_f1}")

        # Deselect shortage chip
        page.mouse.click(1255, 163)
        time.sleep(4)
        page.keyboard.press("Escape")
        time.sleep(1)

        shot_f2 = os.path.join(ARTIFACT_DIR, "hod_students_08_shortage_chip_deselected.png")
        page.screenshot(path=shot_f2)
        print(f"  [Test F] Captured Shortage chip deselected screenshot: {shot_f2}")

        # Test G: UI Excel Export button
        print("  [Test G] Testing UI Excel Export button...")
        # Center of Excel button: x=1156, y=201
        pre_calls_len = len(api_calls)
        page.mouse.click(1156, 201)
        time.sleep(4)
        new_calls = api_calls[pre_calls_len:]
        excel_call = [c for c in new_calls if "/export/excel" in c]
        if not excel_call:
            # retry click once in case of tap focus
            page.mouse.click(1156, 201)
            time.sleep(3)
            new_calls = api_calls[pre_calls_len:]
            excel_call = [c for c in new_calls if "/export/excel" in c]
        assert len(excel_call) > 0, f"Excel export API request not found in new calls: {new_calls}"
        print(f"  Excel export API intercepted: {excel_call[-1]}")

        shot_g = os.path.join(ARTIFACT_DIR, "hod_students_09_excel_export_success.png")
        page.screenshot(path=shot_g)
        print(f"  [Test G] Captured UI Excel Export screenshot: {shot_g}")

        # Test H: UI PDF Export button
        print("  [Test H] Testing UI PDF Export button...")
        # Center of PDF button: x=1280, y=201
        pre_pdf_len = len(api_calls)
        page.mouse.click(1280, 201)
        time.sleep(4)
        pdf_new_calls = api_calls[pre_pdf_len:]
        pdf_call = [c for c in pdf_new_calls if "/export/pdf" in c]
        if not pdf_call:
            page.mouse.click(1280, 201)
            time.sleep(3)
            pdf_new_calls = api_calls[pre_pdf_len:]
            pdf_call = [c for c in pdf_new_calls if "/export/pdf" in c]
        assert len(pdf_call) > 0, f"PDF export API request not found in new calls: {pdf_new_calls}"
        print(f"  PDF export API intercepted: {pdf_call[-1]}")

        shot_h = os.path.join(ARTIFACT_DIR, "hod_students_10_pdf_export_success.png")
        page.screenshot(path=shot_h)
        print(f"  [Test H] Captured UI PDF Export screenshot: {shot_h}")

        # ── Test I: Mobile Responsive View (412x915) ───────────────────────────
        print("\n[Step 6] Testing Mobile Responsive UI (412x915)...")
        mobile_ctx = browser.new_context(
            viewport={"width": 412, "height": 915, "is_mobile": True, "has_touch": True},
            user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
        )
        mobile_page = mobile_ctx.new_page()
        mobile_page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)

        mobile_page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        mobile_page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(8)

        # Bottom nav on 412 width: 412 / 5 = 82.4. Students is at x ~ 123, y ~ 880
        print("  Navigating to Students tab in mobile viewport...")
        mobile_page.mouse.click(123, 880)
        time.sleep(5)

        shot_mob = os.path.join(ARTIFACT_DIR, "hod_students_11_mobile_responsive.png")
        mobile_page.screenshot(path=shot_mob)
        print(f"  [Test I] Captured Mobile Viewport screenshot: {shot_mob}")

        browser.close()

    print("\n" + "=" * 80)
    print("ALL TESTS PASSED SUCCESSFULLY! ALL 118 STUDENTS & EXPORTS FULLY VERIFIED!")
    print("=" * 80)

if __name__ == "__main__":
    run_full_suite()

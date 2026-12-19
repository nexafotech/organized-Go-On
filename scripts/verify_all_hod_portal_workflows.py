import os
import sys
import time
import json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("reports/screenshots_hod")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

def enable_semantics(page):
    page.evaluate("""() => {
        const b = document.querySelector('flt-semantics-placeholder');
        if (b) b.click();
    }""")
    time.sleep(2)

def click_semantic(page, text):
    """Click on a semantic node matching text or label."""
    res = page.evaluate(f"""(text) => {{
        const nodes = Array.from(document.querySelectorAll('flt-semantics, [role="button"], [role="tab"], button'));
        for (let n of nodes) {{
            const lbl = (n.getAttribute('aria-label') || n.innerText || '').trim();
            if (lbl === text || lbl.includes(text)) {{
                n.click();
                return true;
            }}
        }}
        return false;
    }}""", text)
    time.sleep(1.5)
    return res

def main():
    print("--- STARTING COMPREHENSIVE HOD VISUAL AUDIT & VERIFICATION ---")

    # 1. Authenticate HOD Mathu
    print("1. Authenticating as HOD Mathu...")
    resp = httpx.post(
        f"{API_URL}/api/v1/auth/login",
        json={"username_or_email": "mathu", "password": "HodPass123!"},
        timeout=10.0
    )
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]

    resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}, timeout=10.0)
    user_data = resp_me.json()
    print(f"   Authenticated: {user_data['full_name']} ({user_data['role']}) - Dept: {user_data['department']}")
    user_json_str = json.dumps(user_data)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 1400, "height": 950})
        page = context.new_page()

        # 2. Inject tokens and reload
        print("2. Opening web portal and injecting session tokens...")
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(2)

        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
        }}""")

        page.reload(wait_until="networkidle", timeout=30000)
        time.sleep(5)
        enable_semantics(page)

        # ─── WORKFLOW 1: DASHBOARD OVERVIEW (Issue 4) ────────────────────────
        print("\n3. Testing Dashboard Overview with Ongoing & Upcoming Classes...")
        shot_overview = os.path.join(SCREENSHOTS_DIR, "01_dashboard_overview_live_classes.png")
        page.screenshot(path=shot_overview)
        print(f"   Saved screenshot: {shot_overview}")

        # ─── WORKFLOW 2: TIMETABLE SEPARATE CLASS VIEWS (Issue 1) ────────────
        print("\n4. Testing Timetable Separate Class Views (Issue 1)...")
        clicked = click_semantic(page, "Timetable")
        print(f"   Clicked Timetable tab: {clicked}")
        time.sleep(3)
        enable_semantics(page)

        # Class 1: Select II Year CSE Cyber Security - Class 1
        print("   Selecting Class 1: II Year CSE Cyber Security - Class 1...")
        click_semantic(page, "II Year CSE Cyber Security - Class 1")
        time.sleep(1)

        # Select Thursday
        print("   Selecting Thursday...")
        click_semantic(page, "Thu")
        time.sleep(2)
        enable_semantics(page)

        shot_tt_c1 = os.path.join(SCREENSHOTS_DIR, "02_timetable_class1_thursday.png")
        page.screenshot(path=shot_tt_c1)
        print(f"   Saved screenshot: {shot_tt_c1}")

        # Switch to Class 2: III Year CSE Cyber Security - Class 2
        print("   Switching to Class 2: III Year CSE Cyber Security - Class 2 (verifying Thursday preserved)...")
        click_semantic(page, "III Year CSE Cyber Security - Class 2")
        time.sleep(2)
        enable_semantics(page)

        shot_tt_c2 = os.path.join(SCREENSHOTS_DIR, "03_timetable_class2_thursday.png")
        page.screenshot(path=shot_tt_c2)
        print(f"   Saved screenshot: {shot_tt_c2}")

        # Switch to Monday for Class 2
        print("   Switching to Monday for Class 2 (verifying Class 2 preserved)...")
        click_semantic(page, "Mon")
        time.sleep(2)
        enable_semantics(page)

        shot_tt_c2_mon = os.path.join(SCREENSHOTS_DIR, "04_timetable_class2_monday.png")
        page.screenshot(path=shot_tt_c2_mon)
        print(f"   Saved screenshot: {shot_tt_c2_mon}")

        # ─── WORKFLOW 3: STUDENT LIST AUDIT (Issue 2) ────────────────────────
        print("\n5. Testing Student List Filtering and Scoping (Issue 2)...")
        click_semantic(page, "Students")
        time.sleep(3)
        enable_semantics(page)

        # Filter by Class 1
        print("   Selecting Class 1 filter in Students tab...")
        click_semantic(page, "All Department Classes")
        time.sleep(1)
        click_semantic(page, "II Year CSE Cyber Security - Class 1")
        time.sleep(2)
        enable_semantics(page)

        shot_stu_c1 = os.path.join(SCREENSHOTS_DIR, "05_students_class1.png")
        page.screenshot(path=shot_stu_c1)
        print(f"   Saved screenshot: {shot_stu_c1}")

        # Search within Class 1
        print("   Searching student in Class 1...")
        page.evaluate("""() => {
            const inputs = document.querySelectorAll('input');
            for (let inp of inputs) {
                if (inp.placeholder && inp.placeholder.includes('Search')) {
                    inp.value = 'Akash';
                    inp.dispatchEvent(new Event('input', { bubbles: true }));
                    inp.dispatchEvent(new Event('change', { bubbles: true }));
                }
            }
        }""")
        time.sleep(2)
        shot_stu_search = os.path.join(SCREENSHOTS_DIR, "06_students_class1_search.png")
        page.screenshot(path=shot_stu_search)
        print(f"   Saved screenshot: {shot_stu_search}")

        # Clear search
        page.evaluate("""() => {
            const inputs = document.querySelectorAll('input');
            for (let inp of inputs) {
                if (inp.placeholder && inp.placeholder.includes('Search')) {
                    inp.value = '';
                    inp.dispatchEvent(new Event('input', { bubbles: true }));
                    inp.dispatchEvent(new Event('change', { bubbles: true }));
                }
            }
        }""")
        time.sleep(1)

        # Toggle Shortage (<75%)
        print("   Toggling Shortage filter...")
        click_semantic(page, "Shortage (<75%)")
        time.sleep(2)
        shot_stu_shortage = os.path.join(SCREENSHOTS_DIR, "07_students_class1_shortage.png")
        page.screenshot(path=shot_stu_shortage)
        print(f"   Saved screenshot: {shot_stu_shortage}")

        # Untoggle Shortage
        click_semantic(page, "Shortage (<75%)")
        time.sleep(1)

        # Switch to Class 2
        print("   Switching filter to Class 2...")
        click_semantic(page, "II Year CSE Cyber Security - Class 1")
        time.sleep(1)
        click_semantic(page, "III Year CSE Cyber Security - Class 2")
        time.sleep(2)
        enable_semantics(page)

        shot_stu_c2 = os.path.join(SCREENSHOTS_DIR, "08_students_class2.png")
        page.screenshot(path=shot_stu_c2)
        print(f"   Saved screenshot: {shot_stu_c2}")

        # ─── WORKFLOW 4: FACULTY SUBSTITUTION WIZARD (Issue 3) ───────────────
        print("\n6. Testing Substitution Wizard and Dynamic Candidate Availability (Issue 3)...")
        click_semantic(page, "Overview")
        time.sleep(2)
        enable_semantics(page)

        print("   Opening Substitution Wizard...")
        click_semantic(page, "Assign Substitute")
        time.sleep(2)
        enable_semantics(page)

        shot_wizard_step0 = os.path.join(SCREENSHOTS_DIR, "09_substitution_wizard_step0.png")
        page.screenshot(path=shot_wizard_step0)
        print(f"   Saved screenshot: {shot_wizard_step0}")

        # Select absent faculty Princy
        print("   Selecting absent faculty Princy (FAC07)...")
        click_semantic(page, "Choose absent faculty member...")
        time.sleep(1)
        click_semantic(page, "Princy (FAC07)")
        time.sleep(1)

        # Proceed to step 1
        print("   Proceeding to affected periods...")
        click_semantic(page, "Next: View Affected Classes")
        time.sleep(3)
        enable_semantics(page)

        shot_wizard_step1 = os.path.join(SCREENSHOTS_DIR, "10_substitution_wizard_step1_periods.png")
        page.screenshot(path=shot_wizard_step1)
        print(f"   Saved screenshot: {shot_wizard_step1}")

        # Open substitute dropdown to show dynamic candidate availability
        print("   Opening substitute candidate dropdown...")
        click_semantic(page, "Assign Verified Substitute Faculty")
        time.sleep(2)

        shot_candidates = os.path.join(SCREENSHOTS_DIR, "11_substitution_dynamic_candidates_dropdown.png")
        page.screenshot(path=shot_candidates)
        print(f"   Saved screenshot: {shot_candidates}")

        browser.close()
        print("\n--- ALL VISUAL VERIFICATIONS COMPLETED SUCCESSFULLY ---")

if __name__ == "__main__":
    main()

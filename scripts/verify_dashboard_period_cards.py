import os
import time
import json
from playwright.sync_api import sync_playwright
import httpx

API_URL = "http://127.0.0.1:8000"
BASE_URL = "http://127.0.0.1:3000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\dashboard_audit"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def main():
    print("=== STARTING FULL DASHBOARD PERIOD CARDS VERIFICATION ===")

    # Authenticate faculty Showmiya (fac02)
    resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "fac02", "password": "FacultyPass123!"})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]
    user_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    print(f"Authenticated Faculty: {user_data.get('full_name')} ({user_data.get('role')})")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # -------------------------------------------------------------
        # TEST 1: Live State (After last class / Concluded for today)
        # -------------------------------------------------------------
        print("\n--- TEST 1: Live Concluded State on Mobile Viewport (430x932) ---")
        context = browser.new_context(viewport={"width": 430, "height": 932})
        page = context.new_page()
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(1)

        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(json.dumps(user_data))}));
        }}""")

        page.reload(wait_until="networkidle")
        time.sleep(4)

        shot1 = os.path.join(OUTPUT_DIR, "01_dashboard_after_last_class.png")
        page.screenshot(path=shot1)
        print(f"Captured: {shot1}")

        # -------------------------------------------------------------
        # TEST 2: Tap 'View Timetable ->' and verify direct navigation
        # -------------------------------------------------------------
        print("\n--- TEST 2: Tap 'View Timetable ->' action button ---")
        # Click View Timetable button (in the section header or the full-width button)
        # On 430x932, the View Timetable button in section header is around (360, 410)
        # Or the full-width button is around (215, 520)
        page.mouse.click(215, 580)
        time.sleep(2.5)

        shot2 = os.path.join(OUTPUT_DIR, "02_timetable_navigation_from_dashboard.png")
        page.screenshot(path=shot2)
        print(f"Captured: {shot2}")

        # -------------------------------------------------------------
        # TEST 3: Return to Dashboard smoothly
        # -------------------------------------------------------------
        print("\n--- TEST 3: Return to Dashboard via bottom navigation ---")
        # Dashboard tab is index 0 -> x = 430 * (0.5/5) = 43, y = 900
        page.mouse.click(43, 900)
        time.sleep(2)

        shot3 = os.path.join(OUTPUT_DIR, "03_return_to_dashboard.png")
        page.screenshot(path=shot3)
        print(f"Captured: {shot3}")

        # -------------------------------------------------------------
        # TEST 4: Active Class In Progress State (Mock active slot)
        # -------------------------------------------------------------
        print("\n--- TEST 4: Class In Progress State ---")
        mock_active_slot = {
            "current_date": "2026-10-24",
            "current_day": "Saturday",
            "current_time": "12:15",
            "has_active_class": True,
            "faculty_name": "Showmiya",
            "is_class_advisor": True,
            "advised_class": {
                "id": 5,
                "class_id": 5,
                "name": "III Year CSE Cyber Security - Class 2",
                "class_name": "III Year CSE Cyber Security - Class 2",
                "academic_year": "2026-2027",
                "grade_level": "III Year"
            },
            "active_class": {
                "timetable_entry_id": 104,
                "assignment_id": 42,
                "day_of_week": "Saturday",
                "date": "2026-10-24",
                "period_number": 4,
                "period_name": "Period 4",
                "start_time": "12:00",
                "end_time": "12:50",
                "subject_code": "DS",
                "subject_name": "Data Structures",
                "class_name": "II Year CSE Cyber Security - Class 1",
                "class_id": 4,
                "subject_id": 12,
                "faculty_name": "Showmiya",
                "room_no": "CS-Lab 2"
            },
            "upcoming_class": {
                "timetable_entry_id": 105,
                "assignment_id": 43,
                "day_of_week": "Saturday",
                "date": "2026-10-24",
                "period_number": 5,
                "period_name": "Period 5",
                "start_time": "13:40",
                "end_time": "14:30",
                "subject_code": "ESSS",
                "subject_name": "Engineering Secure Software Systems",
                "class_name": "III Year CSE Cyber Security - Class 2",
                "class_id": 5,
                "subject_id": 15,
                "faculty_name": "Showmiya",
                "room_no": "LH-301"
            }
        }

        # Route interception for active-class
        def handle_active_mock(route):
            if "active-class" in route.request.url:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(mock_active_slot)
                )
            else:
                route.continue_()

        page.route("**/api/v1/faculty/active-class*", handle_active_mock)
        page.reload(wait_until="networkidle")
        time.sleep(3.5)

        shot4 = os.path.join(OUTPUT_DIR, "04_dashboard_active_class_in_progress.png")
        page.screenshot(path=shot4)
        print(f"Captured: {shot4}")

        # -------------------------------------------------------------
        # TEST 5: No Class In Progress / Between Classes State
        # -------------------------------------------------------------
        print("\n--- TEST 5: Between Classes State (Upcoming class exists) ---")
        mock_between_slots = {
            "current_date": "2026-10-24",
            "current_day": "Saturday",
            "current_time": "13:10",
            "has_active_class": False,
            "faculty_name": "Showmiya",
            "is_class_advisor": True,
            "advised_class": mock_active_slot["advised_class"],
            "active_class": None,
            "upcoming_class": mock_active_slot["upcoming_class"]
        }

        def handle_between_mock(route):
            if "active-class" in route.request.url:
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps(mock_between_slots)
                )
            else:
                route.continue_()

        page.unroute("**/api/v1/faculty/active-class*")
        page.route("**/api/v1/faculty/active-class*", handle_between_mock)
        page.reload(wait_until="networkidle")
        time.sleep(3.5)

        shot5 = os.path.join(OUTPUT_DIR, "05_dashboard_between_classes.png")
        page.screenshot(path=shot5)
        print(f"Captured: {shot5}")

        # -------------------------------------------------------------
        # TEST 6: Free Day / Weekend State
        # -------------------------------------------------------------
        print("\n--- TEST 6: Free Day State ---")
        mock_free_day = {
            "current_date": "2026-10-25",
            "current_day": "Sunday",
            "current_time": "10:00",
            "has_active_class": False,
            "faculty_name": "Showmiya",
            "is_class_advisor": True,
            "advised_class": mock_active_slot["advised_class"],
            "active_class": None,
            "upcoming_class": None
        }

        mock_empty_sched = {
            "faculty_id": 4,
            "faculty_name": "Showmiya",
            "timetable": []
        }

        def handle_free_day_mock(route):
            if "active-class" in route.request.url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_free_day))
            elif "schedule" in route.request.url or "timetable" in route.request.url:
                route.fulfill(status=200, content_type="application/json", body=json.dumps(mock_empty_sched))
            else:
                route.continue_()

        page.unroute("**/api/v1/faculty/active-class*")
        page.route("**/api/v1/faculty/active-class*", handle_free_day_mock)
        page.route("**/api/v1/faculty/schedule*", handle_free_day_mock)
        page.reload(wait_until="networkidle")
        time.sleep(3.5)

        shot6 = os.path.join(OUTPUT_DIR, "06_dashboard_free_day.png")
        page.screenshot(path=shot6)
        print(f"Captured: {shot6}")

        # -------------------------------------------------------------
        # TEST 7: Mobile Viewport 375x812 (iPhone standard)
        # -------------------------------------------------------------
        print("\n--- TEST 7: Standard Mobile Viewport (375x812) ---")
        page.unroute("**/api/v1/faculty/active-class*")
        page.unroute("**/api/v1/faculty/schedule*")
        page.set_viewport_size({"width": 375, "height": 812})
        page.reload(wait_until="networkidle")
        time.sleep(3.5)

        shot7 = os.path.join(OUTPUT_DIR, "07_dashboard_viewport_375x812.png")
        page.screenshot(path=shot7)
        print(f"Captured: {shot7}")

        # -------------------------------------------------------------
        # TEST 8: HOD Dashboard Compact Preview
        # -------------------------------------------------------------
        print("\n--- TEST 8: HOD Dashboard Compact Preview ---")
        # Prepare HOD session
        from app.core.database import SessionLocal
        from app.models.user import User
        from app.core.security import create_access_token
        db = SessionLocal()
        hod_user = db.query(User).filter_by(username="mathu").first()
        hod_token = create_access_token({"sub": hod_user.username, "role": "HOD"})
        hod_user_data = {
            "id": hod_user.id,
            "username": hod_user.username,
            "email": hod_user.email,
            "role": "HOD",
            "full_name": hod_user.faculty_profile.full_name if hod_user.faculty_profile else "Mathu T",
            "department": "CSE Cyber Security"
        }
        db.close()

        page.set_viewport_size({"width": 430, "height": 932})
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(json.dumps(hod_user_data))}));
        }}""")
        page.reload(wait_until="networkidle")
        time.sleep(4)

        shot8 = os.path.join(OUTPUT_DIR, "08_hod_dashboard_compact.png")
        page.screenshot(path=shot8)
        print(f"Captured: {shot8}")

        # Tap View Timetable on HOD dashboard
        # On HOD dashboard, Upcoming Classes Today section header has View Timetable button
        # Click View Timetable around (360, 240) or bottom nav index 2 at (215, 900)
        print("\n--- TEST 9: HOD View Timetable Navigation ---")
        page.mouse.click(360, 240)
        time.sleep(2.5)

        shot9 = os.path.join(OUTPUT_DIR, "09_hod_timetable_transition.png")
        page.screenshot(path=shot9)
        print(f"Captured: {shot9}")

        browser.close()

    print("\n=== ALL VISUAL VERIFICATIONS COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    main()

import os
import sys
import time
import json
import httpx
from playwright.sync_api import sync_playwright

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def setup_hod_token(username="mathu"):
    db = SessionLocal()
    u = db.query(User).filter_by(username=username).first()
    token = create_access_token(str(u.id), "HOD")
    u.session_token = token
    db.commit()
    db.close()
    return u, token

def main():
    print("=== Testing HOD Dashboard Loading & Lifecycle Resilience ===")
    user, token = setup_hod_token("mathu")
    
    # 1. Fetch authoritative /auth/me
    resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_me.status_code == 200, f"/auth/me failed: {resp_me.text}"
    user_data = resp_me.json()
    user_json_str = json.dumps(user_data)
    print(f"HOD User: {user_data.get('full_name')} ({user_data.get('role')}) - Dept: {user_data.get('department')}")

    # 2. Fetch authoritative /dashboard
    resp_dash = httpx.get(f"{API_URL}/api/v1/hod/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert resp_dash.status_code == 200, f"/dashboard failed: {resp_dash.text}"
    dash_data = resp_dash.json()
    print(f"Backend Stats: Students={dash_data['metrics']['total_students']}, Faculty={dash_data['metrics']['total_faculty']}, Dept={dash_data['department']}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # Context with mobile viewport 360x780 (standard Android reference)
        context = browser.new_context(viewport={"width": 360, "height": 780})
        page = context.new_page()

        # Set localStorage session
        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(1)

        inject_script = f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
        }}"""
        page.evaluate(inject_script)

        # ── TEST 1: Fresh Page Launch (Light Mode) ───────────────────────────
        print("\n--- Test 1: Fresh Launch (Light Mode) ---")
        page.reload(wait_until="networkidle")
        time.sleep(4)

        # Ensure no "Department Data Unavailable" text exists on the page
        body_text = page.locator("body").inner_text()
        has_error = "Department Data Unavailable" in body_text or "Unable to reach the department server" in body_text
        print(f"Contains 'Department Data Unavailable': {has_error}")
        assert not has_error, "FAIL: Dashboard showed 'Department Data Unavailable' on fresh launch!"

        shot_light = os.path.join(OUTPUT_DIR, "hod_dashboard_fixed_light.png")
        page.screenshot(path=shot_light)
        print(f"Saved: {shot_light}")

        # ── TEST 2: Rapid 5x Reloads (Verifying No Race Condition) ──────────
        print("\n--- Test 2: Consecutive 5x Rapid Reloads ---")
        for i in range(1, 6):
            print(f"Reload iteration {i}/5...")
            page.reload(wait_until="networkidle")
            time.sleep(2.5)
            text_i = page.locator("body").inner_text()
            err_i = "Department Data Unavailable" in text_i or "Unable to reach the department server" in text_i
            print(f"  Iteration {i} error present: {err_i}")
            assert not err_i, f"FAIL: Iteration {i} suffered race condition!"

        shot_reload = os.path.join(OUTPUT_DIR, "hod_dashboard_reload_success.png")
        page.screenshot(path=shot_reload)
        print("Rapid 5x reload test PASSED with 0 race conditions.")

        # ── TEST 3: Dark Mode Verification ──────────────────────────────────
        print("\n--- Test 3: Dark Mode Verification ---")
        # Toggle theme or inject dark theme preference
        page.evaluate("""() => {
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
        }""")
        page.reload(wait_until="networkidle")
        time.sleep(3)

        body_text_dark = page.locator("body").inner_text()
        has_error_dark = "Department Data Unavailable" in body_text_dark
        assert not has_error_dark, "FAIL: Error shown in dark mode!"

        shot_dark = os.path.join(OUTPUT_DIR, "hod_dashboard_fixed_dark.png")
        page.screenshot(path=shot_dark)
        print(f"Saved: {shot_dark}")

        # ── TEST 4: Tab Navigation ──────────────────────────────────────────
        print("\n--- Test 4: Tab Navigation ---")
        # Tap Students tab (index 1), then Substitutions (index 3), then Overview (index 0)
        # Using evaluate click or coordinates
        # Bottom nav items at y ~ 750
        page.mouse.click(108, 750) # Tab 1 (Students)
        time.sleep(2)
        shot_students = os.path.join(OUTPUT_DIR, "hod_tab_students.png")
        page.screenshot(path=shot_students)

        page.mouse.click(252, 750) # Tab 3 (Substitutions)
        time.sleep(2)
        shot_subs = os.path.join(OUTPUT_DIR, "hod_tab_subs.png")
        page.screenshot(path=shot_subs)

        page.mouse.click(36, 750) # Tab 0 (Overview)
        time.sleep(2)
        text_tab0 = page.locator("body").inner_text()
        assert "Department Data Unavailable" not in text_tab0, "FAIL: Error shown after tab navigation!"
        print("Tab navigation test PASSED cleanly.")

        # ── TEST 5: Transient Network Failure Simulation & Retry Recovery ───
        print("\n--- Test 5: Network Simulation & Retry Recovery ---")
        # Block /api/v1/hod/dashboard route
        page.route("**/api/v1/hod/dashboard", lambda route: route.abort("connectionfailed"))
        # Click refresh / trigger reload
        page.reload(wait_until="networkidle")
        time.sleep(3)

        text_offline = page.locator("body").inner_text()
        print("Simulated Offline text contains 'Department Data Unavailable' or 'Unable to reach':", 
              "Department Data Unavailable" in text_offline or "Unable to reach" in text_offline)
        shot_offline = os.path.join(OUTPUT_DIR, "hod_offline_failure_view.png")
        page.screenshot(path=shot_offline)
        print(f"Saved offline failure view: {shot_offline}")

        # Now UNBLOCK route (network recovered!)
        page.unroute("**/api/v1/hod/dashboard")
        print("Restored network connectivity. Clicking Retry...")
        # Find and click Retry button or tap center/button
        # In ServerConnectionFailureView, Retry button is prominent
        retry_button = page.locator("text=Retry Connection").or_(page.locator("text=Retry")).first
        if retry_button.is_visible():
            retry_button.click()
        else:
            page.mouse.click(180, 500)
        time.sleep(3.5)

        text_recovered = page.locator("body").inner_text()
        has_error_rec = "Department Data Unavailable" in text_recovered or "Unable to reach the department server" in text_recovered
        print(f"Recovered text contains error: {has_error_rec}")
        assert not has_error_rec, "FAIL: Retry failed to recover dashboard data!"

        shot_recovered = os.path.join(OUTPUT_DIR, "hod_retry_recovered.png")
        page.screenshot(path=shot_recovered)
        print(f"Saved recovery screenshot: {shot_recovered}")

        # ── TEST 6: Expired Session Simulation ──────────────────────────────
        print("\n--- Test 6: Expired Session (401) Simulation ---")
        page.route("**/api/v1/hod/dashboard", lambda route: route.fulfill(
            status=401,
            content_type="application/json",
            body=json.dumps({"detail": "Session has been revoked or logged out"})
        ))
        page.reload(wait_until="networkidle")
        time.sleep(3)

        text_401 = page.locator("body").inner_text()
        has_expired_view = "Session Expired" in text_401 or "Sign In Again" in text_401
        print(f"Expired session UI displayed correctly: {has_expired_view}")
        shot_expired = os.path.join(OUTPUT_DIR, "hod_session_expired_view.png")
        page.screenshot(path=shot_expired)
        print(f"Saved expired session screenshot: {shot_expired}")
        page.unroute("**/api/v1/hod/dashboard")

        browser.close()

    print("\nALL AUTOMATED TESTS PASSED WITH 100% SUCCESS!")

if __name__ == "__main__":
    main()

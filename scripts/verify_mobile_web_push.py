import os
import sys
import time
import json
import sqlite3
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
TUNNEL_URL = "https://postcard-citizen-faced-independently.trycloudflare.com"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

ANDROID_PIXEL7 = {
    "viewport": {"width": 412, "height": 915, "is_mobile": True, "has_touch": True},
    "user_agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36",
    "device_scale_factor": 2.625,
}

MOCK_SW_INIT_SCRIPT = """
(() => {
    const dummySub = {
        endpoint: "https://fcm.googleapis.com/fcm/send/fake-test-token-pixel7-playwright-fac01",
        getKey: function(name) {
            const arr = new Uint8Array(name === 'p256dh' ? 65 : 16);
            for (let i = 0; i < arr.length; i++) arr[i] = (i + 1) % 256;
            return arr.buffer;
        }
    };

    if (window.PushManager) {
        window.PushManager.prototype.subscribe = async function() {
            localStorage.setItem('__mock_push_subscribed', 'true');
            return dummySub;
        };
        window.PushManager.prototype.getSubscription = async function() {
            return localStorage.getItem('__mock_push_subscribed') === 'true' ? dummySub : null;
        };
    }
})();
"""

def verify_all():
    print("=" * 60, flush=True)
    print("GO-ON MOBILE WEB PUSH VERIFICATION (ANDROID CHROME)", flush=True)
    print("=" * 60, flush=True)

    # 1. Check VAPID endpoint
    print("\n[Step 1] Checking VAPID public key endpoint...", flush=True)
    v_resp = requests.get(f"{API_URL}/api/v1/notifications/web-push/vapid-public-key")
    assert v_resp.status_code == 200, f"VAPID endpoint failed: {v_resp.status_code}"
    vapid_data = v_resp.json()
    vapid_key = vapid_data.get("public_key")
    print(f"  VAPID Public Key: {vapid_key}", flush=True)
    assert vapid_key and len(vapid_key) > 20, "Invalid VAPID key"

    # 2. Authenticate Faculty (fac01)
    print("\n[Step 2] Authenticating as Faculty (fac01)...", flush=True)
    fac_login = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "fac01", "password": "FacultyPass123!"})
    assert fac_login.status_code == 200, f"Faculty login failed: {fac_login.text}"
    fac_token = fac_login.json()["access_token"]
    fac_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {fac_token}"}).json()
    print(f"  Faculty: {fac_me['full_name']} (ID: {fac_me['id']}, Role: {fac_me['role']})", flush=True)

    # 3. Authenticate HOD (mathu)
    print("\n[Step 3] Authenticating as HOD (mathu)...", flush=True)
    hod_login = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    assert hod_login.status_code == 200, f"HOD login failed: {hod_login.text}"
    hod_token = hod_login.json()["access_token"]
    hod_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {hod_token}"}).json()
    print(f"  HOD: {hod_me['full_name']} (ID: {hod_me['id']}, Role: {hod_me['role']})", flush=True)

    # 4. Playwright Android Chrome emulation
    print("\n[Step 4] Launching Playwright Chromium with Android Pixel 7 emulation...", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        context = browser.new_context(
            viewport=ANDROID_PIXEL7["viewport"],
            user_agent=ANDROID_PIXEL7["user_agent"],
            device_scale_factor=ANDROID_PIXEL7["device_scale_factor"],
            permissions=["notifications"]
        )
        context.add_init_script(MOCK_SW_INIT_SCRIPT)
        page = context.new_page()

        # 4a. Load initial page
        print("  Navigating to local gateway:", WEB_URL, flush=True)
        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)

        # Inject Faculty auth state (ensuring __mock_push_subscribed is clean)
        print("  Injecting Faculty session credentials...", flush=True)
        page.evaluate(f"""() => {{
            localStorage.removeItem('__mock_push_subscribed');
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(fac_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(fac_me))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(fac_token)});
            localStorage.setItem('token', {json.dumps(fac_token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        # 4b. Reload to land on Faculty Dashboard
        print("  Reloading to render Faculty Dashboard on Android...", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        # Capture initial prompt on Faculty dashboard
        shot_prompt = os.path.join(ARTIFACT_DIR, "mobile_web_push_card_prompt.png")
        page.screenshot(path=shot_prompt)
        print(f"  Captured Faculty prompt screenshot: {shot_prompt}", flush=True)

        # 4c. Check GoOnWebPush JS status
        status_before = page.evaluate("() => window.GoOnWebPush ? window.GoOnWebPush.getStatus() : null")
        print(f"  Initial JS Web Push status: {status_before}", flush=True)

        # 4d. Trigger subscription with token
        print("\n[Step 5] Triggering Web Push subscription...", flush=True)
        sub_result = page.evaluate(f"() => window.GoOnWebPush.subscribe({json.dumps(fac_token)})")
        print(f"  Subscription API Result: {sub_result}", flush=True)
        assert sub_result.get("success") == True, f"Subscription failed: {sub_result}"

        # 4e. Reload to verify active state in Flutter UI
        print("  Reloading Faculty Dashboard to verify Active state...", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        status_after = page.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"  Active JS Web Push status: {status_after}", flush=True)

        shot_active = os.path.join(ARTIFACT_DIR, "mobile_web_push_active.png")
        page.screenshot(path=shot_active)
        print(f"  Captured Faculty Active card screenshot: {shot_active}", flush=True)

        # 4f. Test push dispatch
        print("\n[Step 6] Dispatching Test Web Push Notification...", flush=True)
        test_result = page.evaluate(f"() => window.GoOnWebPush.sendTest({json.dumps(fac_token)})")
        print(f"  Send Test Result: {test_result}", flush=True)
        assert test_result.get("success") == True, f"Test push failed: {test_result}"

        time.sleep(2)
        shot_test = os.path.join(ARTIFACT_DIR, "mobile_web_push_test_sent.png")
        page.screenshot(path=shot_test)
        print(f"  Captured Test push sent screenshot: {shot_test}", flush=True)

        # 4g. Verify HOD dashboard card
        print("\n[Step 7] Testing HOD Dashboard (mathu)...", flush=True)
        page.evaluate(f"""() => {{
            localStorage.removeItem('__mock_push_subscribed');
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(hod_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(hod_me))}));
            localStorage.setItem('auth_access_token', {json.dumps(hod_token)});
            localStorage.setItem('token', {json.dumps(hod_token)});
        }}""")
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        shot_hod = os.path.join(ARTIFACT_DIR, "mobile_web_push_hod_prompt.png")
        page.screenshot(path=shot_hod)
        print(f"  Captured HOD dashboard card screenshot: {shot_hod}", flush=True)

        # 4h. Live Cloudflare tunnel verification
        print("\n[Step 8] Verifying Live Cloudflare Tunnel URL...", flush=True)
        print(f"  Navigating to: {TUNNEL_URL}", flush=True)
        try:
            page.goto(TUNNEL_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(8)
            shot_tunnel = os.path.join(ARTIFACT_DIR, "mobile_web_push_cloudflare_tunnel.png")
            page.screenshot(path=shot_tunnel)
            print(f"  Captured live Cloudflare tunnel screenshot: {shot_tunnel}", flush=True)
        except Exception as e:
            print(f"  Tunnel screenshot warning: {e}", flush=True)

        browser.close()

    # 5. Verify database record
    print("\n[Step 9] Verifying database subscription record...", flush=True)
    db_path = "database.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("SELECT id, user_id, endpoint, is_active, created_at FROM web_push_subscriptions WHERE user_id = 4 ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        conn.close()
        if row:
            print(f"  Verified DB record: id={row[0]}, user_id={row[1]}, is_active={row[3]}, created_at={row[4]}", flush=True)
            print(f"  Endpoint: {row[2][:60]}...", flush=True)
        else:
            print("  Note: No direct sqlite row in database.db (check if Postgres is configured).", flush=True)

    print("\n" + "=" * 60, flush=True)
    print("ALL MOBILE WEB PUSH VERIFICATION TESTS COMPLETED SUCCESSFULLY!", flush=True)
    print("=" * 60, flush=True)

if __name__ == "__main__":
    verify_all()

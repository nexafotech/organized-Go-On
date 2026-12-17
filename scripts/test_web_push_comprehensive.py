import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
import asyncio
import urllib.request
from playwright.async_api import async_playwright

from app.core.database import SessionLocal
from app.models.user import User
from app.models.notification import WebPushSubscription
from app.core.security import create_access_token
from app.services.web_push_service import WebPushService

BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = "C:/Users/rethi/.gemini/antigravity/brain/fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def run_api_tests():
    print("=" * 60)
    print("PHASE 1: Backend Web Push API Verification")
    print("=" * 60)

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "mathu").first()
        if not user:
            user = db.query(User).first()
        assert user is not None, "No test user found in database"
        print(f"[OK] Using test user: {user.username} (ID: {user.id})")

        token = create_access_token(str(user.id), user.role.value)
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        # 1. Test VAPID public key endpoint
        req = urllib.request.Request(f"{API_URL}/api/v1/notifications/web-push/vapid-public-key")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            pub_key = data.get("public_key")
            assert pub_key and len(pub_key) > 60, f"Invalid VAPID key: {pub_key}"
            print(f"[OK] VAPID Public Key endpoint verified: {pub_key[:16]}... (Length: {len(pub_key)})")

        # 2. Test initial status
        req = urllib.request.Request(f"{API_URL}/api/v1/notifications/web-push/status", headers=headers)
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[OK] Initial WebPush Status: active_count={data['active_count']}, has_active={data['has_active_subscription']}")

        # 3. Test Subscription Registration (Android Mobile profile)
        test_endpoint = "https://fcm.googleapis.com/fcm/send/test-android-device-token-12345"
        sub_payload = {
            "endpoint": test_endpoint,
            "keys": {
                "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4Ywf_00qmCGfWB-3OJ10T2506t0z9St50xA0EGh2UB1xJznRRO3ffuqc",
                "auth": "tBHItDaA7mzs0V09lo3Qrw"
            },
            "platform": "android_web",
            "user_agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
        }
        req = urllib.request.Request(
            f"{API_URL}/api/v1/notifications/web-push/subscribe",
            data=json.dumps(sub_payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data.get("success") is True
            sub_id = data.get("subscription_id")
            print(f"[OK] Subscribed successfully with ID {sub_id} (platform: {data.get('platform')})")

        # 4. Verify status after subscription
        req = urllib.request.Request(f"{API_URL}/api/v1/notifications/web-push/status", headers=headers)
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["has_active_subscription"] is True
            print(f"[OK] Status updated: has_active_subscription=True, active_count={data['active_count']}")

        # 5. Content Validation: Reject empty notification
        sub_obj = db.get(WebPushSubscription, sub_id)
        empty_res = WebPushService.send_web_push(
            subscription=sub_obj,
            title="",
            body="",
            db=db
        )
        assert empty_res["success"] is False
        print(f"[OK] Content validation correctly rejected empty notification: {empty_res['error']}")

        # 6. Test Unsubscribe
        unsub_payload = {"endpoint": test_endpoint}
        req = urllib.request.Request(
            f"{API_URL}/api/v1/notifications/web-push/unsubscribe",
            data=json.dumps(unsub_payload).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["success"] is True
            print("[OK] Unsubscribed successfully")

        # 7. Verify status after unsubscribe
        req = urllib.request.Request(f"{API_URL}/api/v1/notifications/web-push/status", headers=headers)
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["has_active_subscription"] is False
            print("[OK] Verified has_active_subscription=False after unsubscribe")

        # Clean up test row
        db.query(WebPushSubscription).filter(WebPushSubscription.id == sub_id).delete()
        db.commit()
        print("[OK] Cleaned up temporary test record")

    finally:
        db.close()


async def run_browser_tests():
    print("\n" + "=" * 60)
    print("PHASE 2: Browser & Mobile Emulation UI Verification")
    print("=" * 60)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. Android Chrome Mobile - Not Enabled ("Stay updated" card)
        # -------------------------------------------------------------
        android_context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
        )
        # Mock Notification.permission = 'default'
        await android_context.add_init_script("""
            Object.defineProperty(Notification, 'permission', { value: 'default', writable: true, configurable: true });
        """)
        page = await android_context.new_page()
        await page.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        status_not_enabled = await page.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"[OK] Android Chrome (Default/Not Enabled) Status: {status_not_enabled}")
        assert status_not_enabled.get("state") == "not_enabled"

        # Render Light Card
        await page.evaluate("""() => {
            const container = document.createElement('div');
            container.id = 'webpush-test-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.left = '16px';
            container.style.right = '16px';
            container.style.zIndex = '999999';
            document.body.appendChild(container);
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'light' });
        }""")
        await page.wait_for_timeout(600)
        await page.screenshot(path=f"{ARTIFACT_DIR}/webpush_android_card_light.png")
        print("[OK] Saved webpush_android_card_light.png")

        # Render Dark Card
        await page.evaluate("""() => {
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'dark' });
        }""")
        await page.wait_for_timeout(500)
        await page.screenshot(path=f"{ARTIFACT_DIR}/webpush_android_card_dark.png")
        print("[OK] Saved webpush_android_card_dark.png")
        await android_context.close()

        # -------------------------------------------------------------
        # 2. Android Chrome Mobile - Enabled (Active state with Test button)
        # -------------------------------------------------------------
        active_context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
        )
        await active_context.add_init_script("""
            Object.defineProperty(Notification, 'permission', { value: 'granted', writable: true, configurable: true });
            // Mock active service worker registration with subscription
            navigator.serviceWorker.getRegistration = async () => ({
                pushManager: {
                    getSubscription: async () => ({
                        endpoint: 'https://fcm.googleapis.com/fcm/send/active-device-token-123',
                        getKey: () => new Uint8Array([1, 2, 3, 4]).buffer
                    })
                }
            });
        """)
        page_active = await active_context.new_page()
        await page_active.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await page_active.wait_for_timeout(1500)

        status_active = await page_active.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"[OK] Android Chrome (Active/Enabled) Status: {status_active}")
        assert status_active.get("state") == "enabled"

        # Render Active card in Light and Dark
        await page_active.evaluate("""() => {
            const container = document.createElement('div');
            container.id = 'webpush-test-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.left = '16px';
            container.style.right = '16px';
            container.style.zIndex = '999999';
            document.body.appendChild(container);
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'light' });
        }""")
        await page_active.wait_for_timeout(600)
        await page_active.screenshot(path=f"{ARTIFACT_DIR}/webpush_active_card_light.png")
        print("[OK] Saved webpush_active_card_light.png")

        await page_active.evaluate("""() => {
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'dark' });
        }""")
        await page_active.wait_for_timeout(500)
        await page_active.screenshot(path=f"{ARTIFACT_DIR}/webpush_active_card_dark.png")
        print("[OK] Saved webpush_active_card_dark.png")
        await active_context.close()

        # -------------------------------------------------------------
        # 3. iPhone Mobile Safari - Browser Tab (Setup required: Add to Home Screen)
        # -------------------------------------------------------------
        iphone_context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1"
        )
        page_iphone = await iphone_context.new_page()
        await page_iphone.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await page_iphone.wait_for_timeout(1500)

        status_iphone_tab = await page_iphone.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"[OK] iPhone Safari Tab Status: {status_iphone_tab}")
        assert status_iphone_tab.get("state") == "ios_pwa_required"

        await page_iphone.evaluate("""() => {
            const container = document.createElement('div');
            container.id = 'webpush-test-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.left = '16px';
            container.style.right = '16px';
            container.style.zIndex = '999999';
            document.body.appendChild(container);
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'light' });
        }""")
        await page_iphone.wait_for_timeout(600)
        await page_iphone.screenshot(path=f"{ARTIFACT_DIR}/webpush_iphone_pwa_required_light.png")
        print("[OK] Saved webpush_iphone_pwa_required_light.png")

        await page_iphone.evaluate("""() => {
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'dark' });
        }""")
        await page_iphone.wait_for_timeout(500)
        await page_iphone.screenshot(path=f"{ARTIFACT_DIR}/webpush_iphone_pwa_required_dark.png")
        print("[OK] Saved webpush_iphone_pwa_required_dark.png")
        await iphone_context.close()

        # -------------------------------------------------------------
        # 4. iPhone Standalone PWA - Home Screen Mode
        # -------------------------------------------------------------
        pwa_context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1"
        )
        await pwa_context.add_init_script("""
            Object.defineProperty(navigator, 'standalone', { value: true, configurable: true });
            Object.defineProperty(Notification, 'permission', { value: 'default', writable: true, configurable: true });
        """)
        page_pwa = await pwa_context.new_page()
        await page_pwa.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await page_pwa.wait_for_timeout(1500)

        status_pwa = await page_pwa.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"[OK] iPhone Standalone PWA Status: {status_pwa}")
        assert status_pwa.get("state") == "not_enabled"
        assert status_pwa.get("platform") == "ios_pwa"

        await page_pwa.evaluate("""() => {
            const container = document.createElement('div');
            container.id = 'webpush-test-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.left = '16px';
            container.style.right = '16px';
            container.style.zIndex = '999999';
            document.body.appendChild(container);
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'light' });
        }""")
        await page_pwa.wait_for_timeout(600)
        await page_pwa.screenshot(path=f"{ARTIFACT_DIR}/webpush_iphone_pwa_standalone_light.png")
        print("[OK] Saved webpush_iphone_pwa_standalone_light.png")
        await pwa_context.close()

        # -------------------------------------------------------------
        # 5. Permission Denied State
        # -------------------------------------------------------------
        denied_context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36"
        )
        await denied_context.add_init_script("""
            Object.defineProperty(Notification, 'permission', { value: 'denied', writable: true, configurable: true });
        """)
        page_denied = await denied_context.new_page()
        await page_denied.goto(f"{BASE_URL}/", wait_until="domcontentloaded")
        await page_denied.wait_for_timeout(1500)

        status_denied = await page_denied.evaluate("() => window.GoOnWebPush.getStatus()")
        print(f"[OK] Permission Denied Status: {status_denied}")
        assert status_denied.get("state") == "denied"

        await page_denied.evaluate("""() => {
            const container = document.createElement('div');
            container.id = 'webpush-test-container';
            container.style.position = 'fixed';
            container.style.top = '20px';
            container.style.left = '16px';
            container.style.right = '16px';
            container.style.zIndex = '999999';
            document.body.appendChild(container);
            return window.GoOnWebPush.renderCard('webpush-test-container', { theme: 'light' });
        }""")
        await page_denied.wait_for_timeout(600)
        await page_denied.screenshot(path=f"{ARTIFACT_DIR}/webpush_permission_denied_light.png")
        print("[OK] Saved webpush_permission_denied_light.png")
        await denied_context.close()

        await browser.close()
        print("\nAll browser & emulation scenarios successfully verified!")

if __name__ == "__main__":
    run_api_tests()
    asyncio.run(run_browser_tests())

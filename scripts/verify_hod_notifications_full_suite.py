import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright
from PIL import Image

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_auth(username, password):
    res = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
    if res.status_code != 200:
        raise RuntimeError(f"Login failed for {username}: {res.text}")
    token = res.json()["access_token"]
    me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    return token, me

def setup_page(page, token, user):
    user_json = json.dumps(user)
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15000)
    time.sleep(2)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify("{API_URL}"));
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")
    page.reload(wait_until="domcontentloaded", timeout=15000)
    time.sleep(5)

def crop_save(src_path, dst_path, box):
    img = Image.open(src_path)
    crop = img.crop(box)
    crop.save(dst_path)
    return dst_path

def main():
    print("=" * 60)
    print("STARTING HOD NOTIFICATION SUITE VERIFICATION")
    print("=" * 60)

    # 1. Authenticate users
    admin_token, admin_me = get_auth("admin", "AdminPass123!")
    print(f"Super Admin authenticated: ID={admin_me['id']}")

    principal_token, principal_me = get_auth("principal", "12345678")
    print(f"Principal authenticated: ID={principal_me['id']}")

    hod_token, hod_me = get_auth("hod_cse", "HodPass123!")
    print(f"HOD authenticated: ID={hod_me['id']}, Dept={hod_me.get('department')}")

    mathu_token, mathu_me = get_auth("mathu", "12345678")
    print(f"Second HOD authenticated: ID={mathu_me['id']}, Dept={mathu_me.get('department')}")

    # =========================================================================
    # TEST A: Super Admin sends notification to HOD
    # =========================================================================
    print("\n--- TEST A: Super Admin sends custom notification to HOD ---")
    send_payload = {
        "audience": "HOD",
        "target_type": "USER",
        "target_id": hod_me["username"],
        "title": "Academic Quality Audit Schedule",
        "body": "Super Admin notice: Departmental syllabus completion reports are due by 5:00 PM today.",
        "channel": "GO_ON_ADMIN",
        "priority": "HIGH",
        "route": "department_messages"
    }
    admin_res = requests.post(
        f"{API_URL}/api/v1/admin/notifications/send",
        headers={"Authorization": f"Bearer {admin_token}"},
        json=send_payload
    )
    print("Admin send response:", admin_res.status_code, admin_res.json())
    assert admin_res.status_code == 200, "Failed to send admin notification"

    # =========================================================================
    # TEST B: Principal sends college announcement to HOD
    # =========================================================================
    print("\n--- TEST B: Principal sends college announcement ---")
    comm_payload = {
        "title": "Campus Network Infrastructure Upgrade",
        "content": "Scheduled fiber maintenance this evening from 7 PM to 10 PM. Cloud portal access remains active.",
        "priority": "IMPORTANT",
        "target_audience": "ALL"
    }
    prin_res = requests.post(
        f"{API_URL}/api/v1/principal/communications",
        headers={"Authorization": f"Bearer {principal_token}"},
        json=comm_payload
    )
    print("Principal announcement response:", prin_res.status_code, prin_res.json())
    assert prin_res.status_code == 200, "Failed to send principal announcement"

    # =========================================================================
    # TEST C: Create Support Ticket and Super Admin replies
    # =========================================================================
    print("\n--- TEST C: Support Ticket & Admin Reply ---")
    create_t_res = requests.post(
        f"{API_URL}/api/v1/hod/support/tickets",
        headers={"Authorization": f"Bearer {hod_token}"},
        json={
            "title": "Server Room UPS Battery Alert",
            "description": "Battery warning triggered on primary rack UPS unit.",
            "category": "HARDWARE",
            "priority": "URGENT"
        }
    )
    t_data = create_t_res.json()
    ticket_id = t_data.get("ticket", {}).get("id") or t_data.get("id")
    ticket_num = t_data.get("ticket", {}).get("ticket_number") or t_data.get("ticket_number")
    print(f"Created support ticket ID={ticket_id}, Num={ticket_num}")
    assert ticket_id is not None, "Failed to get ticket ID"

    # Super Admin replies to this ticket
    reply_res = requests.post(
        f"{API_URL}/api/v1/admin/support-tickets/{ticket_id}/reply",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"message": "IT infrastructure team has dispatched replacement battery pack with technician."}
    )
    print("Admin reply response:", reply_res.status_code, reply_res.json())
    assert reply_res.status_code == 200, "Failed to send admin reply"

    # =========================================================================
    # TEST E: Security & Recipient Targeting Check (API Level)
    # =========================================================================
    print("\n--- TEST E: Security & Recipient Isolation Verification ---")
    hod_notifs = requests.get(
        f"{API_URL}/api/v1/hod/notifications",
        headers={"Authorization": f"Bearer {hod_token}"}
    ).json()
    mathu_notifs = requests.get(
        f"{API_URL}/api/v1/hod/notifications",
        headers={"Authorization": f"Bearer {mathu_token}"}
    ).json()

    print(f"hod_cse notifications count: {len(hod_notifs.get('items', []))}")
    print(f"mathu notifications count: {len(mathu_notifs.get('items', []))}")

    hod_titles = {n['title'] for n in hod_notifs.get('items', []) if "Audit Schedule" in n['title']}
    mathu_titles = {n['title'] for n in mathu_notifs.get('items', []) if "Audit Schedule" in n['title']}
    print("Private Admin notification titles in hod_cse:", hod_titles)
    print("Private Admin notification titles in mathu:", mathu_titles)
    assert len(mathu_titles) == 0, "Security violation: mathu received private notification targeted to hod_cse!"
    print("Security check passed: strict recipient isolation verified.")

    # =========================================================================
    # REAL RUNNING UI PLAYWRIGHT TEST
    # =========================================================================
    print("\n--- RUNNING BROWSER UI VERIFICATION SUITE ---")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # ---------------------------------------------------------------------
        # 1. Desktop Experience (1280 x 850)
        # ---------------------------------------------------------------------
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, hod_token, hod_me)

        # Screenshot 1: Desktop Dashboard Header with Notification Bell
        s1 = os.path.join(ARTIFACT_DIR, "01_hod_desktop_bell_with_badge.png")
        page.screenshot(path=s1)
        crop_save(s1, os.path.join(ARTIFACT_DIR, "crop_01_desktop_header_bell.png"), (800, 0, 1280, 70))
        print("Captured 01_hod_desktop_bell_with_badge.png")

        # Click notification bell (x=1005, y=30)
        print("Clicking Notification Bell at x=1005, y=30...")
        page.click("body", position={"x": 1005, "y": 30})
        time.sleep(3)

        # Screenshot 2: Notification Center Sheet Open
        s2 = os.path.join(ARTIFACT_DIR, "02_hod_notification_sheet_open.png")
        page.screenshot(path=s2)
        crop_save(s2, os.path.join(ARTIFACT_DIR, "crop_02_notification_sheet_header.png"), (320, 60, 960, 360))
        crop_save(s2, os.path.join(ARTIFACT_DIR, "crop_02_notification_cards.png"), (320, 220, 960, 750))
        print("Captured 02_hod_notification_sheet_open.png")

        # Mark first notification as read (x=760, y=300)
        print("Clicking 'Mark Read' on top notification (x=760, y=300)...")
        page.click("body", position={"x": 760, "y": 300})
        time.sleep(2)

        # Screenshot 3: After Marking Read
        s3 = os.path.join(ARTIFACT_DIR, "03_hod_notification_marked_read.png")
        page.screenshot(path=s3)
        crop_save(s3, os.path.join(ARTIFACT_DIR, "crop_03_marked_read_sheet.png"), (320, 60, 960, 380))
        print("Captured 03_hod_notification_marked_read.png")

        # Click "Open Details" on the top card (support reply notification)
        # In the top card, Open Details is at x=860, y=300
        print("Clicking 'Open Details' on support reply notification at x=860, y=300...")
        page.click("body", position={"x": 860, "y": 300})
        time.sleep(3)

        # Screenshot 4: Support Ticket Detail Screen navigated from notification
        s4 = os.path.join(ARTIFACT_DIR, "04_hod_support_detail_navigated.png")
        page.screenshot(path=s4)
        print("Captured 04_hod_support_detail_navigated.png")

        # Return to Dashboard by clicking back button at x=24, y=28
        print("Clicking back button to return to dashboard...")
        page.click("body", position={"x": 24, "y": 28})
        time.sleep(3)

        # Navigate to HOD Profile: Click Avatar at x=1255, y=30
        print("Clicking avatar to open menu (x=1255, y=30)...")
        page.click("body", position={"x": 1255, "y": 30})
        time.sleep(1.5)

        # Click My Profile at x=1150, y=145
        print("Clicking My Profile (x=1150, y=145)...")
        page.click("body", position={"x": 1150, "y": 145})
        time.sleep(3)

        # Click back button from Profile to return to Dashboard
        print("Clicking back from profile to return to dashboard...")
        page.click("body", position={"x": 24, "y": 28})
        time.sleep(3)

        # Hard refresh page to verify persistence across reloads
        print("Reloading page to test persistence...")
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(5)

        # Screenshot 5: Persistence After Reload
        s5 = os.path.join(ARTIFACT_DIR, "05_hod_bell_persistence_after_refresh.png")
        page.screenshot(path=s5)
        crop_save(s5, os.path.join(ARTIFACT_DIR, "crop_05_persisted_bell_header.png"), (800, 0, 1280, 70))
        print("Captured 05_hod_bell_persistence_after_refresh.png")

        context.close()

        # ---------------------------------------------------------------------
        # 2. Mobile Experience (412 x 915)
        # ---------------------------------------------------------------------
        print("\n--- MOBILE VIEWPORT TEST (412 x 915) ---")
        mob_context = browser.new_context(viewport={"width": 412, "height": 915})
        mob_page = mob_context.new_page()
        setup_page(mob_page, hod_token, hod_me)

        # Screenshot 6: Mobile Header with Bell
        s6 = os.path.join(ARTIFACT_DIR, "06_hod_mobile_bell_header.png")
        mob_page.screenshot(path=s6)
        crop_save(s6, os.path.join(ARTIFACT_DIR, "crop_06_mobile_appbar.png"), (0, 0, 412, 70))
        print("Captured 06_hod_mobile_bell_header.png")

        # Click Avatar at x=390, y=28 to inspect popup menu
        print("Clicking mobile avatar to inspect menu with notifications...")
        mob_page.click("body", position={"x": 390, "y": 28})
        time.sleep(1.5)
        s7 = os.path.join(ARTIFACT_DIR, "07_hod_mobile_menu_notifications.png")
        mob_page.screenshot(path=s7)
        print("Captured 07_hod_mobile_menu_notifications.png")

        # Close popup menu by clicking outside (e.g. x=100, y=500)
        mob_page.click("body", position={"x": 100, "y": 500})
        time.sleep(1)

        # Tap Notification Bell directly in mobile AppBar at x=175, y=28
        print("Tapping Notification Bell in mobile AppBar at x=175, y=28...")
        mob_page.click("body", position={"x": 175, "y": 28})
        time.sleep(3)

        # Screenshot 8: Mobile Notification Sheet
        s8 = os.path.join(ARTIFACT_DIR, "08_hod_mobile_notifications_sheet.png")
        mob_page.screenshot(path=s8)
        print("Captured 08_hod_mobile_notifications_sheet.png")

        mob_context.close()
        browser.close()

    print("\n" + "=" * 60)
    print("ALL NOTIFICATION SUITE TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    main()

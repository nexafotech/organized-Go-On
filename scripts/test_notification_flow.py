import subprocess
import time
import json
import sqlite3
import re
import os
import sys

# Ensure root dir is on path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app.core.database import SessionLocal
from app.services.fcm_service import FCMService
from app.services.notification_service import NotificationService
from app.models.notification import DeviceToken, NotificationLog
from app.models.user import User

def run_adb(args):
    res = subprocess.run(["adb"] + args, capture_output=True, text=True, errors="replace")
    return res.stdout.strip()

def get_active_app_notifications():
    out = run_adb(["shell", "dumpsys", "notification", "--noredact"])
    records = out.split("NotificationRecord(")
    results = []
    for r in records[1:]:
        if "pkg=com.aifaceattendance.mobile_app" in r:
            # Skip autogroup summary headers
            if "AUTOGROUP_SUMMARY" in r or "GROUP_SUMMARY" in r:
                continue
            key_m = re.search(r"key=([^\s]+)", r)
            channel_m = re.search(r"channel=([^\s\)]+)", r)
            tag_m = re.search(r"tag=([^\s]+)", r)
            id_m = re.search(r"id=(\d+)", r)
            title_m = re.search(r"android\.title=String \((.*?)\)", r)
            text_m = re.search(r"android\.text=String \((.*?)\)", r)
            time_m = re.search(r"mRankingTimeMs=.*?\((\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", r)
            
            results.append({
                "key": key_m.group(1) if key_m else "",
                "channel": channel_m.group(1) if channel_m else "",
                "tag": tag_m.group(1) if tag_m else "",
                "id": id_m.group(1) if id_m else "",
                "title": title_m.group(1) if title_m else "",
                "text": text_m.group(1) if text_m else "",
                "time": time_m.group(1) if time_m else "",
            })
    return results

def test_flow():
    print("[TEST] 1. Inspecting connected Android device...")
    devices = run_adb(["devices"])
    print(devices)
    assert "device" in devices, "No ADB device connected!"

    db = SessionLocal()
    try:
        # User 57 is student RETHISH S
        token_rec = db.query(DeviceToken).filter(DeviceToken.user_id == 57, DeviceToken.is_active == True).first()
        if not token_rec:
            print("[TEST ERROR] No active token for user 57!")
            return False
        token = token_rec.token
        print(f"[TEST] Using active device token: {token[:12]}... (User 57)")

        # Clear existing notifications
        print("[TEST] Force stopping app to reset old tray state...")
        run_adb(["shell", "am", "force-stop", "com.aifaceattendance.mobile_app"])
        time.sleep(1)

        initial_notifs = get_active_app_notifications()
        print(f"[TEST] Active Go-On notifications after clean start: {len(initial_notifs)}")

        # ----------------------------------------------------------------------
        # TEST 1: Meaningful Attendance Notification
        # ----------------------------------------------------------------------
        print("\n--- TEST 1: Attendance Push Notification ---")
        att_title = "Attendance: Present — Computer Networks"
        att_body = "Dr. Raman marked you Present for Computer Networks, Period 2, on 25 Oct 2026."
        res1 = FCMService.send_push_to_user_devices(
            db=db,
            user_id=57,
            title=att_title,
            body=att_body,
            data={
                "type": "attendance",
                "channel_id": "GO_ON_ATTENDANCE",
                "route": "attendance",
                "subject": "Computer Networks",
                "status": "Present",
                "date": "2026-10-25",
            },
            channel_id="GO_ON_ATTENDANCE",
            high_importance=True
        )
        print(f"[TEST 1 Push Result] {res1}")
        time.sleep(3)

        notifs1 = get_active_app_notifications()
        print(f"[TEST 1 Active Notifications Count] {len(notifs1)}")
        for n in notifs1:
            print(f"  -> Title: '{n['title']}' | Text: '{n['text']}' | Channel: {n['channel']} | ID: {n['id']} | Tag: {n['tag']}")
        
        assert len(notifs1) == 1, f"Expected exactly 1 notification, found {len(notifs1)}!"
        assert notifs1[0]["title"] == att_title, f"Expected '{att_title}', got '{notifs1[0]['title']}'"
        assert notifs1[0]["text"] == att_body, f"Expected '{att_body}', got '{notifs1[0]['text']}'"
        assert notifs1[0]["text"].strip() != "", "Notification body is empty!"
        print("[TEST 1 PASSED] Exactly 1 non-empty Attendance notification displayed!")

        # ----------------------------------------------------------------------
        # TEST 2: Meaningful Next Class Reminder
        # ----------------------------------------------------------------------
        print("\n--- TEST 2: Next Class Reminder Notification ---")
        class_title = "Next Class: Machine Learning"
        class_body = "Your next class is Machine Learning — Period 3 at 11:15 AM in Room 405."
        res2 = FCMService.send_push_to_user_devices(
            db=db,
            user_id=57,
            title=class_title,
            body=class_body,
            data={
                "type": "next_class",
                "channel_id": "GO_ON_NEXT_CLASS",
                "route": "student_timetable",
                "subject": "Machine Learning",
                "period": "3",
            },
            channel_id="GO_ON_NEXT_CLASS",
            high_importance=True
        )
        print(f"[TEST 2 Push Result] {res2}")
        time.sleep(3)

        notifs2 = get_active_app_notifications()
        print(f"[TEST 2 Active Notifications Count] {len(notifs2)}")
        for n in notifs2:
            print(f"  -> Title: '{n['title']}' | Text: '{n['text']}' | Channel: {n['channel']} | ID: {n['id']} | Tag: {n['tag']}")

        assert len(notifs2) == 2, f"Expected exactly 2 notifications (1 attendance + 1 next class), found {len(notifs2)}!"
        next_class_notif = next((n for n in notifs2 if "Machine Learning" in n["title"]), None)
        assert next_class_notif is not None, "Next class notification not found!"
        assert next_class_notif["title"] == class_title
        assert next_class_notif["text"] == class_body
        print("[TEST 2 PASSED] Next class reminder displayed cleanly without duplication!")

        # ----------------------------------------------------------------------
        # TEST 3: Admin Announcement Broadcast
        # ----------------------------------------------------------------------
        print("\n--- TEST 3: Admin Broadcast Notification ---")
        admin_title = "College Announcement: Semester Exam Schedule Released"
        admin_body = "The end-semester practical and theory examination timetables are now available in the portal."
        res3 = FCMService.send_push_to_user_devices(
            db=db,
            user_id=57,
            title=admin_title,
            body=admin_body,
            data={
                "type": "admin_custom",
                "channel_id": "GO_ON_ADMIN",
                "route": "announcements",
            },
            channel_id="GO_ON_ADMIN",
            high_importance=True
        )
        print(f"[TEST 3 Push Result] {res3}")
        time.sleep(3)

        notifs3 = get_active_app_notifications()
        print(f"[TEST 3 Active Notifications Count] {len(notifs3)}")
        for n in notifs3:
            print(f"  -> Title: '{n['title']}' | Text: '{n['text']}' | Channel: {n['channel']} | ID: {n['id']} | Tag: {n['tag']}")

        assert len(notifs3) == 3, f"Expected exactly 3 notifications (1 attendance + 1 next class + 1 announcement), found {len(notifs3)}!"
        print("[TEST 3 PASSED] Admin announcement delivered cleanly without duplication!")

        # ----------------------------------------------------------------------
        # TEST 4: Empty Payload Sanitization & Rejection
        # ----------------------------------------------------------------------
        print("\n--- TEST 4: Empty Notification Body Sanitization ---")
        # When an empty title & body are submitted, sanitize_payload must NEVER allow blank notification
        clean_t, clean_b, str_data = FCMService.sanitize_payload("", "", {"channel_id": "GO_ON_GENERAL"})
        print(f"  Sanitized empty inputs -> Title: '{clean_t}', Body: '{clean_b}'")
        assert clean_t != "Go-On", "Generic 'Go-On' title must be replaced!"
        assert len(clean_b.strip()) > 0, "Body must never be empty!"
        print("[TEST 4 PASSED] Sanitization prevents blank notifications!")

        # Capture drawer screenshot
        print("\n[TEST] Capturing notification drawer screenshot...")
        run_adb(["shell", "cmd", "statusbar", "expand-notifications"])
        time.sleep(2)
        artifact_path = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\device_notification_drawer_after.png"
        subprocess.run(f"adb exec-out screencap -p > \"{artifact_path}\"", shell=True)
        print(f"[TEST] Screenshot saved to: {artifact_path}")
        
        # Collapse drawer back
        run_adb(["shell", "cmd", "statusbar", "collapse"])

        print("\n==========================================")
        print("ALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")
        print("==========================================")
        return True
    finally:
        db.close()

if __name__ == "__main__":
    success = test_flow()
    sys.exit(0 if success else 1)

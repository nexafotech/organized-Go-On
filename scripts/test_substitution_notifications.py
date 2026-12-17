import sys
import os
import time
import json
import subprocess
import requests

# Reconfigure stdout for utf-8 on Windows
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models import (
    User, Faculty, Student, ClassSection, Subject, Period,
    FacultySubstitution, SubstitutionStatus, NotificationLog
)
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def run_adb(cmd_list):
    full_cmd = ["adb", "-s", "RZCY935CVJF"] + cmd_list
    res = subprocess.run(full_cmd, capture_output=True, text=True, errors="replace", timeout=10)
    return res.stdout.strip()

def capture_device_drawer(screenshot_name):
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    out_path = os.path.join(ARTIFACT_DIR, screenshot_name)
    print(f"[*] Expanding notification drawer on Samsung device and capturing: {screenshot_name}", flush=True)
    run_adb(["shell", "cmd", "statusbar", "expand-notifications"])
    time.sleep(1.5)
    res = subprocess.run(["adb", "-s", "RZCY935CVJF", "exec-out", "screencap", "-p"], capture_output=True, timeout=10)
    with open(out_path, "wb") as f:
        f.write(res.stdout)
    time.sleep(0.5)
    run_adb(["shell", "cmd", "statusbar", "collapse"])
    print(f"[+] Saved drawer screenshot to {out_path} ({os.path.getsize(out_path)} bytes)", flush=True)
    return out_path

def main():
    print("=" * 70, flush=True)
    print("GO-ON AUTOMATIC SUBSTITUTION NOTIFICATIONS E2E VERIFICATION SUITE", flush=True)
    print("=" * 70, flush=True)

    # 1. Clean previous test records on 2026-10-26 so test starts clean
    with SessionLocal() as db:
        subs_to_del = db.query(FacultySubstitution).filter(FacultySubstitution.date == "2026-10-26").all()
        for s in subs_to_del:
            db.query(NotificationLog).filter(NotificationLog.data_payload.like(f'%"substitution_id": "{s.id}"%')).delete(synchronize_session=False)
            db.delete(s)
        db.commit()
        print("[+] Cleaned previous test substitutions and notification logs for 2026-10-26", flush=True)

    # 2. Authenticate HOD
    with SessionLocal() as db:
        hod_user = db.query(User).filter(User.email == "hod_cse@college.edu").first()
        if not hod_user:
            print("[!] ERROR: HOD user hod_cse@college.edu not found!", flush=True)
            sys.exit(1)
        token = create_access_token(subject=str(hod_user.id), role=hod_user.role.value)
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    print(f"[+] Authenticated as HOD (User ID: {hod_user.id}, Dept: CSE Cyber Security)", flush=True)

    # 3. Test Requirement 1 & 9: Overlap / Conflict Rejection
    print("\n--- TEST 1: Overlapping Faculty Assignment Rejection ---", flush=True)
    conflict_payload = {
        "absent_faculty_id": 7,  # Santhiya
        "assignments": [
            {
                "substitute_faculty_id": 6,  # Shankar (Already teaching Class 5 Period 1)
                "date": "2026-10-26",
                "period_id": 1,
                "class_id": 4,
                "subject_id": 10,
                "reason": "Test Overlap Conflict"
            }
        ]
    }
    
    with SessionLocal() as db:
        notif_count_before = db.query(NotificationLog).count()

    resp_conflict = requests.post(f"{BASE_URL}/api/v1/hod/substitutions", json=conflict_payload, headers=headers)
    print(f"[*] Overlap assignment request returned HTTP {resp_conflict.status_code}", flush=True)
    
    assert resp_conflict.status_code == 400, f"Expected 400, got {resp_conflict.status_code}: {resp_conflict.text}"
    detail = resp_conflict.json().get("detail", "")
    print(f"[+] Conflict rejection message: \"{detail}\"", flush=True)
    assert "Conflict for candidate Shankar" in detail or "Already teaching" in detail, f"Unexpected detail: {detail}"

    with SessionLocal() as db:
        notif_count_after_conflict = db.query(NotificationLog).count()
    assert notif_count_after_conflict == notif_count_before, "Notifications were erroneously sent during a rejected conflict!"
    print("[+] PASS: Overlap conflict correctly rejected with HTTP 400 and zero notifications dispatched.", flush=True)

    # 4. Test Requirement 1, 3, 5, 6, 7, 8: Valid Substitution Creation & Targeted Scoped Dispatch
    print("\n--- TEST 2: Valid Substitution Creation & Scoped Delivery ---", flush=True)
    valid_payload = {
        "absent_faculty_id": 7,  # Santhiya
        "assignments": [
            {
                "substitute_faculty_id": 5,  # Sivakumar (Free in Period 1)
                "date": "2026-10-26",
                "period_id": 1,
                "class_id": 4,  # II Year CSE Cyber Security - Class 1
                "subject_id": 10,  # Foundations of Data Science
                "reason": "Official Leave Coverage"
            }
        ]
    }

    resp_create = requests.post(f"{BASE_URL}/api/v1/hod/substitutions", json=valid_payload, headers=headers)
    print(f"[*] Create substitution request returned HTTP {resp_create.status_code}", flush=True)
    assert resp_create.status_code == 200, f"Expected 200, got {resp_create.status_code}: {resp_create.text}"

    create_data = resp_create.json()
    subs = create_data.get("substitutions", [])
    assert len(subs) > 0, "No substitutions returned in response"
    sub_id = subs[0]["id"]
    print(f"[+] Substitution created successfully! Substitution ID: {sub_id}", flush=True)

    # Allow async push threads / FCM network roundtrip
    print("[*] Waiting 3 seconds for push notification dispatch...", flush=True)
    time.sleep(3)

    # Verify notifications in database
    with SessionLocal() as db:
        # A. Check Substitute Faculty (Sivakumar, Faculty ID 5, user_id=6)
        siva_fac = db.query(Faculty).filter(Faculty.id == 5).first()
        siva_notif = db.query(NotificationLog).filter(
            NotificationLog.user_id == siva_fac.user_id,
            NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
            NotificationLog.data_payload.like('%"action": "assigned"%')
        ).first()

        assert siva_notif is not None, "Substitute faculty notification not found in NotificationLog!"
        print(f"[+] Substitute Faculty Notification Verified:", flush=True)
        print(f"    Title: {siva_notif.title}", flush=True)
        print(f"    Body:  {siva_notif.body}", flush=True)
        print(f"    Status: {siva_notif.status}", flush=True)
        assert siva_notif.title == "Class Substitution Assigned"
        assert "Foundations of Data Science" in siva_notif.body
        assert "II Year CSE Cyber Security - Class 1" in siva_notif.body
        assert "Period 1" in siva_notif.body
        assert "Santhiya" in siva_notif.body

        # B. Check Original Faculty (Santhiya, Faculty ID 7, user_id=8)
        santhiya_fac = db.query(Faculty).filter(Faculty.id == 7).first()
        santhiya_notif = db.query(NotificationLog).filter(
            NotificationLog.user_id == santhiya_fac.user_id,
            NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
            NotificationLog.data_payload.like('%"action": "assigned"%')
        ).first()

        assert santhiya_notif is not None, "Original faculty notification not found in NotificationLog!"
        print(f"[+] Original Faculty Notification Verified:", flush=True)
        print(f"    Title: {santhiya_notif.title}", flush=True)
        print(f"    Body:  {santhiya_notif.body}", flush=True)
        print(f"    Status: {santhiya_notif.status}", flush=True)
        assert santhiya_notif.title == "Class Substitution Arranged"
        assert "Sivakumar" in santhiya_notif.body

        # C. Check Affected Class 4 Students
        class_4_students = db.query(Student).filter(Student.class_id == 4, Student.is_active == True).all()
        print(f"[*] Verifying Class 4 students notification delivery (Total students: {len(class_4_students)})...", flush=True)
        
        class_4_notif_count = 0
        rethish_received = False
        for stu in class_4_students:
            stu_notif = db.query(NotificationLog).filter(
                NotificationLog.user_id == stu.user_id,
                NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
                NotificationLog.data_payload.like('%"action": "assigned"%')
            ).first()
            if stu_notif:
                class_4_notif_count += 1
                if stu.user_id == 57:  # RETHISH S
                    rethish_received = True
                    print(f"[+] Class 4 Target Student (User 57 RETHISH S) Notification Verified:", flush=True)
                    print(f"    Title: {stu_notif.title}", flush=True)
                    print(f"    Body:  {stu_notif.body}", flush=True)
                    print(f"    Delivery Status: {stu_notif.status}", flush=True)
                    assert stu_notif.title == "Class Faculty Update"
                    assert "Foundations of Data Science" in stu_notif.body
                    assert "Sivakumar" in stu_notif.body
                    assert "Period 1" in stu_notif.body

        assert class_4_notif_count > 0, "No Class 4 students received the notification!"
        assert rethish_received, "Target student User 57 (RETHISH S) did not receive the notification!"
        print(f"[+] Total Class 4 students notified: {class_4_notif_count}/{len(class_4_students)}", flush=True)

        # D. Strict Scoping Check: Class 5 Students Must NOT Receive Notification
        class_5_students = db.query(Student).filter(Student.class_id == 5, Student.is_active == True).all()
        class_5_notif_count = 0
        for stu in class_5_students:
            stu_notif = db.query(NotificationLog).filter(
                NotificationLog.user_id == stu.user_id,
                NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%')
            ).first()
            if stu_notif:
                class_5_notif_count += 1
        
        assert class_5_notif_count == 0, f"Scope leak! {class_5_notif_count} Class 5 students received Class 4 substitution notification!"
        print(f"[+] Strict Scoping Verified: Exactly 0 Class 5 students notified (100% scoped).", flush=True)

    # Capture Device UI Screenshot
    capture_device_drawer("device_substitution_active.png")

    # 5. Test Requirement 1 & 10: Substitution Cancellation
    print("\n--- TEST 3: Substitution Cancellation & Scoped Notification ---", flush=True)
    cancel_payload = {
        "reason": "Regular faculty Santhiya resumed duty"
    }
    resp_cancel = requests.post(f"{BASE_URL}/api/v1/hod/substitutions/{sub_id}/cancel", json=cancel_payload, headers=headers)
    print(f"[*] Cancel substitution request returned HTTP {resp_cancel.status_code}", flush=True)
    assert resp_cancel.status_code == 200, f"Expected 200, got {resp_cancel.status_code}: {resp_cancel.text}"
    print(f"[+] Substitution #{sub_id} successfully cancelled.", flush=True)

    print("[*] Waiting 3 seconds for cancellation push notification dispatch...", flush=True)
    time.sleep(3)

    # Verify cancellation notifications in database
    with SessionLocal() as db:
        # A. Check Substitute Faculty (Sivakumar, user_id=6)
        siva_cancel_notif = db.query(NotificationLog).filter(
            NotificationLog.user_id == siva_fac.user_id,
            NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
            NotificationLog.data_payload.like('%"action": "cancelled"%')
        ).first()
        assert siva_cancel_notif is not None, "Substitute faculty cancellation notification not found!"
        print(f"[+] Substitute Faculty Cancellation Notification Verified:", flush=True)
        print(f"    Title: {siva_cancel_notif.title}", flush=True)
        print(f"    Body:  {siva_cancel_notif.body}", flush=True)
        assert siva_cancel_notif.title == "Class Substitution Cancelled"

        # B. Check Original Faculty (Santhiya, user_id=8)
        santhiya_cancel_notif = db.query(NotificationLog).filter(
            NotificationLog.user_id == santhiya_fac.user_id,
            NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
            NotificationLog.data_payload.like('%"action": "cancelled"%')
        ).first()
        assert santhiya_cancel_notif is not None, "Original faculty cancellation notification not found!"
        print(f"[+] Original Faculty Cancellation Notification Verified:", flush=True)
        print(f"    Title: {santhiya_cancel_notif.title}", flush=True)
        print(f"    Body:  {santhiya_cancel_notif.body}", flush=True)
        assert santhiya_cancel_notif.title == "Class Substitution Cancelled"

        # C. Check Class 4 Students
        rethish_cancel_received = False
        for stu in class_4_students:
            if stu.user_id == 57:
                stu_cancel_notif = db.query(NotificationLog).filter(
                    NotificationLog.user_id == stu.user_id,
                    NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
                    NotificationLog.data_payload.like('%"action": "cancelled"%')
                ).first()
                if stu_cancel_notif:
                    rethish_cancel_received = True
                    print(f"[+] Class 4 Target Student (User 57 RETHISH S) Cancellation Notification Verified:", flush=True)
                    print(f"    Title: {stu_cancel_notif.title}", flush=True)
                    print(f"    Body:  {stu_cancel_notif.body}", flush=True)
                    assert "Substitution Cancelled" in stu_cancel_notif.title
                    assert "cancelled" in stu_cancel_notif.body

        assert rethish_cancel_received, "Target student User 57 did not receive cancellation notification!"

        # D. Strict Scoping Check on Cancellation
        class_5_cancel_count = 0
        for stu in class_5_students:
            stu_cancel_notif = db.query(NotificationLog).filter(
                NotificationLog.user_id == stu.user_id,
                NotificationLog.data_payload.like(f'%"substitution_id": "{sub_id}"%'),
                NotificationLog.data_payload.like('%"action": "cancelled"%')
            ).first()
            if stu_cancel_notif:
                class_5_cancel_count += 1
        assert class_5_cancel_count == 0, f"Scope leak on cancellation! {class_5_cancel_count} Class 5 students notified!"
        print(f"[+] Strict Cancellation Scoping Verified: Exactly 0 Class 5 students notified.", flush=True)

    # Capture Device UI Screenshot for Cancellation
    capture_device_drawer("device_substitution_cancelled.png")

    print("\n" + "=" * 70, flush=True)
    print("ALL SUBSTITUTION NOTIFICATION TESTS PASSED SUCCESSFULLY!", flush=True)
    print("=" * 70, flush=True)

if __name__ == "__main__":
    main()

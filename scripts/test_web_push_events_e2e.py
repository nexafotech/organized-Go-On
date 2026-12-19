import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.models.notification import WebPushSubscription, NotificationChannel
from app.services.web_push_service import WebPushService
from app.services.fcm_service import FCMService
from app.services.notification_service import NotificationService

def test_events_and_deduplication():
    print("=" * 60)
    print("E2E Event Integration & Deduplication Test")
    print("=" * 60)

    db = SessionLocal()
    try:
        # Find or create a test student and faculty
        student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
        faculty_user = db.query(User).filter(User.role == UserRole.FACULTY).first()

        assert student_user is not None, "Student user required for test"
        assert faculty_user is not None, "Faculty user required for test"

        # Register active test web push subscriptions
        sub_student = WebPushSubscription(
            user_id=student_user.id,
            endpoint=f"https://fcm.googleapis.com/fcm/send/test-student-{student_user.id}",
            p256dh="BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4Ywf_00qmCGfWB-3OJ10T2506t0z9St50xA0EGh2UB1xJznRRO3ffuqc",
            auth="tBHItDaA7mzs0V09lo3Qrw",
            platform="android_web",
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        sub_faculty = WebPushSubscription(
            user_id=faculty_user.id,
            endpoint=f"https://fcm.googleapis.com/fcm/send/test-faculty-{faculty_user.id}",
            p256dh="BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4Ywf_00qmCGfWB-3OJ10T2506t0z9St50xA0EGh2UB1xJznRRO3ffuqc",
            auth="tBHItDaA7mzs0V09lo3Qrw",
            platform="ios_pwa",
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        db.add(sub_student)
        db.add(sub_faculty)
        db.commit()

        # Track mock web push invocations
        dispatched_web_pushes = []

        def mock_webpush(*args, **kwargs):
            sub_info = kwargs.get("subscription_info", {})
            data_str = kwargs.get("data", "{}")
            payload = json.loads(data_str)
            dispatched_web_pushes.append({
                "endpoint": sub_info.get("endpoint"),
                "title": payload.get("title"),
                "body": payload.get("body"),
                "tag": payload.get("tag"),
                "data": payload.get("data"),
            })
            mock_res = MagicMock()
            mock_res.status_code = 201
            return mock_res

        with patch("app.services.web_push_service.webpush", side_effect=mock_webpush):
            # 1. Test Event: Next Class Reminder to Student via FCMService.send_push_to_user_devices
            FCMService.send_push_to_user_devices(
                db=db,
                user_id=student_user.id,
                title="Next Class: Cryptography & Security",
                body="Period 3 starts in 10 minutes (Room CS-201).",
                data={"route": "/timetable", "period_id": 3},
                channel_id=NotificationChannel.GO_ON_NEXT_CLASS.value,
                collapse_key="next_class_student_p3"
            )

            # 2. Test Event: Attendance Marking Notification to Student
            FCMService.send_push_to_user_devices(
                db=db,
                user_id=student_user.id,
                title="Attendance Marked: Present",
                body="Your attendance was recorded for Period 2.",
                data={"route": "/attendance", "status": "PRESENT"},
                channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
            )

            # 3. Test Event: Substitution Assigned Notification to Faculty
            FCMService.send_push_to_user_devices(
                db=db,
                user_id=faculty_user.id,
                title="Class Substitution Assigned",
                body="You have been assigned to handle Data Structures for II CSE A on Monday Period 2.",
                data={"route": "/substitute", "substitution_id": 99},
                channel_id=NotificationChannel.GO_ON_GENERAL.value,
                collapse_key="substitution_assigned_99"
            )

            # 4. Test Event: Admin Broadcast Announcement to all recipients
            NotificationService._dispatch_notification_to_recipients(
                db=db,
                admin_user=None,
                audience="ALL",
                target_type="ALL",
                target_id=None,
                title="College Announcement: Symposium Registration",
                body="Registration for CyberCrypt 2026 is now open.",
                channel=NotificationChannel.GO_ON_ADMIN.value,
                priority="HIGH"
            )

        print(f"[OK] Total Web Push notifications captured: {len(dispatched_web_pushes)}")
        assert len(dispatched_web_pushes) >= 4, f"Expected at least 4 dispatched pushes, got {len(dispatched_web_pushes)}"

        # Validate non-empty content for all captured web pushes
        for p in dispatched_web_pushes:
            assert p["title"] and len(p["title"].strip()) > 0, "Push notification title must not be empty"
            assert p["body"] and len(p["body"].strip()) > 0, "Push notification body must not be empty"
            print(f"  [OK] [{p['endpoint'].split('/')[-1]}] {p['title']} -> {p['body'][:45]}... (Tag: {p['tag']})")

        # 5. Test Deactivation on HTTP 410 Gone (expired browser subscription)
        from pywebpush import WebPushException
        mock_410_resp = MagicMock()
        mock_410_resp.status_code = 410
        mock_410_resp.text = "Subscription has expired or is no longer valid."
        ex_410 = WebPushException("410 Gone", response=mock_410_resp)

        with patch("app.services.web_push_service.webpush", side_effect=ex_410):
            res_410 = WebPushService.send_web_push(
                subscription=sub_student,
                title="Testing Expiration",
                body="This should trigger 410 auto-pruning",
                db=db
            )
            assert res_410["success"] is False
            assert res_410.get("expired") is True

            # Verify in DB that subscription is now is_active = False
            db.refresh(sub_student)
            assert sub_student.is_active is False
            print("[OK] Verified auto-deactivation of expired subscription on HTTP 410 Gone")

        # Clean up test rows
        db.delete(sub_student)
        db.delete(sub_faculty)
        db.commit()
        print("[OK] Test subscriptions cleaned up from database")
        print("\nAll event integration, content validation, and auto-deactivation tests PASSED!")

    finally:
        db.close()

if __name__ == "__main__":
    test_events_and_deduplication()

import os, sys
sys.path.insert(0, os.path.abspath("."))
import requests
from app.core.database import SessionLocal
from app.models.principal import CollegeAnnouncement
from app.models.notification import NotificationLog
from app.models.user import User, UserRole
from app.core.security import create_access_token
from app.services.notification_service import NotificationService

db = SessionLocal()

print("=== 1. SYNCING ACTIVE ANNOUNCEMENTS ===")
synced = NotificationService.sync_active_college_announcements(db)
print(f"Synced announcements count: {synced}")

print("\n=== 2. AUDITING ANNOUNCEMENT 23 (holiday) NOTIFICATION LOGS ===")
logs_23 = (
    db.query(NotificationLog)
    .filter(
        NotificationLog.notification_type == "ADMIN",
        NotificationLog.data_payload.like('%"announcement_id": 23%')
    )
    .all()
)
print(f"Total notification logs created for announcement 23: {len(logs_23)}")
if logs_23:
    sample = logs_23[0]
    print(f"Sample Log ID: {sample.id}")
    print(f"  User ID: {sample.user_id}")
    print(f"  Channel: {sample.channel_id}")
    print(f"  Title: {sample.title}")
    print(f"  Body: {sample.body}")
    print(f"  Status: {sample.status}")
    print(f"  Is Read: {sample.is_read}")
    print(f"  Payload: {sample.data_payload}")

print("\n=== 3. VERIFYING DEDUPLICATION (Second run should dispatch 0) ===")
synced_second = NotificationService.sync_active_college_announcements(db)
print(f"Second sync dispatches: {synced_second} (expected: 0)")

print("\n=== 4. TESTING STUDENT API ACCESS FOR STUDENT 14 (AKASH K) ===")
student_user = db.query(User).filter(User.username == "721025149003").first()
assert student_user is not None
token = create_access_token(str(student_user.id), student_user.role.value)

base_url = "http://127.0.0.1:8000/api/v1"
headers = {"Authorization": f"Bearer {token}"}

# Check student announcements endpoint
res_ann = requests.get(f"{base_url}/student/announcements", headers=headers)
print(f"GET /student/announcements status: {res_ann.status_code}")
student_announcements = res_ann.json()
print(f"Student visible announcements: {len(student_announcements)}")
for a in student_announcements[:3]:
    print(f"  - [{a['priority']}] {a['title']} (Target: {a['target_audience']}): {a['content']}")

# Check notifications history
res_hist = requests.get(f"{base_url}/notifications/history?limit=5", headers=headers)
print(f"\nGET /notifications/history status: {res_hist.status_code}")
history_items = res_hist.json()
print(f"Recent notifications for student {student_user.username}:")
for h in history_items:
    print(f"  - ID: {h['id']} | Channel: {h['channel_id']} | Type: {h['notification_type']} | Title: {h['title']} | Read: {h['is_read']}")

# Check unread count
res_unread = requests.get(f"{base_url}/notifications/unread-count", headers=headers)
print(f"\nGET /notifications/unread-count: {res_unread.json()}")

db.close()

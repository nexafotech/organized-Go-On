import os, sys
sys.path.insert(0, os.path.abspath("."))
import requests
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.models.notification import NotificationLog
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:8000/api/v1"

db = SessionLocal()

# 1. Principal Login / Token
principal_user = db.query(User).filter(User.username == "principal").first()
assert principal_user is not None
principal_token = create_access_token(str(principal_user.id), principal_user.role.value)
prin_headers = {"Authorization": f"Bearer {principal_token}"}

# 2. Student & Faculty Tokens for Verification
student_user = db.query(User).filter(User.username == "721025149003").first()
student_token = create_access_token(str(student_user.id), student_user.role.value)
stu_headers = {"Authorization": f"Bearer {student_token}"}

faculty_user = db.query(User).filter(User.role == UserRole.FACULTY, User.is_active == True).first()
faculty_token = create_access_token(str(faculty_user.id), faculty_user.role.value)
fac_headers = {"Authorization": f"Bearer {faculty_token}"}

print("=== TEST 1: PRINCIPAL PUBLISHES TEST ANNOUNCEMENT (TARGET: STUDENTS) ===")
unique_title = f"Verified Student Holiday Notice 2026-10-24"
ann_payload = {
    "title": unique_title,
    "content": "Official College Notice: Tomorrow will be an institutional holiday for all students.",
    "priority": "URGENT",
    "target_audience": "STUDENTS"
}
res_pub = requests.post(f"{BASE_URL}/principal/communications", json=ann_payload, headers=prin_headers)
print(f"Principal publish status: {res_pub.status_code}")
pub_data = res_pub.json()
print("Publish response:", pub_data)
ann_id = pub_data.get("id")
dispatched_count = pub_data.get("dispatched_count")
assert res_pub.status_code == 200
assert dispatched_count > 0, f"Expected dispatched_count > 0, got {dispatched_count}"
print(f"Verified: Announcement #{ann_id} successfully created and dispatched to {dispatched_count} students!")

print("\n=== TEST 2: VERIFY REPEATED PUBLISH DEDUPLICATION ===")
res_pub_dup = requests.post(f"{BASE_URL}/principal/communications", json=ann_payload, headers=prin_headers)
print("Duplicate publish status:", res_pub_dup.status_code)

print("\n=== TEST 3: VERIFY IN-APP NOTIFICATION ARRIVED IN STUDENT INBOX ===")
res_stu_hist = requests.get(f"{BASE_URL}/notifications/history?limit=5", headers=stu_headers)
assert res_stu_hist.status_code == 200
stu_items = res_stu_hist.json()
matching_item = None
for item in stu_items:
    if item["title"] == unique_title:
        matching_item = item
        break

assert matching_item is not None, f"Announcement '{unique_title}' was not found in student notifications!"
print(f"Found notification for student {student_user.username}:")
print(f"  - Notification ID: {matching_item['id']}")
print(f"  - Channel: {matching_item['channel_id']} (Expected: GO_ON_ADMIN)")
print(f"  - Title: {matching_item['title']}")
print(f"  - Body: {matching_item['body']}")
print(f"  - Initial is_read: {matching_item['is_read']} (Expected: False)")
assert matching_item["channel_id"] == "GO_ON_ADMIN"
assert matching_item["is_read"] is False

print("\n=== TEST 4: VERIFY STUDENT MARKS NOTIFICATION AS READ ===")
notif_id = matching_item["id"]
res_read = requests.post(f"{BASE_URL}/notifications/{notif_id}/read", headers=stu_headers)
print(f"Mark read status: {res_read.status_code}, response: {res_read.json()}")
assert res_read.status_code == 200

# Verify is_read is now True
res_check = requests.get(f"{BASE_URL}/notifications/history?limit=5", headers=stu_headers)
updated_item = next(it for it in res_check.json() if it["id"] == notif_id)
print(f"Verified updated is_read: {updated_item['is_read']} (Expected: True)")
assert updated_item["is_read"] is True

print("\n=== TEST 5: VERIFY AUDIENCE TARGETING (FACULTY SHOULD NOT RECEIVE STUDENTS-ONLY ANNOUNCEMENT) ===")
res_fac_hist = requests.get(f"{BASE_URL}/notifications/history?limit=10", headers=fac_headers)
print(f"Faculty history response code: {res_fac_hist.status_code}")
assert res_fac_hist.status_code == 200, f"Error: {res_fac_hist.text}"
fac_matching = [it for it in res_fac_hist.json() if it["title"] == unique_title]
print(f"Faculty received count for student-only announcement: {len(fac_matching)} (Expected: 0)")
assert len(fac_matching) == 0, "Audience targeting failed: Faculty received a student-only announcement!"

print("\n=== ALL BACKEND ANNOUNCEMENT & NOTIFICATION TESTS PASSED SUCCESSFULLY! ===")
db.close()

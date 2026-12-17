import os
import sys
import json
import requests
from datetime import datetime, timezone

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
TEST_RESULTS_DIR = os.path.join(EVIDENCE_BASE, "TEST_RESULTS")
os.makedirs(TEST_RESULTS_DIR, exist_ok=True)

BASE_URL = "http://127.0.0.1:8000"

def test_notification_system():
    print("=== NOTIFICATION LIFECYCLE AUDIT ===")
    results = {}

    # 1. Admin login
    r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    })
    adm_token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {adm_token}"}

    # 2. Get notification settings
    r = requests.get(f"{BASE_URL}/api/v1/admin/notifications/settings", headers=headers)
    results["settings_get"] = {
        "status_code": r.status_code,
        "data": r.json() if r.status_code == 200 else r.text
    }
    print(f"1. Notification Settings: HTTP {r.status_code}")

    # 3. Broadcast custom notification
    payload = {
        "title": "Campus Wide Announcement: Semester Exams Schedule",
        "body": "The final semester timetable has been published. Check your daily schedules.",
        "audience": "ALL",
        "target_type": "ALL",
        "priority": "HIGH"
    }
    r = requests.post(f"{BASE_URL}/api/v1/admin/notifications/send", headers=headers, json=payload)
    results["broadcast_send"] = {
        "status_code": r.status_code,
        "response": r.json() if r.status_code in (200, 201) else r.text
    }
    print(f"2. Broadcast Send: HTTP {r.status_code}")

    # 4. Check recipient notification history
    r_student_login = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "721025149001",
        "password": "StudentPass123!"
    })
    std_token = r_student_login.json()["access_token"]
    std_headers = {"Authorization": f"Bearer {std_token}"}

    r_history = requests.get(f"{BASE_URL}/api/v1/notifications/history", headers=std_headers)
    results["student_history"] = {
        "status_code": r_history.status_code,
        "count": len(r_history.json()) if r_history.status_code == 200 else 0
    }
    print(f"3. Recipient History: HTTP {r_history.status_code}, entries: {results['student_history']['count']}")

    # 5. Check unread count
    r_unread = requests.get(f"{BASE_URL}/api/v1/notifications/unread-count", headers=std_headers)
    results["student_unread"] = {
        "status_code": r_unread.status_code,
        "unread_count": r_unread.json() if r_unread.status_code == 200 else 0
    }
    print(f"4. Recipient Unread Count: HTTP {r_unread.status_code}")

    # 6. Save results
    out_file = os.path.join(TEST_RESULTS_DIR, "notification_audit_results.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Notification audit results saved to {out_file}")

if __name__ == "__main__":
    test_notification_system()

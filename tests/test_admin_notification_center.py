import os
import requests
import pytest

BASE_URL = os.getenv("GOON_TEST_BASE_URL", "http://127.0.0.1:8000")
ADMIN_USER = os.getenv("GOON_TEST_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("GOON_TEST_ADMIN_PASS", "AdminPass123!")

def test_admin_notification_center_endpoints():
    # 1. Login as Admin
    login_resp = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"username_or_email": ADMIN_USER, "password": ADMIN_PASS},
        timeout=15,
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.status_code}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Fetch history
    history_resp = requests.get(f"{BASE_URL}/api/v1/notifications/history?limit=20", headers=headers, timeout=15)
    assert history_resp.status_code == 200, f"Fetch history failed: {history_resp.status_code}"
    history = history_resp.json()
    assert len(history) >= 2, f"Expected at least 2 notifications, got {len(history)}"

    target_item = history[1]
    target_id = target_item["id"]

    # 3. Pin target notification
    pin_resp = requests.post(f"{BASE_URL}/api/v1/notifications/{target_id}/pin", headers=headers)
    assert pin_resp.status_code == 200, f"Pin failed: {pin_resp.text}"
    assert pin_resp.json()["success"] is True

    # 4. Verify pinned item is at the top of history
    after_pin_resp = requests.get(f"{BASE_URL}/api/v1/notifications/history?limit=20", headers=headers)
    assert after_pin_resp.status_code == 200
    after_pin = after_pin_resp.json()
    assert after_pin[0]["id"] == target_id, "Pinned item must be at index 0 (top of history)"
    assert after_pin[0]["is_pinned"] is True
    assert after_pin[0]["pinned_at"] is not None

    # 5. Mark as read
    read_resp = requests.post(f"{BASE_URL}/api/v1/notifications/{target_id}/read", headers=headers)
    assert read_resp.status_code == 200, f"Mark read failed: {read_resp.text}"

    # 6. Attempt direct delete while pinned -> must be rejected (400)
    del_pinned_resp = requests.delete(f"{BASE_URL}/api/v1/notifications/{target_id}", headers=headers)
    assert del_pinned_resp.status_code == 400, f"Deleting pinned notification should return 400, got: {del_pinned_resp.status_code}"

    # 7. Unpin target notification
    unpin_resp = requests.post(f"{BASE_URL}/api/v1/notifications/{target_id}/unpin", headers=headers)
    assert unpin_resp.status_code == 200, f"Unpin failed: {unpin_resp.text}"
    assert unpin_resp.json()["success"] is True

    # 8. Verify unpinned in history
    after_unpin_resp = requests.get(f"{BASE_URL}/api/v1/notifications/history?limit=20", headers=headers)
    unpinned_item = [x for x in after_unpin_resp.json() if x["id"] == target_id][0]
    assert unpinned_item["is_pinned"] is False
    assert unpinned_item["pinned_at"] is None

    # 9. Test delete read endpoint (DELETE /api/v1/notifications/read)
    del_read_resp = requests.delete(f"{BASE_URL}/api/v1/notifications/read", headers=headers)
    assert del_read_resp.status_code == 200, f"Delete read failed: {del_read_resp.text}"
    del_read_data = del_read_resp.json()
    assert "deleted_count" in del_read_data
    assert "pinned_preserved_count" in del_read_data
    print(f"Delete read success: deleted={del_read_data['deleted_count']}, pinned_preserved={del_read_data['pinned_preserved_count']}")

if __name__ == "__main__":
    test_admin_notification_center_endpoints()
    print("All backend tests passed successfully!")

import os
import requests
import pytest

BASE_URL = os.getenv("GOON_TEST_BASE_URL", "http://127.0.0.1:8000")
ADMIN_USER = os.getenv("GOON_TEST_ADMIN_USER", "admin")
ADMIN_PASS = os.getenv("GOON_TEST_ADMIN_PASS", "AdminPass123!")
EXPECTED_TOP_DATE = os.getenv("GOON_TEST_EXPECTED_DATE")

def test_admin_attendance_and_sessions_chronological_ordering():
    # 1. Login as Admin
    login_resp = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"username_or_email": ADMIN_USER, "password": ADMIN_PASS},
        timeout=15,
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.status_code}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Verify Attendance Records Ordering
    att_resp = requests.get(f"{BASE_URL}/api/v1/admin/attendance?limit=50", headers=headers, timeout=15)
    assert att_resp.status_code == 200, f"Attendance API failed: {att_resp.status_code}"
    att_records = att_resp.json()
    assert len(att_records) > 0, "No attendance records found"

    if EXPECTED_TOP_DATE:
        first_record = att_records[0]
        assert first_record["session_date"] == EXPECTED_TOP_DATE, (
            f"Expected {EXPECTED_TOP_DATE} at index 0, got {first_record['session_date']}"
        )

    # Verify all records are sorted in non-increasing (descending) date order
    dates = [r["session_date"] for r in att_records if r.get("session_date")]
    assert dates == sorted(dates, reverse=True), (
        f"Attendance records are not in descending date order: {dates[:10]}"
    )

    # 3. Verify Class Sessions Ordering
    sess_resp = requests.get(f"{BASE_URL}/api/v1/admin/sessions", headers=headers, timeout=15)
    assert sess_resp.status_code == 200, f"Sessions API failed: {sess_resp.status_code}"
    sessions = sess_resp.json()
    assert len(sessions) > 0, "No sessions found"

    if EXPECTED_TOP_DATE:
        first_session = sessions[0]
        assert first_session["date"] == EXPECTED_TOP_DATE, (
            f"Expected {EXPECTED_TOP_DATE} at index 0, got {first_session['date']}"
        )

    # Verify all sessions are sorted in non-increasing (descending) date order
    sess_dates = [s["date"] for s in sessions if s.get("date")]
    assert sess_dates == sorted(sess_dates, reverse=True), (
        f"Sessions are not in descending date order: {sess_dates[:10]}"
    )
    print("All backend attendance ordering assertions passed successfully!")

if __name__ == "__main__":
    test_admin_attendance_and_sessions_chronological_ordering()
    print("Test passed!")

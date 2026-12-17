import requests
import pytest

BASE_URL = "http://127.0.0.1:8000"

def test_admin_attendance_and_sessions_chronological_ordering():
    # 1. Login as Admin
    login_resp = requests.post(
        f"{BASE_URL}/api/v1/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"}
    )
    assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Verify Attendance Records Ordering
    att_resp = requests.get(f"{BASE_URL}/api/v1/admin/attendance?limit=50", headers=headers)
    assert att_resp.status_code == 200, f"Attendance API failed: {att_resp.text}"
    att_records = att_resp.json()
    assert len(att_records) > 0, "No attendance records found"

    # Top attendance record must be today's date (2026-10-26)
    first_record = att_records[0]
    assert first_record["session_date"] == "2026-10-26", (
        f"Expected today's attendance (2026-10-26) at index 0, got {first_record['session_date']}"
    )

    # Verify all records are sorted in non-increasing (descending) date order
    dates = [r["session_date"] for r in att_records if r.get("session_date")]
    assert dates == sorted(dates, reverse=True), (
        f"Attendance records are not in descending date order: {dates[:10]}"
    )

    # 3. Verify Class Sessions Ordering
    sess_resp = requests.get(f"{BASE_URL}/api/v1/admin/sessions", headers=headers)
    assert sess_resp.status_code == 200, f"Sessions API failed: {sess_resp.text}"
    sessions = sess_resp.json()
    assert len(sessions) > 0, "No sessions found"

    # Top session must be today's date (2026-10-26)
    first_session = sessions[0]
    assert first_session["date"] == "2026-10-26", (
        f"Expected today's session (2026-10-26) at index 0, got {first_session['date']}"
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

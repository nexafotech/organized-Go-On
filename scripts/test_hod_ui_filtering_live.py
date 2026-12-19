import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright
import openpyxl

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def test_live_filtering():
    print("=== Authenticating as HOD ===")
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    headers = {"Authorization": f"Bearer {token}"}

    print("\n=== Test 1: Testing attendance filter by Student Search ===")
    search_resp = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-24&to_date=2026-10-24&search=Abishek", headers=headers)
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    print(f"Records found for 'Abishek': {search_data['records_count']}")
    assert search_data['records_count'] > 0
    for r in search_data['records']:
        assert "abishek" in r['student_name'].lower() or "abishek" in r['roll_number'].lower()
    print("Attendance Student Search filter PASSED!")

    print("\n=== Test 2: Testing attendance filter by Class ===")
    c4_resp = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-24&to_date=2026-10-24&class_id=4", headers=headers)
    assert c4_resp.status_code == 200
    c4_data = c4_resp.json()
    print(f"Records found for Class 4: {c4_data['records_count']}")
    assert c4_data['records_count'] == 190
    assert c4_data['class_name'] == "II Year CSE Cyber Security - Class 1"
    print("Attendance Class filter PASSED!")

    print("\n=== Test 3: Testing attendance filter by Status ===")
    abs_resp = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-24&to_date=2026-10-24&status=Absent", headers=headers)
    assert abs_resp.status_code == 200
    abs_data = abs_resp.json()
    print(f"Records found for Status 'Absent': {abs_data['records_count']}")
    assert abs_data['records_count'] == 1
    assert abs_data['records'][0]['status'] == "ABSENT"
    print("Attendance Status filter PASSED!")

    print("\n=== Test 4: Testing multi-day date range (2026-10-22 to 2026-10-24) ===")
    range_resp = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-22&to_date=2026-10-24", headers=headers)
    assert range_resp.status_code == 200
    range_data = range_resp.json()
    print(f"Records found for 3-day range: {range_data['records_count']}")
    assert range_data['records_count'] == 1242
    print("Multi-day Attendance date range PASSED!")

    print("\n=== Test 5: Testing Date Range Validation Error (To Date < From Date) ===")
    bad_resp = requests.get(f"{API_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-25&to_date=2026-10-20", headers=headers)
    assert bad_resp.status_code == 400
    print(f"Validation error returned: {bad_resp.json()['detail']}")
    assert "To Date cannot be earlier than From Date" in bad_resp.json()['detail']
    print("Date validation error handling PASSED!")

    print("\n=== Test 6: Testing Faculty Substitution filter by Status (CONFIRMED) ===")
    sub_conf_resp = requests.get(f"{API_URL}/api/v1/hod/reports/substitutions/preview?status=CONFIRMED", headers=headers)
    assert sub_conf_resp.status_code == 200
    sub_conf = sub_conf_resp.json()
    print(f"Substitutions found for CONFIRMED: {sub_conf['records_count']}")
    assert sub_conf['records_count'] == 1
    assert sub_conf['records'][0]['status'] == "CONFIRMED"
    print("Substitution Status filter PASSED!")

    print("\n=== Test 7: Testing Faculty Substitution filter by Status (CANCELLED) ===")
    sub_canc_resp = requests.get(f"{API_URL}/api/v1/hod/reports/substitutions/preview?status=CANCELLED", headers=headers)
    assert sub_canc_resp.status_code == 200
    sub_canc = sub_canc_resp.json()
    print(f"Substitutions found for CANCELLED: {sub_canc['records_count']}")
    assert sub_canc['records_count'] == 3
    for r in sub_canc['records']:
        assert r['status'] == "CANCELLED"
    print("Substitution CANCELLED filter PASSED!")

    print("\n=== ALL FILTERING AND PREVIEW ASSERTIONS PASSED! ===")

if __name__ == "__main__":
    test_live_filtering()

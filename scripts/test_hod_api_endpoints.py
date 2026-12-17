import requests

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    # 1. Login as HOD mathu
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Login successful! Token acquired.")

    # 2. Filter options
    f_resp = requests.get(f"{BASE_URL}/api/v1/hod/reports/filter-options", headers=headers)
    assert f_resp.status_code == 200, f"filter-options failed: {f_resp.text}"
    f_data = f_resp.json()
    print(f"Filter options: {len(f_data['classes'])} classes, {len(f_data['subjects'])} subjects, {len(f_data['faculty'])} faculty, {len(f_data['years'])} years")

    # 3. Filter options with class_id=4
    f_c4 = requests.get(f"{BASE_URL}/api/v1/hod/reports/filter-options?class_id=4", headers=headers)
    assert f_c4.status_code == 200
    print(f"Filter options for Class 4: {len(f_c4.json()['subjects'])} subjects")

    # 4. Attendance Preview
    att_p = requests.get(f"{BASE_URL}/api/v1/hod/reports/attendance/preview?from_date=2026-10-24&to_date=2026-10-24", headers=headers)
    assert att_p.status_code == 200, f"attendance preview failed: {att_p.text}"
    att_json = att_p.json()
    print(f"Attendance preview: {att_json['records_count']} records, rate {att_json['attendance_rate']}%, {len(att_json['class_summaries'])} class summaries")

    # 5. Substitution Preview
    sub_p = requests.get(f"{BASE_URL}/api/v1/hod/reports/substitutions/preview", headers=headers)
    assert sub_p.status_code == 200, f"substitution preview failed: {sub_p.text}"
    sub_json = sub_p.json()
    print(f"Substitution preview: {sub_json['records_count']} records")

    # 6. Attendance Excel
    att_x = requests.get(f"{BASE_URL}/api/v1/hod/reports/attendance/excel?from_date=2026-10-24&to_date=2026-10-24", headers=headers)
    assert att_x.status_code == 200, f"attendance excel failed: {att_x.status_code}"
    print(f"Attendance Excel downloaded: {len(att_x.content)} bytes")

    # 7. Attendance PDF
    att_pdf = requests.get(f"{BASE_URL}/api/v1/hod/reports/attendance/pdf?from_date=2026-10-24&to_date=2026-10-24", headers=headers)
    assert att_pdf.status_code == 200, f"attendance pdf failed: {att_pdf.status_code}"
    print(f"Attendance PDF downloaded: {len(att_pdf.content)} bytes")

    # 8. Substitutions Excel
    sub_x = requests.get(f"{BASE_URL}/api/v1/hod/reports/substitutions/excel", headers=headers)
    assert sub_x.status_code == 200, f"substitutions excel failed: {sub_x.status_code}"
    print(f"Substitutions Excel downloaded: {len(sub_x.content)} bytes")

    # 9. Substitutions PDF
    sub_pdf = requests.get(f"{BASE_URL}/api/v1/hod/reports/substitutions/pdf", headers=headers)
    assert sub_pdf.status_code == 200, f"substitutions pdf failed: {sub_pdf.status_code}"
    print(f"Substitutions PDF downloaded: {len(sub_pdf.content)} bytes")

    print("\nALL BACKEND API TESTS COMPLETED AND VERIFIED!")

if __name__ == "__main__":
    test_api()

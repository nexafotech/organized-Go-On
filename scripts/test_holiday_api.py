import requests
import json

BASE_URL = "http://127.0.0.1:8000/api/v1"

def login(username, password):
    r = requests.post(f"{BASE_URL}/auth/login", json={"username_or_email": username, "password": password})
    assert r.status_code == 200, f"Login failed for {username}: {r.text}"
    return r.json()["access_token"]

print("=== STEP 1: AUTHENTICATION ===")
admin_token = login("admin", "AdminPass123!")
principal_token = login("principal", "12345678")
hod_token = login("mathu", "12345678")
fac_token = login("fac01", "FacultyPass123!")
stud_token = login("721025149001", "StudentPass123!")
print("Tokens obtained successfully.")

admin_headers = {"Authorization": f"Bearer {admin_token}"}
principal_headers = {"Authorization": f"Bearer {principal_token}"}
hod_headers = {"Authorization": f"Bearer {hod_token}"}
fac_headers = {"Authorization": f"Bearer {fac_token}"}
stud_headers = {"Authorization": f"Bearer {stud_token}"}

print("\n=== STEP 2: SUPER ADMIN CREATION & CONFLICT TESTS ===")
# 1. Create full-day institution holiday
r = requests.post(f"{BASE_URL}/holidays", headers=admin_headers, json={
    "title": "National Festival Holiday",
    "description": "Annual institution-wide celebration day.",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-05",
    "end_date": "2026-11-05",
    "scope": "INSTITUTION",
})
print("Create full-day institution holiday:", r.status_code, r.json())
assert r.status_code == 201
h1_id = r.json()["id"]

# 2. Conflict check: try to create overlapping holiday on same date
r_dup = requests.post(f"{BASE_URL}/holidays", headers=admin_headers, json={
    "title": "Duplicate Festival Entry",
    "description": "Accidental duplicate submission",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-05",
    "end_date": "2026-11-05",
    "scope": "INSTITUTION",
})
print("Duplicate conflict test (409 expected):", r_dup.status_code, r_dup.json())
assert r_dup.status_code == 409

# 3. Create half-day holiday
r_half = requests.post(f"{BASE_URL}/holidays", headers=admin_headers, json={
    "title": "Campus Maintenance Half-Day",
    "description": "Morning power shutdown for campus grid maintenance.",
    "holiday_type": "HALF_DAY",
    "half_day_period": "MORNING",
    "start_date": "2026-11-06",
    "end_date": "2026-11-06",
    "scope": "INSTITUTION",
})
print("Create half-day morning holiday:", r_half.status_code, r_half.json())
assert r_half.status_code == 201

# 4. Create department holiday for an arbitrary department (Mechanical Engineering)
r_mech = requests.post(f"{BASE_URL}/holidays", headers=admin_headers, json={
    "title": "Mechanical Symposium Prep",
    "description": "Preparations for national mechanical symposium.",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-08",
    "end_date": "2026-11-08",
    "scope": "DEPARTMENT",
    "department": "Mechanical Engineering",
})
print("Super Admin create Mech Dept holiday:", r_mech.status_code, r_mech.json())
assert r_mech.status_code == 201
h_mech_id = r_mech.json()["id"]

print("\n=== STEP 3: HOD ROLE PERMISSION ENFORCEMENT TESTS ===")
# 1. HOD attempts to create INSTITUTION holiday -> must fail 403
r_hod_inst = requests.post(f"{BASE_URL}/holidays", headers=hod_headers, json={
    "title": "Unauthorized Institution Holiday by HOD",
    "description": "Should be rejected.",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-15",
    "end_date": "2026-11-15",
    "scope": "INSTITUTION",
})
print("HOD create Institution holiday (403 expected):", r_hod_inst.status_code, r_hod_inst.json())
assert r_hod_inst.status_code == 403

# 2. HOD attempts to create holiday for another department (Mechanical Engineering) -> must fail 403
r_hod_other = requests.post(f"{BASE_URL}/holidays", headers=hod_headers, json={
    "title": "Unauthorized Mech Holiday by CSE HOD",
    "description": "Should be rejected.",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-15",
    "end_date": "2026-11-15",
    "scope": "DEPARTMENT",
    "department": "Mechanical Engineering",
})
print("HOD create other department holiday (403 expected):", r_hod_other.status_code, r_hod_other.json())
assert r_hod_other.status_code == 403

# 3. HOD creates holiday for OWN department (CSE Cyber Security) -> must succeed 201
r_hod_own = requests.post(f"{BASE_URL}/holidays", headers=hod_headers, json={
    "title": "Cyber Security Hackathon Rest Day",
    "description": "Post 48-hour CTF competition recuperation day.",
    "holiday_type": "FULL_DAY",
    "start_date": "2026-11-18",
    "end_date": "2026-11-18",
    "scope": "DEPARTMENT",
    "department": "CSE Cyber Security",
})
print("HOD create own department holiday (201 expected):", r_hod_own.status_code, r_hod_own.json())
assert r_hod_own.status_code == 201
h_hod_id = r_hod_own.json()["id"]

# 4. HOD attempts to cancel Mechanical Engineering holiday -> must fail 403
r_hod_cancel_mech = requests.post(f"{BASE_URL}/holidays/{h_mech_id}/cancel", headers=hod_headers, json={
    "cancellation_reason": "Malicious cancellation attempt"
})
print("HOD cancel other department holiday (403 expected):", r_hod_cancel_mech.status_code, r_hod_cancel_mech.json())
assert r_hod_cancel_mech.status_code == 403

print("\n=== STEP 4: SHARED HOLIDAY VISIBILITY TESTS ===")
# 1. Super Admin lists holidays:
r_admin_list = requests.get(f"{BASE_URL}/holidays", headers=admin_headers)
admin_titles = [h["title"] for h in r_admin_list.json()]
print("Super Admin sees all:", len(admin_titles), "holidays")
assert "National Festival Holiday" in admin_titles
assert "Mechanical Symposium Prep" in admin_titles
assert "Cyber Security Hackathon Rest Day" in admin_titles

# 2. HOD lists holidays:
r_hod_list = requests.get(f"{BASE_URL}/holidays", headers=hod_headers)
hod_titles = [h["title"] for h in r_hod_list.json()]
print("HOD sees:", len(hod_titles), "holidays")
assert "National Festival Holiday" in hod_titles
assert "Cyber Security Hackathon Rest Day" in hod_titles
assert "Mechanical Symposium Prep" not in hod_titles, "HOD leaked Mechanical Engineering holiday!"
print("[OK] HOD department isolation strictly verified (Mechanical Engineering not visible to CSE HOD).")

print("\n=== STEP 5: STUDENT CALENDAR INTEGRATION TESTS ===")
r_cal = requests.get(f"{BASE_URL}/holidays/student-calendar?year=2026&month=11", headers=stud_headers)
print("Student calendar holidays status:", r_cal.status_code)
cal_data = r_cal.json()["holidays"]
print("Student calendar holiday dates in Nov 2026:", list(cal_data.keys()))
assert "2026-11-05" in cal_data
assert "2026-11-06" in cal_data
assert "2026-11-18" in cal_data  # CSE Cyber Security holiday
assert "2026-11-08" not in cal_data  # Mech holiday must not be visible to CSE student!
print("Nov 5 explanation:", cal_data["2026-11-05"]["explanation"])
print("Nov 6 explanation:", cal_data["2026-11-06"]["explanation"])
print("Nov 18 explanation:", cal_data["2026-11-18"]["explanation"])
print("[OK] All holiday API tests passed with 100% assertions satisfied!")

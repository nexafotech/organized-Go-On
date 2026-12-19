import requests
import json

API_URL = "http://127.0.0.1:8000"

# Log in as admin
res = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "admin", "password": "AdminPass123!"})
admin_token = res.json()["access_token"]
headers = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}

# Define the 4 target October holidays
holidays_to_create = [
    {
        "title": "Founders Day Celebration",
        "description": "Annual institution founders day commemoration.",
        "holiday_type": "FULL_DAY",
        "start_date": "2026-10-28",
        "end_date": "2026-10-28",
        "scope": "INSTITUTION",
        "department": None,
        "half_day_period": None
    },
    {
        "title": "Cyber Tech Day",
        "description": "CSE Cyber Security annual technology symposium.",
        "holiday_type": "FULL_DAY",
        "start_date": "2026-10-29",
        "end_date": "2026-10-29",
        "scope": "DEPARTMENT",
        "department": "CSE Cyber Security",
        "half_day_period": None
    },
    {
        "title": "Campus Deep Cleaning",
        "description": "Campus grid maintenance and deep sanitization.",
        "holiday_type": "HALF_DAY",
        "start_date": "2026-10-30",
        "end_date": "2026-10-30",
        "scope": "INSTITUTION",
        "department": None,
        "half_day_period": "MORNING"
    },
    {
        "title": "CSE Department Hackathon",
        "description": "Department internal capture-the-flag hackathon.",
        "holiday_type": "FULL_DAY",
        "start_date": "2026-10-31",
        "end_date": "2026-10-31",
        "scope": "DEPARTMENT",
        "department": "CSE Cyber Security",
        "half_day_period": None
    }
]

print("Checking and creating October holidays...")
for h in holidays_to_create:
    chk = requests.get(f"{API_URL}/api/v1/holidays/check-conflict", params={
        "start_date": h["start_date"],
        "end_date": h["end_date"],
        "scope": h["scope"],
        "department": h["department"],
        "holiday_type": h["holiday_type"],
        "half_day_period": h["half_day_period"]
    }, headers=headers).json()
    
    if chk.get("has_conflict"):
        print(f"Skipping {h['title']} (Conflict: {chk.get('message')})")
    else:
        create_res = requests.post(f"{API_URL}/api/v1/holidays", json=h, headers=headers)
        if create_res.status_code == 201:
            print(f"[OK] Created {h['title']} (ID: {create_res.json()['id']})")
        else:
            print(f"[FAIL] {h['title']}: {create_res.status_code} {create_res.text}")

# List all holidays currently in system
all_hols = requests.get(f"{API_URL}/api/v1/holidays", headers=headers).json()
print("\nAll holidays in system:")
for h in all_hols:
    print(f" - [{h['id']}] {h['title']}: {h['start_date']} ({h['scope']}) [{h['status']}]")

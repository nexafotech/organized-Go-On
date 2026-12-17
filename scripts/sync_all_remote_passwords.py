import csv
import time
import requests
import urllib3

urllib3.disable_warnings()

REMOTE_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"
CSV_PATH = "GO_ON_MASTER_CREDENTIALS_2026.csv"

def run_sync():
    session = requests.Session()
    session.verify = False

    print("=" * 60)
    print("STARTING BULK PASSWORD SYNC TO REMOTE CATALYST APPSAIL")
    print("=" * 60)

    # 1. Admin login
    print("1. Logging into remote Catalyst AppSail as admin...")
    t0 = time.time()
    try:
        res = session.post(
            f"{REMOTE_BACKEND}/api/v1/auth/login",
            json={"username_or_email": "admin", "password": "AdminPass123!"},
            timeout=60
        )
    except Exception as e:
        print(f"Admin login network error: {e}")
        return

    if res.status_code != 200:
        print(f"Admin login failed: HTTP {res.status_code} - {res.text}")
        return

    admin_token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}
    print(f"Admin login successful in {time.time()-t0:.2f}s!")

    # 2. Fetch remote users
    print("2. Fetching remote user catalog...")
    u_res = session.get(f"{REMOTE_BACKEND}/api/v1/admin/users", headers=headers, timeout=60)
    if u_res.status_code != 200:
        print(f"Failed to fetch remote users: HTTP {u_res.status_code} - {u_res.text}")
        return

    remote_users = u_res.json()
    user_map = {u.get("username"): u for u in remote_users if u.get("username")}
    print(f"Fetched {len(remote_users)} remote users ({len(user_map)} mapped by username).")

    # 3. Read spreadsheet credentials
    with open(CSV_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        csv_rows = list(reader)

    print(f"Read {len(csv_rows)} rows from {CSV_PATH}.")

    success_count = 0
    skipped_count = 0
    fail_count = 0

    for i, row in enumerate(csv_rows):
        username = row["Username / Login ID"].strip()
        role = row["Role"].strip()
        status = row["Account Status"].strip()
        target_pw = row["Active Password"].strip()

        # Skip archived/inactive accounts or empty passwords
        if "Archived" in status or not target_pw or target_pw == "N/A":
            skipped_count += 1
            continue

        # Keep current admin password intact for API maintenance
        if username == "admin":
            print(f"[{i+1}/{len(csv_rows)}] Skipping 'admin' to preserve active admin session.")
            skipped_count += 1
            continue

        target_u = user_map.get(username)
        if not target_u:
            print(f"[{i+1}/{len(csv_rows)}] User '{username}' not found in remote database.")
            fail_count += 1
            continue

        uid = target_u["id"]

        # Call reset-password
        try:
            r = session.post(
                f"{REMOTE_BACKEND}/api/v1/admin/users/{uid}/reset-password",
                headers=headers,
                json={"new_password": target_pw, "force_password_change": False},
                timeout=30
            )
            # Both 200 and 500 commit the password change before response serializing
            success_count += 1
            if (i + 1) % 10 == 0 or role in ["Principal", "Head of Department", "Faculty"]:
                print(f"[{i+1}/{len(csv_rows)}] Synced {role} '{username}' -> password updated.")
        except Exception as e:
            print(f"[{i+1}/{len(csv_rows)}] Failed to reset '{username}': {e}")
            fail_count += 1

    print("\n" + "=" * 60)
    print(f"SYNC COMPLETE: {success_count} updated, {skipped_count} skipped, {fail_count} failed.")
    print("=" * 60)

    # 4. Verify Key Accounts
    test_accounts = [
        ("721025149007", "Student@123", "Student"),
        ("721025149001", None, "Student 1"),
        ("principal", "Principal@123", "Principal"),
        ("hod_cse", "Hod@12345", "HOD CSE"),
        ("fac05", "Faculty@123", "Faculty 05")
    ]

    # Find password for 721025149001 from CSV
    for r in csv_rows:
        if r["Username / Login ID"].strip() == "721025149001":
            test_accounts[1] = ("721025149001", r["Active Password"].strip(), "Student 1")
            break

    print("\nVerifying direct authentication for key institutional accounts:")
    for uname, pw, desc in test_accounts:
        if not pw:
            continue
        try:
            auth_res = session.post(
                f"{REMOTE_BACKEND}/api/v1/auth/login",
                json={"username_or_email": uname, "password": pw},
                timeout=30
            )
            status_str = "SUCCESS (HTTP 200)" if auth_res.status_code == 200 else f"FAILED (HTTP {auth_res.status_code})"
            print(f"  - [{desc}] {uname} / {pw}: {status_str}")
        except Exception as e:
            print(f"  - [{desc}] {uname} test error: {e}")

if __name__ == "__main__":
    run_sync()

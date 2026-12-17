import requests
import urllib3
import time
import json

urllib3.disable_warnings()

REMOTE_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"

def run():
    session = requests.Session()
    session.verify = False

    print("1. Logging into remote Catalyst AppSail as admin...")
    t0 = time.time()
    res = session.post(
        f"{REMOTE_BACKEND}/api/v1/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"},
        timeout=60
    )
    print(f"Admin login status: {res.status_code} in {time.time()-t0:.2f}s")
    if res.status_code != 200:
        print("Admin login failed:", res.text)
        return

    admin_token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Fetch all users from remote backend
    print("2. Fetching remote users list...")
    u_res = session.get(f"{REMOTE_BACKEND}/api/v1/admin/users", headers=headers, timeout=60)
    print(f"Users fetch status: {u_res.status_code}")
    if u_res.status_code != 200:
        print("Failed to fetch users:", u_res.text)
        return

    remote_users = u_res.json()
    print(f"Found {len(remote_users)} users on remote server.")

    # 3. Find 721025149007
    target_user = None
    for u in remote_users:
        if u.get("username") == "721025149007" or u.get("login_identifier") == "721025149007":
            target_user = u
            break

    if target_user:
        uid = target_user["id"]
        print(f"Target student found: ID={uid}, username={target_user.get('username')}")
        
        # Reset password to 'Student@123'
        print("Resetting password on remote server to 'Student@123'...")
        r_res = session.post(
            f"{REMOTE_BACKEND}/api/v1/admin/users/{uid}/reset-password",
            headers=headers,
            json={"new_password": "Student@123", "force_password_change": False},
            timeout=60
        )
        print("Reset response:", r_res.status_code, r_res.text)

        # Also reset failed login attempts if locked
        # Verify student login directly on remote server
        print("\n4. Testing student login with 'Student@123' on remote Catalyst backend...")
        s_res = session.post(
            f"{REMOTE_BACKEND}/api/v1/auth/login",
            json={"username_or_email": "721025149007", "password": "Student@123"},
            timeout=60
        )
        print(f"Student login result: HTTP {s_res.status_code}")
        if s_res.status_code == 200:
            print("SUCCESS! Student login succeeded on Catalyst backend!")
            print("Token payload:", s_res.json().get("user"))
        else:
            print("Student login failed:", s_res.text)
    else:
        print("Student 721025149007 not found in remote users list!")

if __name__ == "__main__":
    run()

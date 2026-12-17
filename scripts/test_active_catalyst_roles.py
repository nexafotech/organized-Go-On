import requests
import urllib3

urllib3.disable_warnings()

REMOTE_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"

test_pairs = [
    ("admin", "AdminPass123!"),
    ("721025149007", "Student@123"),
    ("principal", "PrincipalPass123!"),
    ("principal", "Principal@123"),
    ("hod_cse", "HodPass123!"),
    ("hod_cse", "Hod@12345"),
    ("fac05", "FacultyPass123!"),
    ("fac05", "Faculty@123"),
    ("721025149002", "PermStudentPass123!"),
    ("721025149002", "StudentPass123!"),
]

def main():
    s = requests.Session()
    s.verify = False

    print("=" * 60)
    print("TESTING ACTIVE CREDENTIALS ON REMOTE CATALYST BACKEND")
    print("=" * 60)

    for username, pw in test_pairs:
        try:
            res = s.post(
                f"{REMOTE_BACKEND}/api/v1/auth/login",
                json={"username_or_email": username, "password": pw},
                timeout=25
            )
            print(f"{username:<16} | {pw:<22} -> HTTP {res.status_code}")
        except Exception as e:
            print(f"{username:<16} | {pw:<22} -> ERROR: {e}")

if __name__ == "__main__":
    main()

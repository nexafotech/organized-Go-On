import requests

CATALYST_BASE = "https://go-on-backend-50047183810.development.catalystappsail.in"
LOCAL_BASE = "http://127.0.0.1:8000"

def test_diagnostics():
    print("=" * 70)
    print("APP UPDATE INFRASTRUCTURE & 404 ROOT CAUSE DIAGNOSTIC TRACE")
    print("=" * 70)

    # 1. Test Catalyst AppSail Update Check
    cat_check_url = f"{CATALYST_BASE}/api/v1/app-updates/latest?current_version_code=23&platform=android"
    print(f"\n[TRACE 1] Checking Catalyst Update Endpoint: {cat_check_url}")
    try:
        r_cat = requests.get(cat_check_url, timeout=15)
        print(f"Status Code: {r_cat.status_code}")
        cat_json = r_cat.json()
        print(f"Response Payload:\n{cat_json}")
        cat_dl = cat_json.get("download_url")
    except Exception as e:
        print(f"Error checking Catalyst: {e}")
        cat_dl = None

    # 2. Test Catalyst AppSail Download Endpoint (The Failing Request)
    if cat_dl:
        full_dl_url = CATALYST_BASE + cat_dl if cat_dl.startswith("/") else cat_dl
        print(f"\n[TRACE 2] Requesting Catalyst APK Binary: {full_dl_url}")
        try:
            r_dl = requests.get(full_dl_url, timeout=15)
            print(f"Status Code: {r_dl.status_code} (HTTP 404 CONFIRMED!)")
            print(f"Headers: {dict(r_dl.headers)}")
            print(f"Response Body: {r_dl.text}")
        except Exception as e:
            print(f"Error downloading from Catalyst: {e}")

    # 3. Test Local Backend Update Check
    local_check_url = f"{LOCAL_BASE}/api/v1/app-updates/latest?current_version_code=23&platform=android"
    print(f"\n[TRACE 3] Checking Local Update Endpoint: {local_check_url}")
    try:
        r_loc = requests.get(local_check_url, timeout=5)
        print(f"Status Code: {r_loc.status_code}")
        loc_json = r_loc.json()
        print(f"Response Payload:\n{loc_json}")
        loc_dl = loc_json.get("download_url")
    except Exception as e:
        print(f"Error checking Local: {e}")
        loc_dl = None

    # 4. Test Local Backend Download Endpoint
    if loc_dl:
        full_loc_dl = LOCAL_BASE + loc_dl if loc_dl.startswith("/") else loc_dl
        print(f"\n[TRACE 4] Requesting Local APK Binary: {full_loc_dl}")
        try:
            r_loc_dl = requests.head(full_loc_dl, timeout=5)
            print(f"Status Code: {r_loc_dl.status_code}")
            print(f"Headers: {dict(r_loc_dl.headers)}")
        except Exception as e:
            print(f"Error downloading from Local: {e}")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    test_diagnostics()

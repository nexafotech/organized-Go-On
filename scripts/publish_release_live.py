import os
import requests
import json

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base_url = os.environ.get('GOON_DEV_API_URL', 'https://go-on-backend-50047625121.development.catalystappsail.in').rstrip('/')
apk_path = os.path.join(REPO_ROOT, 'release', 'go-On-latest.apk')

admin_username = os.environ.get('GOON_DEV_ADMIN_USERNAME', '').strip()
admin_password = os.environ.get('GOON_DEV_ADMIN_PASSWORD', '').strip()
if not admin_username or not admin_password:
    raise SystemExit(
        'ERROR: GOON_DEV_ADMIN_USERNAME and GOON_DEV_ADMIN_PASSWORD environment variables must be set.'
    )

print(f"1. Authenticating as Admin...")
res = requests.post(f'{base_url}/api/v1/auth/login', json={'username': admin_username, 'password': admin_password}, timeout=30)
if res.status_code != 200:
    print("Admin login failed:", res.status_code, res.text)
    exit(1)
token = res.json().get('access_token')
headers = {'Authorization': f'Bearer {token}'}
print("Admin authenticated successfully.")

print(f"\n2. Uploading APK to backend ({os.path.getsize(apk_path) / (1024*1024):.2f} MB)...")
with open(apk_path, 'rb') as f:
    files = {'file': ('go-On-v2.2.15-code35.apk', f, 'application/vnd.android.package-archive')}
    up_res = requests.post(f'{base_url}/api/v1/admin/app-updates/upload', headers=headers, files=files, timeout=300)

print("Upload HTTP Status:", up_res.status_code)
if up_res.status_code != 200:
    print("Upload failed:", up_res.text)
    exit(1)

up_data = up_res.json()
print("Upload Response:", json.dumps(up_data, indent=2))
stage_id = up_data.get('stage_id')

print(f"\n3. Publishing release with stage_id={stage_id}...")
pub_payload = {
    'stage_id': stage_id,
    'release_notes': 'Official Production Release v2.2.15 (Build 35): Migrated to new Zoho Catalyst infrastructure with complete end-to-end multi-role attendance, timetable sync, and web/mobile notifications.',
    'is_mandatory': False,
    'min_supported_version_code': 28,
    'send_notifications': True,
    'platform': 'android'
}

pub_res = requests.post(f'{base_url}/api/v1/admin/app-updates/publish', headers=headers, json=pub_payload, timeout=60)
print("Publish HTTP Status:", pub_res.status_code)
print("Publish Response:", json.dumps(pub_res.json(), indent=2))

print("\n4. Verifying latest update availability...")
latest_res = requests.get(f'{base_url}/api/v1/app-updates/latest?current_version_code=34')
print("Latest Check HTTP Status:", latest_res.status_code)
print("Latest Check Data:", json.dumps(latest_res.json(), indent=2))

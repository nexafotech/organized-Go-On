import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

backend_url = 'https://go-on-backend-50047183810.development.catalystappsail.in'
client_url = 'https://go-on-60091639007.development.catalystserverless.in'

print('=== 1. AppSail Health Check ===')
req = urllib.request.Request(f'{backend_url}/health')
with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
    body = resp.read().decode()
    print(f'Status: {resp.status}, Body: {body}')
    assert resp.status == 200, "Health check failed"

print('\n=== 2. App Updates API Check ===')
req = urllib.request.Request(f'{backend_url}/api/v1/app-updates/latest?current_version_code=1')
with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
    data = json.loads(resp.read().decode())
    print(f"Status: {resp.status}, Latest Version: {data.get('latest_version')}, Version Code: {data.get('latest_version_code')}")
    assert resp.status == 200, "App updates check failed"

print('\n=== 3. Auth Login Endpoint Test ===')
login_payload = json.dumps({'username': 'test_student_nonexistent', 'password': 'wrong_password'}).encode('utf-8')
req = urllib.request.Request(
    f'{backend_url}/api/v1/auth/login',
    data=login_payload,
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
        print(f'Unexpected 200: {resp.read().decode()}')
except urllib.error.HTTPError as e:
    err_body = e.read().decode()
    print(f'Status: {e.code}, Detail: {err_body}')
    # FastAPI returns 401 Unauthorized for invalid credentials
    assert e.code == 401, f"Expected 401 Unauthorized, got {e.code}"

print('\n=== 4. Web Client Hosting Root Redirect Check ===')
class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = urllib.request.build_opener(NoRedirectHandler)
req = urllib.request.Request(f'{client_url}/')
try:
    resp = opener.open(req)
    print(f'Status: {resp.status}')
except urllib.error.HTTPError as e:
    loc = e.headers.get('Location')
    print(f'Root Status: {e.code}, Redirect Location: {loc}')
    assert e.code in (301, 302) and loc == '/app/', "Root redirect to /app/ failed"

print('\n=== 5. Web Client Hosting /app/ Index Check ===')
req = urllib.request.Request(f'{client_url}/app/')
with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
    html = resp.read().decode()
    has_base = '<base href="/app/">' in html
    has_bootstrap = 'flutter_bootstrap.js' in html
    print(f'Status: {resp.status}, HTML Bytes: {len(html)}, <base href="/app/">: {has_base}, Bootstrap Tag: {has_bootstrap}')
    assert resp.status == 200 and has_base and has_bootstrap, "Web client index check failed"

print('\n=== 6. Web Client Bootstrap Script Check ===')
req = urllib.request.Request(f'{client_url}/app/flutter_bootstrap.js?v=2.0.4')
with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
    js_content = resp.read().decode()
    print(f'Status: {resp.status}, JS Bytes: {len(js_content)}, Contains flutter.loader: {"_flutter.loader" in js_content}')
    assert resp.status == 200 and len(js_content) > 1000, "Bootstrap script fetch failed"

print('\n========================================')
print('ALL 6 COMPREHENSIVE END-TO-END CHECKS PASSED!')
print('========================================')

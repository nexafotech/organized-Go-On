import socket
import ssl
import requests
import time
import json

base_url = 'https://goonapi.catalystappsail.in'
host = 'goonapi.catalystappsail.in'

print("=== 1. DNS RESOLUTION & HTTPS CERTIFICATE ===")
try:
    ip = socket.gethostbyname(host)
    print(f"DNS Resolution: {host} -> {ip} (PASS)")
except Exception as e:
    print(f"DNS Resolution FAIL: {e}")

try:
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=5) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ssock:
            cert = ssock.getpeercert()
            issuer = dict(x[0] for x in cert.get('issuer', []))
            print(f"HTTPS Certificate: Valid, Issuer: {issuer.get('organizationName')} (PASS)")
except Exception as e:
    print(f"HTTPS Certificate FAIL: {e}")

print("\n=== 2. HEALTH ENDPOINT ===")
s = requests.Session()
s.headers.update({'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json'})
try:
    r = s.get(f"{base_url}/health", timeout=15)
    print(f"Status Code: {r.status_code}")
    print(f"Payload: {r.text}")
except Exception as e:
    print(f"Health check FAIL: {e}")

print("\n=== 3. AUTHENTICATION & ROLE TEST ON PRODUCTION ===")
# Test login on production container
accounts_to_test = [
    ("admin", "Admin@123", "Super Admin"),
    ("admin", "REMOVED_ROTATED_SECRET", "Super Admin (New)"),
    ("principal", "Principal@123", "Principal"),
    ("hod_cse", "Hod@12345", "HOD CSE"),
    ("fac05", "Faculty@123", "Faculty fac05"),
    ("721025149007", "Student@123", "Student")
]

for uname, pw, label in accounts_to_test:
    try:
        r = s.post(f"{base_url}/api/v1/auth/login", json={"username": uname, "password": pw}, timeout=15)
        print(f"Login [{label}] ({uname}): HTTP {r.status_code} -> {r.text[:80]}")
    except Exception as e:
        print(f"Login [{label}] ({uname}): FAIL -> {e}")

print("\n=== 4. RUNTIME LOG / API ROUTES CHECK ===")
for path in ['/docs', '/openapi.json', '/api/v1/auth/login', '/api/v1/principal/dashboard']:
    try:
        r = s.get(f"{base_url}{path}", timeout=10)
        print(f"Route {path}: HTTP {r.status_code}")
    except Exception as e:
        print(f"Route {path}: FAIL -> {e}")

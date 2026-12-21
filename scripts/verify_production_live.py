import os
import socket
import ssl
import requests
import time
import json
from urllib.parse import urlparse

base_url = os.environ.get('GOON_PROD_API_URL', 'https://goonapi.catalystappsail.in').rstrip('/')
host = urlparse(base_url).netloc or 'goonapi.catalystappsail.in'

def _require_role_env(user_var, pass_var, label):
    u = os.environ.get(user_var, '').strip()
    p = os.environ.get(pass_var, '').strip()
    if not u or not p:
        raise SystemExit(f"ERROR: Set {user_var} and {pass_var} environment variables for {label}.")
    return (u, p, label)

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
# Credentials read strictly from environment variables (never hardcoded)
accounts_to_test = [
    _require_role_env("GOON_PROD_ADMIN_USERNAME", "GOON_PROD_ADMIN_PASSWORD", "Super Admin"),
    _require_role_env("GOON_PROD_PRINCIPAL_USERNAME", "GOON_PROD_PRINCIPAL_PASSWORD", "Principal"),
    _require_role_env("GOON_PROD_HOD_USERNAME", "GOON_PROD_HOD_PASSWORD", "HOD"),
    _require_role_env("GOON_PROD_FACULTY_USERNAME", "GOON_PROD_FACULTY_PASSWORD", "Faculty"),
    _require_role_env("GOON_PROD_STUDENT_USERNAME", "GOON_PROD_STUDENT_PASSWORD", "Student"),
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

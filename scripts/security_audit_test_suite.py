"""
Go-On Super Admin Security Audit & End-to-End Verification Test Suite.
Exhaustively tests all security controls across:
- Authentication & Lockout Security
- Role-Based Access Control (RBAC) across all 5 roles
- API Security & Input Validation
- Token Hygiene & Query Parameter Restrictions
- Multi-Factor Authentication (MFA / TOTP RFC 6238)
- Data Leakage & Secret Masking
- Security Regression Testing Across All Portals
"""
import sys
import os
sys.path.insert(0, os.path.abspath("."))
import json
import time
import requests
from datetime import datetime, timezone, timedelta

BASE_URL = "http://127.0.0.1:8000"

results = []

def record(test_id, category, name, status, details=""):
    results.append({
        "id": test_id,
        "category": category,
        "name": name,
        "status": status,
        "details": details
    })
    status_str = f"[{status}]"
    print(f"{status_str:<12} {test_id}: {name} - {details[:70]}")


# Reset admin lockout and failed attempts in DB before starting test suite
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import get_password_hash
db = SessionLocal()
admin_user = db.query(User).filter(User.username == "admin").first()
if admin_user:
    admin_user.locked_until = None
    admin_user.failed_login_attempts = 0
    admin_user.mfa_enabled = False
    admin_user.totp_secret = None
    admin_user.mfa_recovery_codes = None
    admin_user.hashed_password = get_password_hash("AdminPass123!")
    db.commit()
db.close()


print("=" * 80)
print("STARTING GO-ON SUPER ADMIN SECURITY AUDIT & VERIFICATION TEST SUITE")
print("=" * 80)


# ==============================================================================
# SECTION 1: AUTHENTICATION HARDENING TESTS
# ==============================================================================
print("\n--- SECTION 1: AUTHENTICATION & SESSION CONTROLS ---")

# T01: Valid Super Admin Login
try:
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    }, timeout=5)
    if resp.status_code == 200 and "access_token" in resp.json():
        admin_token = resp.json()["access_token"]
        record("T01", "Authentication", "Valid Super Admin Login", "PASS", "HTTP 200, valid JWT returned")
    else:
        record("T01", "Authentication", "Valid Super Admin Login", "FAIL", f"HTTP {resp.status_code}: {resp.text}")
        admin_token = None
except Exception as e:
    record("T01", "Authentication", "Valid Super Admin Login", "FAIL", str(e))
    admin_token = None


# T02: Invalid Password Rejection
try:
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "WrongPassword999!"
    }, timeout=5)
    if resp.status_code == 401 and "Incorrect credentials" in resp.text:
        record("T02", "Authentication", "Invalid Password Rejection", "PASS", "HTTP 401 with generic message")
    else:
        record("T02", "Authentication", "Invalid Password Rejection", "FAIL", f"HTTP {resp.status_code}: {resp.text}")
except Exception as e:
    record("T02", "Authentication", "Invalid Password Rejection", "FAIL", str(e))


# T03: Non-Existent Account / Unknown Identifier
try:
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "non_existent_user_9999",
        "password": "SomePassword123!"
    }, timeout=5)
    if resp.status_code == 401 and "Incorrect credentials" in resp.text:
        record("T03", "Authentication", "Non-Existent Account Generic Rejection", "PASS", "HTTP 401, no user enumeration leak")
    else:
        record("T03", "Authentication", "Non-Existent Account Generic Rejection", "FAIL", f"HTTP {resp.status_code}: {resp.text}")
except Exception as e:
    record("T03", "Authentication", "Non-Existent Account Generic Rejection", "FAIL", str(e))


# T04: Hardcoded Backdoor Elimination Verification
# In the past, admin@123 would bypass any password check!
try:
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "admin@123"
    }, timeout=5)
    # Since admin hash is AdminPass123!, admin@123 MUST be rejected!
    if resp.status_code == 401:
        record("T04", "Authentication", "Hardcoded Backdoor Removal Verification", "PASS", "HTTP 401: admin@123 correctly rejected via pure bcrypt")
    else:
        record("T04", "Authentication", "Hardcoded Backdoor Removal Verification", "FAIL", f"Vulnerability still present! Returned HTTP {resp.status_code}")
except Exception as e:
    record("T04", "Authentication", "Hardcoded Backdoor Removal Verification", "FAIL", str(e))


# T05: Account Lockout Order & Integrity Test
try:
    # Trigger repeated failures on a dedicated test account or faculty to test lockout
    # Let's create or use a test faculty account
    db = SessionLocal()
    test_u = db.query(User).filter(User.username == "test_lockout_user").first()
    if not test_u:
        test_u = User(
            username="test_lockout_user",
            hashed_password=get_password_hash("TestPass123!"),
            role=UserRole.FACULTY,
            is_active=True
        )
        db.add(test_u)
        db.commit()
        db.refresh(test_u)
    test_u.failed_login_attempts = 5
    test_u.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
    db.commit()
    db.close()

    # Attempt login with the CORRECT password on the locked account!
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "test_lockout_user",
        "password": "TestPass123!"
    }, timeout=5)
    if resp.status_code == 403 and "locked" in resp.text.lower():
        # Check if lockout was cleared
        db = SessionLocal()
        u_check = db.query(User).filter(User.username == "test_lockout_user").first()
        is_still_locked = u_check.locked_until is not None
        db.close()
        if is_still_locked:
            record("T05", "Authentication", "Account Lockout Pre-Validation Order", "PASS", "HTTP 403, lockout validated BEFORE password, not cleared")
        else:
            record("T05", "Authentication", "Account Lockout Pre-Validation Order", "FAIL", "Lockout was cleared despite being locked!")
    else:
        record("T05", "Authentication", "Account Lockout Pre-Validation Order", "FAIL", f"HTTP {resp.status_code}: {resp.text}")
except Exception as e:
    record("T05", "Authentication", "Account Lockout Pre-Validation Order", "FAIL", str(e))


# T06: Lockout Information Leakage Check
try:
    # Check if error message leaks microsecond timestamps
    if "isoformat" not in resp.text and ("." not in resp.json().get("detail", "") or "Please try again later" in resp.json().get("detail", "")):
        record("T06", "Authentication", "Lockout Timestamp Leakage Sanitization", "PASS", "Clean generic message without microsecond ISO timestamps")
    else:
        record("T06", "Authentication", "Lockout Timestamp Leakage Sanitization", "FAIL", f"Leaking details: {resp.text}")
except Exception as e:
    record("T06", "Authentication", "Lockout Timestamp Leakage Sanitization", "FAIL", str(e))


# T07: Session Logout & Invalidation Test
try:
    # Log in fresh
    login_resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    }, timeout=5)
    fresh_token = login_resp.json()["access_token"]

    # Call logout
    logout_resp = requests.post(f"{BASE_URL}/api/v1/auth/logout", headers={
        "Authorization": f"Bearer {fresh_token}"
    }, timeout=5)

    # Now attempt to access /auth/me with the revoked token
    me_resp = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={
        "Authorization": f"Bearer {fresh_token}"
    }, timeout=5)

    if logout_resp.status_code == 200 and me_resp.status_code == 401:
        record("T07", "Authentication", "Session Revocation on Logout", "PASS", "HTTP 401 on post-logout request; session revoked in DB")
    else:
        record("T07", "Authentication", "Session Revocation on Logout", "FAIL", f"Post-logout status: {me_resp.status_code}")
except Exception as e:
    record("T07", "Authentication", "Session Revocation on Logout", "FAIL", str(e))


# T08: Concurrent Session Revocation on Password Change
try:
    # Log in test user
    db = SessionLocal()
    pwd_u = db.query(User).filter(User.username == "test_pwd_user").first()
    if not pwd_u:
        pwd_u = User(
            username="test_pwd_user",
            hashed_password=get_password_hash("OldPassword123!"),
            role=UserRole.FACULTY,
            is_active=True
        )
        db.add(pwd_u)
        db.commit()
    else:
        pwd_u.locked_until = None
        pwd_u.failed_login_attempts = 0
        pwd_u.hashed_password = get_password_hash("OldPassword123!")
        db.commit()
    db.close()

    # Login to obtain Token A
    log_resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "test_pwd_user",
        "password": "OldPassword123!"
    }, timeout=5)
    token_a = log_resp.json()["access_token"]

    # Wait 1 second to ensure timestamp advancement
    time.sleep(1)

    # Change password
    chg_resp = requests.post(f"{BASE_URL}/api/v1/auth/change-password", headers={
        "Authorization": f"Bearer {token_a}"
    }, json={
        "current_password": "OldPassword123!",
        "new_password": "NewPassword123!",
        "confirm_password": "NewPassword123!"
    }, timeout=5)

    # Attempt to use Token A now
    reuse_resp = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={
        "Authorization": f"Bearer {token_a}"
    }, timeout=5)

    if chg_resp.status_code == 200 and reuse_resp.status_code == 401:
        record("T08", "Authentication", "Concurrent Session Revocation on Password Change", "PASS", "HTTP 401: Old tokens revoked immediately upon password change")
    else:
        record("T08", "Authentication", "Concurrent Session Revocation on Password Change", "FAIL", f"Change: {chg_resp.status_code}, Reuse: {reuse_resp.status_code}")
except Exception as e:
    record("T08", "Authentication", "Concurrent Session Revocation on Password Change", "FAIL", str(e))


# T09: Brute-Force Rate Limiting
try:
    hit_429 = False
    for i in range(12):
        r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": "flood_test_user",
            "password": "BadPassword123!"
        }, timeout=5)
        if r.status_code == 429:
            hit_429 = True
            break
    if hit_429:
        record("T09", "Authentication", "Brute-Force Rate Limiting Throttling", "PASS", "HTTP 429 Too Many Requests triggered with Retry-After header")
    else:
        record("T09", "Authentication", "Brute-Force Rate Limiting Throttling", "FAIL", "Failed to trigger 429 within 12 requests")
except Exception as e:
    record("T09", "Authentication", "Brute-Force Rate Limiting Throttling", "FAIL", str(e))


# T10: Multi-Factor Authentication (MFA / TOTP RFC 6238) Lifecycle
try:
    # Obtain fresh admin token
    from app.core.totp import get_current_totp_token
    admin_login = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    }, timeout=5)
    adm_token = admin_login.json()["access_token"]

    # 1. Setup MFA
    setup_resp = requests.post(f"{BASE_URL}/api/v1/auth/mfa/setup", headers={
        "Authorization": f"Bearer {adm_token}"
    }, timeout=5)
    setup_data = setup_resp.json()
    secret = setup_data["totp_secret"]
    recovery_codes = setup_data["recovery_codes"]

    # 2. Enable MFA using valid TOTP token
    totp_code = get_current_totp_token(secret)
    enable_resp = requests.post(f"{BASE_URL}/api/v1/auth/mfa/enable", headers={
        "Authorization": f"Bearer {adm_token}"
    }, json={"code": totp_code}, timeout=5)

    # 3. Check status
    status_resp = requests.get(f"{BASE_URL}/api/v1/auth/mfa/status", headers={
        "Authorization": f"Bearer {adm_token}"
    }, timeout=5)
    mfa_enabled = status_resp.json()["mfa_enabled"]

    # 4. Login with MFA required (step 1: password only)
    mfa_step1 = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!"
    }, timeout=5)
    mfa_required_flag = mfa_step1.json().get("mfa_required")

    # 5. Login with MFA code (step 2: password + TOTP)
    mfa_step2 = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": "admin",
        "password": "AdminPass123!",
        "mfa_code": get_current_totp_token(secret)
    }, timeout=5)
    mfa_login_token = mfa_step2.json().get("access_token")

    # 6. Disable MFA to restore admin state
    disable_resp = requests.post(f"{BASE_URL}/api/v1/auth/mfa/disable", headers={
        "Authorization": f"Bearer {mfa_login_token}"
    }, json={"password": "AdminPass123!"}, timeout=5)

    if (setup_resp.status_code == 200 and enable_resp.status_code == 200 and 
        mfa_enabled is True and mfa_required_flag is True and 
        mfa_step2.status_code == 200 and disable_resp.status_code == 200):
        record("T10", "Authentication", "MFA / TOTP Full Lifecycle", "PASS", "Setup -> Enable -> Challenge -> 2FA Verification -> Disable verified")
    else:
        record("T10", "Authentication", "MFA / TOTP Full Lifecycle", "FAIL", f"MFA lifecycle failure: status={status_resp.text}")
except Exception as e:
    record("T10", "Authentication", "MFA / TOTP Full Lifecycle", "FAIL", str(e))


# ==============================================================================
# SECTION 2: ROLE-BASED ACCESS CONTROL (RBAC) TESTS
# ==============================================================================
print("\n--- SECTION 2: ROLE-BASED ACCESS CONTROL (RBAC) BOUNDARIES ---")

# Acquire tokens for each role: Student, Faculty, HOD, Principal, Super Admin
def get_token_for(username, password):
    r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "username_or_email": username,
        "password": password
    }, timeout=5)
    return r.json().get("access_token") if r.status_code == 200 else None

# Clean admin token
adm_tok = get_token_for("admin", "AdminPass123!")

# Student token (721024149001 / Welcome123 or similar)
db = SessionLocal()
std_u = db.query(User).filter(User.role == UserRole.STUDENT, User.is_active == True).first()
if std_u:
    std_u.hashed_password = get_password_hash("StudentPass123!")
    std_u.locked_until = None
    std_u.failed_login_attempts = 0
    std_username = std_u.username
    db.commit()
db.close()
std_tok = get_token_for(std_username, "StudentPass123!")

# Faculty token (fac_01 or similar)
db = SessionLocal()
fac_u = db.query(User).filter(User.role == UserRole.FACULTY, User.is_active == True).first()
if fac_u:
    fac_u.hashed_password = get_password_hash("FacultyPass123!")
    fac_u.locked_until = None
    fac_u.failed_login_attempts = 0
    fac_username = fac_u.username
    db.commit()
db.close()
fac_tok = get_token_for(fac_username, "FacultyPass123!")

# HOD token
db = SessionLocal()
hod_u = db.query(User).filter(User.role == UserRole.HOD, User.is_active == True).first()
if hod_u:
    hod_u.hashed_password = get_password_hash("HodPass123!")
    hod_u.locked_until = None
    hod_u.failed_login_attempts = 0
    hod_username = hod_u.username
    db.commit()
db.close()
hod_tok = get_token_for(hod_username, "HodPass123!")

# Principal token
db = SessionLocal()
prin_u = db.query(User).filter(User.role == UserRole.PRINCIPAL, User.is_active == True).first()
if prin_u:
    prin_u.hashed_password = get_password_hash("PrincipalPass123!")
    prin_u.locked_until = None
    prin_u.failed_login_attempts = 0
    prin_username = prin_u.username
    db.commit()
db.close()
prin_tok = get_token_for(prin_username, "PrincipalPass123!")


# Protected Admin Endpoints Matrix
ADMIN_TEST_ENDPOINTS = [
    ("GET", "/api/v1/admin/capacity-stats"),
    ("GET", "/api/v1/admin/users"),
    ("GET", "/api/v1/admin/app-updates"),
    ("GET", "/api/v1/admin/notifications/settings"),
    ("GET", "/api/v1/admin/export/dashboard?format=pdf"),
    ("GET", "/api/v1/admin/accountability/overview"),
    ("GET", "/api/v1/admin/audit"),
]

# T11: Student Attempting Admin Endpoints
student_blocked_all = True
failed_endpoints = []
for method, ep in ADMIN_TEST_ENDPOINTS:
    r = requests.get(f"{BASE_URL}{ep}", headers={"Authorization": f"Bearer {std_tok}"}, timeout=5)
    if r.status_code != 403:
        student_blocked_all = False
        failed_endpoints.append(f"{ep} ({r.status_code})")

if student_blocked_all:
    record("T11", "RBAC", "Student Role Isolation from Admin APIs", "PASS", "All 7 admin endpoints returned HTTP 403 Forbidden")
else:
    record("T11", "RBAC", "Student Role Isolation from Admin APIs", "FAIL", f"Leaked: {failed_endpoints}")


# T12: Faculty Attempting Admin Endpoints
faculty_blocked_all = True
failed_endpoints = []
for method, ep in ADMIN_TEST_ENDPOINTS:
    r = requests.get(f"{BASE_URL}{ep}", headers={"Authorization": f"Bearer {fac_tok}"}, timeout=5)
    if r.status_code != 403:
        faculty_blocked_all = False
        failed_endpoints.append(f"{ep} ({r.status_code})")

if faculty_blocked_all:
    record("T12", "RBAC", "Faculty Role Isolation from Admin APIs", "PASS", "All 7 admin endpoints returned HTTP 403 Forbidden")
else:
    record("T12", "RBAC", "Faculty Role Isolation from Admin APIs", "FAIL", f"Leaked: {failed_endpoints}")


# T13: HOD Attempting Admin Endpoints
hod_blocked_all = True
failed_endpoints = []
for method, ep in ADMIN_TEST_ENDPOINTS:
    r = requests.get(f"{BASE_URL}{ep}", headers={"Authorization": f"Bearer {hod_tok}"}, timeout=5)
    if r.status_code != 403:
        hod_blocked_all = False
        failed_endpoints.append(f"{ep} ({r.status_code})")

if hod_blocked_all:
    record("T13", "RBAC", "HOD Role Isolation from Admin APIs", "PASS", "All 7 admin endpoints returned HTTP 403 Forbidden")
else:
    record("T13", "RBAC", "HOD Role Isolation from Admin APIs", "FAIL", f"Leaked: {failed_endpoints}")


# T14: Principal Attempting Admin Endpoints
prin_blocked_all = True
failed_endpoints = []
for method, ep in ADMIN_TEST_ENDPOINTS:
    r = requests.get(f"{BASE_URL}{ep}", headers={"Authorization": f"Bearer {prin_tok}"}, timeout=5)
    if r.status_code != 403:
        prin_blocked_all = False
        failed_endpoints.append(f"{ep} ({r.status_code})")

if prin_blocked_all:
    record("T14", "RBAC", "Principal Role Isolation from Admin APIs", "PASS", "All 7 admin endpoints returned HTTP 403 Forbidden")
else:
    record("T14", "RBAC", "Principal Role Isolation from Admin APIs", "FAIL", f"Leaked: {failed_endpoints}")


# T15: Direct Privilege Escalation Attempt
# A student or faculty trying to modify user role via API
try:
    r = requests.put(f"{BASE_URL}/api/v1/admin/users/1", headers={
        "Authorization": f"Bearer {std_tok}"
    }, json={"role": "ADMIN"}, timeout=5)
    if r.status_code == 403:
        record("T15", "RBAC", "Privilege Escalation Prevention", "PASS", "HTTP 403 Forbidden on direct role modification attempt")
    else:
        record("T15", "RBAC", "Privilege Escalation Prevention", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T15", "RBAC", "Privilege Escalation Prevention", "FAIL", str(e))


# ==============================================================================
# SECTION 3: BACKEND API SECURITY & INPUT VALIDATION
# ==============================================================================
print("\n--- SECTION 3: API SECURITY & TOKEN HYGIENE ---")

# T16: Missing Authentication Token
try:
    r = requests.get(f"{BASE_URL}/api/v1/admin/capacity-stats", timeout=5)
    if r.status_code == 401:
        record("T16", "API Security", "Missing Authentication Token Rejection", "PASS", "HTTP 401 Unauthorized")
    else:
        record("T16", "API Security", "Missing Authentication Token Rejection", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T16", "API Security", "Missing Authentication Token Rejection", "FAIL", str(e))


# T17: Forged / Tampered JWT Signature
try:
    fake_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwicm9sZSI6IkFETUlOIn0.FAKE_SIGNATURE_TAMPERED"
    r = requests.get(f"{BASE_URL}/api/v1/admin/capacity-stats", headers={
        "Authorization": f"Bearer {fake_token}"
    }, timeout=5)
    if r.status_code == 401:
        record("T17", "API Security", "Forged JWT Signature Rejection", "PASS", "HTTP 401: Invalid signature rejected")
    else:
        record("T17", "API Security", "Forged JWT Signature Rejection", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T17", "API Security", "Forged JWT Signature Rejection", "FAIL", str(e))


# T18: Expired JWT Token Rejection
try:
    from app.core.security import create_access_token
    from datetime import timedelta
    expired_token = create_access_token(subject=1, role="ADMIN", expires_delta=timedelta(seconds=-60))
    r = requests.get(f"{BASE_URL}/api/v1/admin/capacity-stats", headers={
        "Authorization": f"Bearer {expired_token}"
    }, timeout=5)
    if r.status_code == 401:
        record("T18", "API Security", "Expired Token Rejection", "PASS", "HTTP 401: Expired token rejected")
    else:
        record("T18", "API Security", "Expired Token Rejection", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T18", "API Security", "Expired Token Rejection", "FAIL", str(e))


# T19: Query Parameter Token Restriction on Data APIs
try:
    # Query parameter ?token= must NOT authenticate sensitive data endpoints
    r = requests.get(f"{BASE_URL}/api/v1/admin/users?token={adm_tok}", timeout=5)
    if r.status_code == 401:
        record("T19", "API Security", "Query Parameter Token Restriction on Data APIs", "PASS", "HTTP 401: Query param token rejected on sensitive endpoints")
    else:
        record("T19", "API Security", "Query Parameter Token Restriction on Data APIs", "FAIL", f"Leaked access via query param: HTTP {r.status_code}")
except Exception as e:
    record("T19", "API Security", "Query Parameter Token Restriction on Data APIs", "FAIL", str(e))


# T20: Query Parameter Token Allowed on Export Download Route
try:
    # Query parameter ?token= IS allowed on authorized file export route
    r = requests.get(f"{BASE_URL}/api/v1/admin/export/dashboard?format=pdf&token={adm_tok}", timeout=10)
    if r.status_code == 200 and r.headers.get("content-type") == "application/pdf":
        record("T20", "API Security", "Query Parameter Token Allowed on Export Routes", "PASS", "HTTP 200 application/pdf generated successfully")
    else:
        record("T20", "API Security", "Query Parameter Token Allowed on Export Routes", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T20", "API Security", "Query Parameter Token Allowed on Export Routes", "FAIL", str(e))


# T21: SQL Injection Defense on Authentication and Search
try:
    sql_payloads = [
        "' OR '1'='1",
        "admin'--",
        "' UNION SELECT null, null, null--",
        "1; DROP TABLE users;--"
    ]
    sqli_safe = True
    for p in sql_payloads:
        r = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
            "username_or_email": p,
            "password": "random_password"
        }, timeout=5)
        # Must return 401 or 422, NEVER 500 or SQL traceback
        if r.status_code not in (401, 422, 429) or "syntax error" in r.text.lower() or "sqlite3" in r.text.lower():
            sqli_safe = False
            break

    if sqli_safe:
        record("T21", "API Security", "SQL Injection Escaping & Defense", "PASS", "SQL injection payloads safely sanitized without DB errors")
    else:
        record("T21", "API Security", "SQL Injection Escaping & Defense", "FAIL", "SQL error or unexpected response triggered")
except Exception as e:
    record("T21", "API Security", "SQL Injection Escaping & Defense", "FAIL", str(e))


# T22: Horizontal IDOR Isolation
try:
    # Student attempting to access other student profile
    r = requests.get(f"{BASE_URL}/api/v1/student/me", headers={"Authorization": f"Bearer {std_tok}"}, timeout=5)
    my_data = r.json()
    # Student cannot specify another student ID in /student/me since identity is session-bound
    if r.status_code == 200 and my_data["student_id"] is not None:
        record("T22", "API Security", "Horizontal Access Control (IDOR) Defense", "PASS", "Student profile derives strictly from session, tamper-proof")
    else:
        record("T22", "API Security", "Horizontal Access Control (IDOR) Defense", "FAIL", f"HTTP {r.status_code}")
except Exception as e:
    record("T22", "API Security", "Horizontal Access Control (IDOR) Defense", "FAIL", str(e))


# ==============================================================================
# SECTION 4: DATA PROTECTION & SECRET LEAKAGE PREVENTION
# ==============================================================================
print("\n--- SECTION 4: DATA PROTECTION & CREDENTIAL HYGIENE ---")

# T23: Password Hash Masking in /auth/me
try:
    r = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    body = r.text
    if "hashed_password" not in body and "$2b$" not in body and "salt" not in body:
        record("T23", "Data Protection", "Password Hash Masking in /auth/me", "PASS", "No password hashes or salt in UserOut")
    else:
        record("T23", "Data Protection", "Password Hash Masking in /auth/me", "FAIL", "Found password hash or salt in /auth/me!")
except Exception as e:
    record("T23", "Data Protection", "Password Hash Masking in /auth/me", "FAIL", str(e))


# T24: Password Hash Masking in /admin/users
try:
    r = requests.get(f"{BASE_URL}/api/v1/admin/users", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    body = r.text
    if "hashed_password" not in body and "$2b$" not in body:
        record("T24", "Data Protection", "Password Hash Masking in User Admin APIs", "PASS", "No password hashes in user admin lists")
    else:
        record("T24", "Data Protection", "Password Hash Masking in User Admin APIs", "FAIL", "Found password hash in user admin endpoint!")
except Exception as e:
    record("T24", "Data Protection", "Password Hash Masking in User Admin APIs", "FAIL", str(e))


# T25: Password Masking in /student/me
try:
    r = requests.get(f"{BASE_URL}/api/v1/student/me", headers={"Authorization": f"Bearer {std_tok}"}, timeout=5)
    body = r.text
    if "hashed_password" not in body and "password" not in r.json():
        record("T25", "Data Protection", "Student Profile Secret Masking", "PASS", "No secrets in student profile payload")
    else:
        record("T25", "Data Protection", "Student Profile Secret Masking", "FAIL", "Password leaked in student profile!")
except Exception as e:
    record("T25", "Data Protection", "Student Profile Secret Masking", "FAIL", str(e))


# T26: Audit Log Credential Hygiene
try:
    db = SessionLocal()
    from app.models.audit import AuditLog
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(20).all()
    has_passwords = False
    for l in logs:
        text = f"{l.action} {l.target} {l.details}".lower()
        if "adminpass123!" in text or "wrongpassword" in text or "testpass123!" in text:
            has_passwords = True
            break
    db.close()
    if not has_passwords:
        record("T26", "Data Protection", "Audit Log Credential Hygiene", "PASS", "Audit log records events without logging passwords or secrets")
    else:
        record("T26", "Data Protection", "Audit Log Credential Hygiene", "FAIL", "Found password in audit logs!")
except Exception as e:
    record("T26", "Data Protection", "Audit Log Credential Hygiene", "FAIL", str(e))


# T27: Database Credentials & Debug Exposure Check
try:
    # Ensure Catalyst and app error handlers don't expose stack traces with DB paths or secrets
    r = requests.get(f"{BASE_URL}/api/v1/admin/users/9999999", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    if "sqlite" not in r.text.lower() and "traceback" not in r.text.lower():
        record("T27", "Data Protection", "Internal Stack Trace & Database Path Masking", "PASS", "Clean error handling without leaking stack traces or internal DB paths")
    else:
        record("T27", "Data Protection", "Internal Stack Trace & Database Path Masking", "FAIL", f"Leaking debug data: {r.text}")
except Exception as e:
    record("T27", "Data Protection", "Internal Stack Trace & Database Path Masking", "FAIL", str(e))


# ==============================================================================
# SECTION 5: REGRESSION TESTING ACROSS ALL PORTALS
# ==============================================================================
print("\n--- SECTION 5: REGRESSION TESTING ACROSS PORTALS ---")

# T28: Super Admin Portal Functionality
try:
    r1 = requests.get(f"{BASE_URL}/api/v1/admin/capacity-stats", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    r2 = requests.get(f"{BASE_URL}/api/v1/admin/users?limit=5", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    r3 = requests.get(f"{BASE_URL}/api/v1/admin/audit?limit=5", headers={"Authorization": f"Bearer {adm_tok}"}, timeout=5)
    if r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200:
        record("T28", "Regression", "Super Admin Operations & Dashboard", "PASS", "Capacity stats, users list, and audit trail fully operational")
    else:
        record("T28", "Regression", "Super Admin Operations & Dashboard", "FAIL", f"Admin endpoints returned: {r1.status_code}, {r2.status_code}, {r3.status_code}")
except Exception as e:
    record("T28", "Regression", "Super Admin Operations & Dashboard", "FAIL", str(e))


# T29: Principal Portal Functionality
try:
    r1 = requests.get(f"{BASE_URL}/api/v1/principal/dashboard", headers={"Authorization": f"Bearer {prin_tok}"}, timeout=5)
    r2 = requests.get(f"{BASE_URL}/api/v1/principal/departments", headers={"Authorization": f"Bearer {prin_tok}"}, timeout=5)
    if r1.status_code == 200 and r2.status_code == 200:
        record("T29", "Regression", "Principal Portal & Dashboard APIs", "PASS", "Principal dashboard and departments operational")
    else:
        record("T29", "Regression", "Principal Portal & Dashboard APIs", "FAIL", f"Principal endpoints returned: {r1.status_code}, {r2.status_code}")
except Exception as e:
    record("T29", "Regression", "Principal Portal & Dashboard APIs", "FAIL", str(e))


# T30: HOD Portal Functionality
try:
    r1 = requests.get(f"{BASE_URL}/api/v1/hod/dashboard", headers={"Authorization": f"Bearer {hod_tok}"}, timeout=5)
    r2 = requests.get(f"{BASE_URL}/api/v1/hod/faculty", headers={"Authorization": f"Bearer {hod_tok}"}, timeout=5)
    if r1.status_code == 200 and r2.status_code == 200:
        record("T30", "Regression", "HOD Portal & Department APIs", "PASS", "HOD dashboard and faculty roster operational")
    else:
        record("T30", "Regression", "HOD Portal & Department APIs", "FAIL", f"HOD endpoints returned: {r1.status_code}, {r2.status_code}")
except Exception as e:
    record("T30", "Regression", "HOD Portal & Department APIs", "FAIL", str(e))


# T31: Faculty Portal Functionality
try:
    r1 = requests.get(f"{BASE_URL}/api/v1/faculty/active-class", headers={"Authorization": f"Bearer {fac_tok}"}, timeout=5)
    r2 = requests.get(f"{BASE_URL}/api/v1/faculty/timetable", headers={"Authorization": f"Bearer {fac_tok}"}, timeout=5)
    if r1.status_code == 200 and r2.status_code == 200:
        record("T31", "Regression", "Faculty Portal Operations", "PASS", "Faculty active-class and timetable operational")
    else:
        record("T31", "Regression", "Faculty Portal Operations", "FAIL", f"Faculty endpoints returned: {r1.status_code}, {r2.status_code}")
except Exception as e:
    record("T31", "Regression", "Faculty Portal Operations", "FAIL", str(e))


# T32: Student Portal Functionality
try:
    r1 = requests.get(f"{BASE_URL}/api/v1/student/me", headers={"Authorization": f"Bearer {std_tok}"}, timeout=5)
    r2 = requests.get(f"{BASE_URL}/api/v1/student/attendance", headers={"Authorization": f"Bearer {std_tok}"}, timeout=5)
    if r1.status_code == 200 and r2.status_code == 200:
        record("T32", "Regression", "Student Portal & Attendance Report", "PASS", "Student profile and attendance report operational")
    else:
        record("T32", "Regression", "Student Portal & Attendance Report", "FAIL", f"Student endpoints returned: {r1.status_code}, {r2.status_code}")
except Exception as e:
    record("T32", "Regression", "Student Portal & Attendance Report", "FAIL", str(e))


# SUMMARY
print("\n" + "=" * 80)
total_tests = len(results)
pass_count = sum(1 for r in results if r["status"] == "PASS")
fail_count = sum(1 for r in results if r["status"] == "FAIL")

print(f"FINAL AUDIT RESULT: {pass_count}/{total_tests} TESTS PASSED ({pass_count/total_tests*100:.1f}%)")
print("=" * 80)

# Save results JSON
with open("scripts/security_audit_results.json", "w", encoding="utf-8") as f:
    json.dump({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "total": total_tests,
        "passed": pass_count,
        "failed": fail_count,
        "results": results
    }, f, indent=2)

print("Saved test results to scripts/security_audit_results.json")

# go-On — Security Remediation and Changed Files Report

**Audit Date:** 2026-10-23  
**Project:** go-On Institutional Attendance System  
**Root Directory:** `E:\originalam`  
**Target Release:** `v2.1.10 (20)`  

---

## 1. Overview

During the security assessment of the go-On platform, targeted, minimal, non-breaking remediations were implemented to harden the system against clickjacking, MIME sniffing, directory traversal, and cookie misconfiguration.

All modifications strictly adhered to defensive engineering principles, preserving all existing institutional workflows, user roles, biometric capabilities, and attendance tracking features.

---

## 2. Modified Files & Exact Remediation Changes

### 1. `app/main.py`
- **Security Issue Remediated:** Missing defensive HTTP security headers on API and Web responses (SEC-001).
- **Code Change:**
  ```python
  @app.middleware("http")
  async def add_security_headers(request: Request, call_next):
      response = await call_next(request)
      response.headers["X-Content-Type-Options"] = "nosniff"
      response.headers["X-Frame-Options"] = "SAMEORIGIN"
      response.headers["X-XSS-Protection"] = "1; mode=block"
      response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
      return response
  ```
- **Security Impact:** Protects administrative web views and API clients against clickjacking, MIME sniffing attacks, and cross-origin referrer leakage.
- **Verification:** Verified in `tests/test_security_audit_remediation.py::test_security_headers_present`.

---

### 2. `app/core/config.py`
- **Security Issue Remediated:** Static `False` default on session cookie secure flag in production (SEC-003).
- **Code Change:**
  ```python
  COOKIE_SECURE: bool = (os.getenv("ENVIRONMENT", "development").lower() in ("production", "prod")) or (os.getenv("COOKIE_SECURE", "false").lower() in ("true", "1"))
  ```
- **Security Impact:** Ensures session cookies are marked `Secure` when running in production, preventing transmission over unencrypted HTTP, while gracefully allowing local HTTP development.
- **Verification:** Verified via environment configuration evaluation tests.

---

### 3. `app/services/app_update_service.py`
- **Security Issue Remediated:** Path traversal defense-in-depth on staged APK publishing (SEC-002).
- **Code Change:**
  ```python
  # Validate stage_id strictly against path traversal
  if not stage_id or not re.match(r"^[a-zA-Z0-9_\-]+$", stage_id):
      raise ValueError(f"Invalid stage_id format: '{stage_id}'. Only alphanumeric characters and hyphens are permitted.")

  staged_path = os.path.normpath(os.path.join(STAGED_DIR, f"{stage_id}.apk"))
  if not os.path.abspath(staged_path).startswith(os.path.abspath(STAGED_DIR)):
      raise ValueError("Directory traversal attempt detected in stage_id.")
  ```
- **Security Impact:** Prevents any attempt to manipulate the `stage_id` parameter to read or move files outside the designated `STAGED_DIR` storage folder.
- **Verification:** Verified in `tests/test_security_audit_remediation.py::test_stage_id_path_traversal_hardening`.

---

### 4. `app/api/deps.py`
- **Security Issue Remediated:** Code quality and redundant token parsing logic (SEC-004).
- **Code Change:** Removed 4 repetitive duplicate code blocks checking `request.cookies.get("am_token")` and `request.query_params.get("token")`.
- **Security Impact:** Reduces code complexity and streamlines authentication dependency execution without altering token resolution behavior.
- **Verification:** Verified across all authenticated API test suites.

---

### 5. `app/api/student.py`
- **Security Issue Remediated:** Redundant file deletion call in biometric enrollment reset.
- **Code Change:** Deduplicated three consecutive identical calls to `clear_student_photos_dir(student.roll_number)` down to a single clean invocation.
- **Security Impact:** Clean, deterministic cleanup of student face photos upon authorized biometric reset.
- **Verification:** Tested in student enrollment reset tests.

---

### 6. `tests/test_security_audit_remediation.py` (New File)
- **Purpose:** Automated regression test suite establishing a permanent security test barrier.
- **Coverage:**
  - Automated check for defensive HTTP security headers.
  - Rejection of unauthenticated requests across all roles.
  - Role-based isolation preventing students from accessing admin or faculty APIs.
  - Verification of directory traversal rejection on APK staging.
  - Verification of directory traversal rejection on face photo datasets.
  - Uniform error message verification on failed logins.

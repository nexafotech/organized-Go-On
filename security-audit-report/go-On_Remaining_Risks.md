# go-On — Residual Security Risks and Hardening Roadmap

**Audit Date:** 2026-10-23  
**Project:** go-On Institutional Attendance System  
**Root Path:** `E:\originalam`  

---

## 1. Executive Summary

Following the remediation and hardening pass, all critical and high-severity risks have been eliminated. This document outlines the remaining residual risks, active compensating controls, and operational recommendations for ongoing institutional security posture.

---

## 2. Residual Risks & Compensating Controls

### Risk 1: Cleartext Traffic Permission on Android (`android:usesCleartextTraffic="true"`)
- **Nature of Risk:** The Android manifest enables cleartext HTTP traffic to facilitate local development and staging across local Wi-Fi IP addresses (`http://192.168.x.x:8000` or `http://10.0.2.2:8000`). If a user connects over an untrusted public network without HTTPS, traffic could theoretically be subject to interception.
- **Compensating Controls:**
  - In production deployments, mobile clients connect via Cloudflare Tunnels or valid TLS reverse proxies over HTTPS (`https://...`).
  - Sensitive tokens are stored in Android Keystore / `flutter_secure_storage`.
- **Hardening Recommendation:**  
  Introduce an Android Network Security Config (`res/xml/network_security_config.xml`) that permits cleartext traffic exclusively to local development domains (e.g. `10.0.2.2`, `192.168.0.0/16`, `localhost`) while enforcing strict HTTPS for all public hostnames in production release builds.

---

### Risk 2: Username Enumeration via Pre-Submit Validation (`/auth/validate-identifier`)
- **Nature of Risk:** The `/api/v1/auth/validate-identifier` endpoint provides live feedback to students and faculty before submitting credentials, confirming whether an identifier exists in the institutional registry. An external attacker could automate requests to harvest valid usernames or registration numbers.
- **Compensating Controls:**
  - The endpoint returns zero passwords, tokens, full profiles, or contact details.
  - Actual login endpoints (`/auth/login`, `/auth/student/login`) enforce automatic account lockouts after 5 failed attempts (`locked_until` for 30 minutes) and return uniform `"Incorrect credentials"` messages.
- **Hardening Recommendation:**  
  Apply rate limiting at the reverse proxy layer (e.g. Cloudflare WAF or Nginx `limit_req_zone`) restricting requests to `/api/v1/auth/*` to a maximum of 10 requests per minute per IP.

---

### Risk 3: Biometric Liveness & 2D Anti-Spoofing Scope
- **Nature of Risk:** The biometric enrollment engine enforces a multi-angle 3-step capture sequence (`FRONTAL`, `LEFT_15`, `RIGHT_15`) validated via `FacePoseService` pitch/yaw/roll estimation. While this stops simple static 2D photo spoofing during the capture progression, it does not utilize active 3D depth sensors or infrared hardware.
- **Compensating Controls:**
  - Enrollment is authenticated; students can only enroll their own profiles.
  - Faculty members oversee attendance sessions and visually supervise students during class recognition reviews.
  - Administrative face enrollment controls require admin authorization with audit logging.
- **Hardening Recommendation:**  
  For high-stakes unmonitored examinations or external verification, evaluate active challenge-response protocols (e.g. randomized blink detection or micro-movement tracking) supported by native mobile camera APIs.

---

### Risk 4: Single-Node Database Architecture (SQLite)
- **Nature of Risk:** `attendance_system.db` is an ACID-compliant SQLite database with zero foreign-key errors and verified integrity. SQLite operates with process-level locking during write transactions. In high-concurrency multi-server deployments, file locking can become a bottleneck.
- **Compensating Controls:**
  - Fast execution (attendance submissions complete in under 20ms).
  - WAL (Write-Ahead Logging) mode enabled for concurrent reads and writes.
  - Institutional ground truth is compact and indexed (119 students, 84 timetable entries, 101 MB disk size).
- **Hardening Recommendation:**  
  If scaling horizontally to multiple distributed server instances across campus clusters, migrate the SQLite database to PostgreSQL using the existing SQLAlchemy ORM models.

---

## 3. Operational Security Checklist

- [x] **Default Secrets Blocked:** `validate_production_configuration` prevents booting in `production` mode with default development secrets.
- [x] **Secure Session Cookies:** `COOKIE_SECURE` automatically enables when `ENVIRONMENT` is set to `production`.
- [x] **Directory Traversal Blocked:** APK staging and face dataset path resolvers strictly validate directory boundaries.
- [x] **Defensive HTTP Headers:** Injected into every API and web response (`nosniff`, `SAMEORIGIN`, `strict-origin-when-cross-origin`).
- [x] **Audit Trails Active:** Every administrative reset, password change, enrollment update, and attendance override is persisted to `audit_logs`.

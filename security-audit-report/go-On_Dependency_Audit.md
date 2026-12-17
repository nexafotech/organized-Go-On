# go-On — Dependency and Supply-Chain Security Audit

**Audit Date:** 2026-10-23  
**Project:** go-On Institutional Attendance System  
**Root Path:** `E:\originalam`  

---

## 1. Executive Summary

A supply-chain and dependency security review was performed on all active package management definitions, including Python backend dependencies (`requirements.txt`), active virtual environment packages, Flutter packages (`mobile/pubspec.yaml`), and native Android platform plugins.

No critical vulnerabilities or suspicious packages were identified. All core security and cryptographic dependencies (`bcrypt`, `PyJWT`, `cryptography`, `flutter_secure_storage`) are up to date and configured securely.

---

## 2. Python Backend Dependency Inventory

| Package Name | Installed Version | Pinned Constraint | Purpose & Security Role | Risk Assessment |
| :--- | :--- | :--- | :--- | :--- |
| **FastAPI** | `0.138.0` | `>=0.109.0` | Primary REST API framework, request validation | **Secure** — Modern ASGI framework with automatic Pydantic schema validation. |
| **Starlette** | `1.3.1` | *(FastAPI dep)* | HTTP core, middleware handling, request lifecycle | **Secure** — Security headers and CORS middleware active. |
| **Pydantic** | `2.13.4` | `>=2.6.0` | Request & response data modeling, strict type validation | **Secure** — Strict schema enforcement guards against mass assignment. |
| **SQLAlchemy** | `2.0.51` | `>=2.0.25` | Object Relational Mapping (ORM), database interaction | **Secure** — Parameterized queries eliminate SQL injection vulnerabilities. |
| **Bcrypt** | `5.0.0` | `>=4.0.1` | Password hashing and cryptographic salt generation | **Secure** — State-of-the-art password hashing with adaptive work factor. |
| **PyJWT** | `2.15.0` | `>=2.8.0` | Cryptographic signing and validation of JWT tokens | **Secure** — Verified HMAC-SHA256 signature verification. |
| **Cryptography** | `49.0.0` | *(PyJWT dep)* | Underlying cryptographic primitives | **Secure** — Actively maintained cryptographic library. |
| **ReportLab** | `5.0.0` | `>=4.0.0` | Server-side PDF report generation | **Secure** — Generates reports from trusted database records. |
| **Openpyxl** | `3.1.5` | `>=3.1.0` | Excel spreadsheet report exports | **Secure** — Strictly parameterized cell writing; no macro injection. |
| **Firebase-Admin** | `7.7.0` | `>=6.4.0` | Push notifications via Firebase Cloud Messaging | **Secure** — Official Google SDK for server-side push messaging. |
| **Slowapi** | `0.1.10` | Available | Rate limiting primitives | **Installed** — Available for API rate limiting. |

---

## 3. Flutter & Dart Mobile Dependency Inventory

| Package Name | Declared Version | Purpose & Security Scope | Risk Assessment |
| :--- | :--- | :--- | :--- |
| **flutter_secure_storage** | `^9.0.0` | Encrypted storage of session tokens (Android Keystore / EncryptedSharedPreferences) | **Secure** — Tokens never stored in plain-text SharedPreferences. |
| **shared_preferences** | `^2.2.2` | Local non-sensitive UI settings (theme preference, cached display strings) | **Secure** — Restricted to non-sensitive state. |
| **crypto** | `^3.0.3` | Client-side SHA-256 checksum verification of downloaded APK binaries | **Secure** — Used for end-to-end update integrity checks. |
| **package_info_plus** | `^9.0.1` | Native Android `PackageManager` version and build code inspection | **Secure** — Dynamically queries authoritative package version. |
| **firebase_core** | `^4.15.0` | Firebase client initialization | **Secure** — Official FlutterFire SDK. |
| **firebase_messaging** | `^16.7.0` | FCM device token registration and push notification receipt | **Secure** — Official FlutterFire SDK. |
| **camera** | `^0.12.1` | Camera preview and frame capture for biometric enrollment | **Secure** — Standard Flutter hardware plugin. |

---

## 4. Supply-Chain Security Findings & Recommendations

1. **Direct Dependency Locking:**  
   Backend dependencies in `requirements.txt` use minimum version constraints (`>=`). For production deployments in containerized or CI/CD pipelines, generate a locked `requirements.lock` using `pip freeze` or `pip-compile` to ensure deterministic builds.
2. **Automated Vulnerability Scanning:**  
   Integrate `pip-audit` and `dependabot` into repository CI/CD workflows to catch future upstream CVEs automatically.
3. **Android Platform Gradle Dependencies:**  
   Android dependencies are pulled exclusively from Google's Maven repository and Maven Central over TLS. Zero unverified third-party repositories are configured.

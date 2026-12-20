# GO-ON Security Notes — Enumeration & Timing Hardening Audit

Audit of every unauthenticated and credential-adjacent endpoint in `app/api/` for account existence leaks (via status code, response body, headers, or bcrypt/DB response timing).

## 1. Endpoint Enumeration & Timing Audit Matrix

| Flow / Category | Route / Status in Codebase | Auth Required | Pre-Hardening Risk | Current Status |
|---|---|---|---|---|
| **Unified Login** | `POST /api/v1/auth/login` (`app/api/auth.py:89`) | No (rate-limited `10/min` per IP+ID) | Unknown user vs known active user (`~10ms` vs `~363ms`); wrong-password probe on disabled/deleted account returned `403` directly. | **FIXED** — Unknown users run cost-matched `verify_dummy_password` and return identical `401 "Incorrect credentials"` + `WWW-Authenticate: Bearer`. Disabled/deleted accounts verify password first so wrong-password probes still receive `401` (`403` only on valid password). Active lockouts run `verify_dummy_password` before returning `403`. |
| **Student Login** | `POST /api/v1/auth/student/login` (`app/api/auth.py:401`) | No (rate-limited `10/min` per IP+ID) | Same timing difference for unknown vs wrong password and `403` on wrong-password probe of disabled accounts. | **FIXED** — Cost-matched `verify_dummy_password` for unknown/locked accounts; password verified before returning `403` disabled; identical `401 "Incorrect credentials"` otherwise. |
| **Identifier Pre-Validation** | `POST /api/v1/auth/validate-identifier` (`app/api/auth.py:314`) | No (rate-limited `30/min` per IP) | **HIGH:** Public username / email / employee ID / student roll-number & role enumeration oracle (`"Administrator account recognized"` vs `"Invalid faculty or staff username"`). | **FIXED** — Removed DB existence/role lookup; executes `verify_dummy_password(clean_id)` and returns identical HTTP `200` `{"valid": true, "role": target_role, "message": "Proceed to sign in with your password"}` for all non-empty identifiers. |
| **Password Reset** | `POST /api/v1/admin/faculty/{id}/reset-password`, `POST /api/v1/admin/students/{id}/reset-password`, `POST /api/v1/admin/users/{id}/reset-password`, `POST /api/v1/auth/change-password` | **Yes** (`ADMIN` or authenticated user via `get_current_user`) | None unauthenticated. | **SAFE (Authenticated Only)** — Unauthenticated callers receive uniform `401` before any DB lookup. |
| **Forgot Password** | *Not implemented* | N/A | N/A | **N/A (Not Implemented)** — Password resets are administrator-initiated only; no unauthenticated reset/email trigger exists. |
| **Registration (Self-Signup)** | *Not implemented* | N/A | N/A | **N/A (Not Implemented)** — Accounts are created exclusively by authenticated `ADMIN` endpoints (`POST /api/v1/admin/faculty`, `/students`, bulk import). |
| **OTP / MFA Verification** | `POST /api/v1/auth/mfa/*`, MFA step inside `/login` (`app/api/auth.py:236`) | Authenticated user / post-password verification | None unauthenticated. | **SAFE** — TOTP / recovery-code check only runs *after* `verify_password` succeeds on `/login`; standalone `/mfa/*` endpoints require `get_current_user`. |
| **Token Refresh** | *Not implemented* | N/A | N/A | **N/A (Not Implemented)** — Uses signed HS256 session JWTs / `HttpOnly` cookies validated on every request against `session_token` & `password_changed_at`. |
| **Public App Updates & Web Push Key** | `GET /api/v1/app-updates/latest`, `/download/*`, `POST /api/v1/app-updates/telemetry`, `GET /api/v1/notifications/web-push/vapid-public-key`, `GET /health*` | No | No user account/identifier fields accepted. | **SAFE** — Non-user endpoints only. |

---

## 2. Staging Timing Verification Tool

Verify equalized response latency safely against staging using `scripts/timing_probe.py`:

```bash
export GOON_PROBE_KNOWN_USERS="synth_fac01,synth_fac02,synth_fac03,synth_fac04"
export GOON_PROBE_PASSWORD="WrongSyntheticPassword#99"
python scripts/timing_probe.py https://your-staging-host.example --count 16
```

- Pass `--known-users` as a comma-separated list of synthetic test accounts when probing `/api/v1/auth/login` or `/api/v1/auth/student/login` so each account stays below the 6-attempt lockout threshold and 10-req/min per-identifier rate limit.
- Exits **non-zero** if any request hits HTTP `429` or if `max(median_known, median_unknown) / min(median_known, median_unknown) > 1.3`.

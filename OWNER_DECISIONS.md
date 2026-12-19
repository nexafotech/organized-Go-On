# Owner Decisions

## Approved
- **WP-00 (Python 3.11):** Owner approved installing Python 3.11 (`3.11.9` installed per-user via `https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe`, `.venv` created in `E:\originalam-fix\.venv`).

## Pending Owner Gates
- (Will be populated as WP-03, WP-05, WP-09, WP-10 reach owner gates.)
- **WP-01 (`institutional` marker):** 394 tests asserting real institutional files/accounts/rosters are marked `@pytest.mark.institutional` and excluded by default (`-m "not institutional"` in `pytest.ini`); owner can run them against an isolated DB copy with `-m institutional`.
- **WP-01 (`FINDING-PY-LEGACY-01..09` & `PY-FAC-OD-DT`):** `app/api/faculty_sessions.py` missing `datetime` import fixed (`NEEDS OWNER REVIEW`); 16 legacy milestone tests (`tests/legacy/`) annotated with `FINDING-PY-LEGACY-01..09` (`xfail`) due to superseded M4/M5+ contracts.
- **WP-03 (`UI-011-TOKEN`):** QA shell `.qa221` has no `google-services.json`. Permission flow is verified; FCM token registration remains `NOT VERIFIED` until owner provides a non-production sandbox Firebase config.
- **WP-04 (`UI-012-503-CODE`, Proposal C):** `app/api/student.py:660` returns HTTP 503 with plain string `detail` (`"Face recognition engine is currently unavailable on this server."`). Proposal: include a machine-readable `reason_code: "FACE_ENGINE_UNAVAILABLE"` alongside `detail` so clients never depend on prose parsing.
- **WP-05 (D1 — Principal "Present Today" vs HOD raw counts, Proposal B/C):**
  - Client label updated to `"Present + OD (credited)"` in `principal_dashboard_screen.dart` to match `app/api/principal.py`'s policy-adjusted `present_count` (where `Present + OD` are credited).
  - **Owner Decision Needed:** Choose whether to keep `"Present + OD (credited)"` as a single credited metric or update `app/api/principal.py` (B/C) to return separate `raw_present_count` and `od_count` fields alongside `credited_present_count`.
- **WP-05 (D2 — Period status "completed" while Attendance still allows marking):**
  - Dashboard marks a period `"COMPLETED"` once its scheduled end time has passed, whereas the Attendance window intentionally stays open after scheduled start/end for late marking.
  - **Owner Decision Needed:** Choose preferred wording on the dashboard chip: (1) `"Time Ended · Open for Marking"`, (2) `"Scheduled Time Ended"`, or (3) keep `"Completed"` with a tooltip/subtext `"Late attendance entry remains open"`.

## WP-06: Remaining Compact Android Controls (< 48dp)
- **Status:** `FIXED AND VERIFIED` (Web 1,083/1,083 PASS; Login & Mark Attendance P/A/OD/Batch Photos/Submit PASS; UI-010 200% text PASS).
- **Remaining Android Exceptions (7 compact dashboard/header controls in `audit_report_v2/touch-targets.csv`):**
  - Faculty Dashboard header bell (`42.2x41.8 dp`), avatar (`42.2x41.8 dp`), `View Timetable` (`127.3x40.0 dp`), `View` (`50.5x26.2 dp`), `Open` (`53.1x26.2 dp`); Faculty Attendance Tab header `Attendance Reports` (`40.0x40.0 dp`) and `Logout` (`40.0x40.0 dp`).
  - **Owner Decision Needed:** Confirm whether to expand these 7 compact dashboard/AppBar controls to `48x48 dp` in a follow-up UI pass or accept them as compact secondary actions.

## WP-08: Request Tracing Proposal (`PROPOSED ONLY`)
- **Status:** `PROPOSED ONLY`
- **Proposal:** Add a lightweight FastAPI middleware injecting `X-Request-Id` (UUID4) into response headers and structured logs, plus SQLAlchemy `before_cursor_execute` / `after_cursor_execute` timing warnings for queries exceeding `100ms` (zero PII logged).
- **Owner Decision Needed:** Approve adding `X-Request-Id` middleware and slow-query timing logs in a production-ready release.

## WP-09: Importer Temp Password & Release Signing (`NEEDS OWNER REVIEW`)
- **Importer (`app/services/college_importer.py`):** Replaced static `"faculty123"` / `"student123"` fallback passwords with `_generate_temp_password()` (`GoOn@<random>`) when `item["password"]` is omitted. Marked `FIXED, NEEDS OWNER REVIEW`.
- **Android Release Signing (`mobile/android/app/build.gradle.kts`):** Added `signingConfigs` support for `mobile/android/key.properties` and `GOON_KEYSTORE_*` env vars (plus `GOON_REQUIRE_RELEASE_SIGNING=true` enforcement). Marked `FIXED, NEEDS OWNER REVIEW`.
- **Secrets Inventory (`OWNER_ACTION_SECRETS.md`):** Documented 5 tracked credential/key files by filename & category only; owner action required to rotate and untrack them.

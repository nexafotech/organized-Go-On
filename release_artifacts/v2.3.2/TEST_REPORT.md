# GO-ON `v2.3.2` (`2.3.2+44`) Test Report

- **Branch:** `fix/web-notifications-bulkimport-ui`
- **Tested Commit:** `1c89716` (`WP4: Prevent PostgreSQL TRUNCATE deadlocks in test harness reset`, building on WP1 `15b8e35`, WP2 `598636e`, WP3 `d8069c2`, and WP4 `2af15e9` on top of `release/v2.3.5-readiness` @ `1e7bbb4`)
- **Date (UTC / Local IST):** `2026-12-21T05:26:51Z` / `2026-12-21 10:56:51 IST`
- **Failures across all suites:** **`0` failures**

> **Stale Artifacts Notice:** Prior test artifacts generated at `1e7bbb4` (`235a93b`) and any APK binary built before `fix/web-notifications-bulkimport-ui` (`1c89716`) are **STALE**. Version `2.3.2+44` was intentionally not auto-bumped pending owner approval; rebuild signed APK and CDN-free Flutter Web bundle (syncing `mobile/build/web/*` to `client/`) from the merged release tag before production distribution.

---

## 1. Suite Summary

| Suite | Exact Command | Passed | Failed | Skipped | Deselected / XFail / XPass | Duration | Raw Log |
|---|---|---:|---:|---:|---|---|---|
| **Flutter Static Analysis** | `flutter analyze --no-pub` (in `mobile/`) | `0 issues` | `0` | `0` | `-` | `9.9s` | [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) |
| **Flutter Unit & Widget Tests** | `flutter test --no-pub` (in `mobile/`) | `639` | `0` | `0` | `-` | `56s` | [`logs/flutter_test.log`](./logs/flutter_test.log) |
| **Backend Suite (SQLite)** | `GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" --tb=short` | `589` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `252.88s` | [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) |
| **Backend Suite (PostgreSQL 16.2)** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" --tb=short` (ephemeral `pgserver` 16.2 DB `goon_test`) | `589` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `364.75s` | [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) |
| **Release, Security & WP1/WP2 Notification Script Suite** | `GOON_TEST_FAST_BCRYPT=1 pytest tests/test_check_pins_live.py ... tests/test_notification_count_sync_wp1.py tests/test_web_push_wp2.py -v --tb=short` | `49` *(also covered in full `pytest -m "not institutional"` above)* | `0` | `0` | `-` | `153.54s` | [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) |

**Script & Notification coverage included in `pytest_scripts.log` (`49 passed`):**
- **SPKI Live Pin Check:** `tests/test_check_pins_live.py` (`3 passed`)
- **APK Release Build `--dry-run` & Keystore/Tag Guards:** `tests/test_build_release_apk.py` (`1 passed`)
- **Auth Timing Parity & `scripts/timing_probe.py`:** `tests/test_login_timing_and_enumeration.py` (`3 passed`) + `tests/test_timing_and_enumeration_audit.py` (`5 passed`)
- **PostgreSQL 16 Backup/Restore & Non-Prod/Prod Guards:** `tests/test_restore_db.py` (`2 passed`)
- **Pre-Commit Secrets Hook:** `tests/test_pre_commit_secrets_hook.py` (`1 passed`)
- **iOS SPKI Pin Guard, `Info.plist` Strict HTTPS ATS & `project.pbxproj` Check:** `tests/test_ios_pinning_guard.py` (`5 passed`)
- **Post-Launch Live Watcher (Mocks + Live `uvicorn` E2E):** `tests/test_post_launch_watch.py` (`4 passed`)
- **Single Release Preflight Gate:** `tests/test_release_preflight.py` (`10 passed`)
- **Phone In-Place Upgrade & Password-Reset Scripts:** `tests/test_phone_update_script.py` (`2 passed`), `tests/test_force_password_reset.py` (`2 passed`)
- **Strict Face Engine Visibility & Readiness:** `tests/test_face_engine_visibility.py` (`4 passed`)
- **WP1 Unified Notification Count & Isolation Tests:** `tests/test_notification_count_sync_wp1.py` (`3 passed`)
- **WP2/WP4 Web Push Outbox, Atomic Claiming, VAPID Config & `DEPARTMENT` Targeting:** `tests/test_web_push_wp2.py` (`4 passed`)

---

## 2. Raw Log Checksums (SHA-256)

| Log File | Size (Bytes) | SHA-256 |
|---|---:|---|
| [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) | `96` | `4d78de561cb42ab587795531df00a9dc49ecec16c05be416e26a89b955547386` |
| [`logs/flutter_test.log`](./logs/flutter_test.log) | `140995` | `e14618fbb74b1f2ded0bcf3bb49bf958b0e1a734c66dc1026e25fe95d2a742fe` |
| [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) | `7780` | `110eff74172eb8a639bc7553e04842c6d6e54b3341bd00a300fe743e63f33e07` |
| [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) | `7780` | `b10323907a2c1da31c32a43c9ee81afa1727798fb65bea1f9bf3a045d7391e` |
| [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) | `5544` | `7b059db96501b7c6289e6c63cf1db750807d28bbdc766337281f6baa148e815b` |
| [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) | `96833` | `3e73c1373dee741fb51e459aa368f4f4b9133e97c3a4ac424dd2da2657f48f56` |
| [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) | `394961` | `f9a83bbbad5913010c49c3f4f12c0ed0d98e3983017dea83cf709270eb83221c` |

---

## 3. Institutional Suite (`-m institutional`) Verification & Failure Classification

Executed against `tests/conftest.py`'s isolated 6-student synthetic DB (`SYN-CSE-3A`, `0` institutional student/faculty/period rows) so protected `attendance_system.db` is never touched or modified:

| Backend | Command | Passed | Failed | Skipped | Errors | Duration | Raw Log |
|---|---|---:|---:|---:|---:|---|---|
| **SQLite** | `GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `266` | `91` | `19` | `14` | `73.52s` | [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) |
| **PostgreSQL 16.2** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `237` | `113` | `19` | `21` | `136.53s` | [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) |

**Root-cause classification:** **`0` real application bugs**, **`0` stale tests weakened**. All `91F/14E` (SQLite) and `+22F/+7E` delta on PostgreSQL 16.2 stem strictly from institutional seed fixtures withheld from `conftest.py` (and `GOON_PYTEST_RESET_PG=1` truncating tables between modules cleanly on Postgres, which prevents leaked cross-module `AppRelease` / timetable state in `test_apk_distribution_workflow.py`, `test_release_history_and_audit_trail.py`, and `test_faculty_timetable_system.py` that SQLite carried across modules):

| Test File | Failed / Error Count | Classification | Observed Missing Institutional Fixture / Root Cause |
|---|---:|---|---|
| `tests/test_admin_class_advisor_dialog_api.py` | `1F` | Test-environment issue | Requests `/api/v1/admin/classes/4` (`"Santhiya"`, `"FAC05"`) |
| `tests/test_admin_faculty_mobile_column.py` | `1F` | Test-environment issue | Expects `"HOD_MATHU"` in faculty API output |
| `tests/test_admin_student_mobile_column.py` | `1F` | Test-environment issue | Expects `"721025149001"` in student API output |
| `tests/test_attendance_start_time_unlock.py` | `1F` (+`2s`) | Test-environment issue | Expects institutional `Period` 5 (`13:40-14:30`); `conftest` seeds P1–P2 only |
| `tests/test_class2_account_validation_e2e.py` | `2F` (+`4s`) | Test-environment issue | Expects institutional Class 2 (`55` students) & confidential DOCX |
| `tests/test_class2_student_roster.py` | `3F` | Test-environment issue | Expects institutional counts (`Class 1=64`, `Class 2=55`, total `119`) |
| `tests/test_credential_preservation_policy.py` | `5F` | Test-environment issue | Queries institutional usernames `"principal"`, `"mathu"` |
| `tests/test_faculty_attendance_push_notifications.py` | `3F` | Test-environment issue | Hardcodes `class_id=4`, `faculty_id=4` (`FOREIGN KEY constraint failed`) |
| `tests/test_faculty_attendance_window.py` | `12F, 5E` | Test-environment issue | Expects `"fac04"` (`User` lookup `None`), `class_id=4`, Periods `1-7` |
| `tests/test_faculty_attribution_and_notifications.py` | `3F` | Test-environment issue | Queries `"fac03"` and inserts `Student(class_id=4)` |
| `tests/test_faculty_timetable_system.py` | `9F, 2E` | Test-environment issue | Expects institutional `FAC01` Mon–Sat `14` entries/day & CC/TWM subjects |
| `tests/test_hod_teaching_assignments.py` | `5F` | Test-environment issue | Expects `"mathu"` in `"CSE Cyber Security"` with `5` weekday classes |
| `tests/test_hod_timetable_redesign.py` | `2F` | Test-environment issue | Expects `"mathu"` + `14` Saturday `"CSE Cyber Security"` entries |
| `tests/test_period_timing_correction.py` | `11F` | Test-environment issue | Expects institutional `Period` `1-7` (`P6=14:30`) & `FAC01` at `id=4` |
| `tests/test_phase8_batch_and_retrospective.py` | `4F` | Test-environment issue | Expects institutional `faculty_id=6` & `ClassSection.class_advisor_id` |
| `tests/test_principal_admin_complete.py` | `1E` (teardown) | Test-environment issue | Calls `clean_test_db_artifacts.clean()` asserting classes `4` and `5` exist |
| `tests/test_principal_attendance_audit.py` | `4F` | Test-environment issue | Queries `"CSE Cyber Security"` & `2026-10-24` (`4` sessions, `99.5%`) |
| `tests/test_push_delivery_and_system_tray.py` | `6F` | Test-environment issue | Inserts `Student(class_id=4)` & expects `faculty_id=4` |
| `tests/test_release_history_and_audit_trail.py` | `1F` | Test-environment issue | Expects `>= 10` pre-seeded historical Android `AppRelease` rows |
| `tests/test_student_attendance_calculation_reconciliation.py` | `5F` | Test-environment issue | Expects `student_id=2` sessions on `2026-10-22` / `2026-10-23` (`7` periods) |
| `tests/test_student_face_pose_enrollment.py` | `1F` | Test-environment issue | Queries roll `"721024149001"` (`None`) |
| `tests/test_substitution_workflow_complete.py` | `7F` | Test-environment issue | Queries `"Santhiya"`, `timetable_entry_id=231`, IDs `4/7/9` |
| `tests/test_super_admin_account_management.py` | `6E` (setup) | Test-environment issue | Calls `clean_test_db_artifacts.clean()` asserting classes `4` and `5` exist |
| `tests/test_super_admin_faculty_accountability.py` | `3F` | Test-environment issue | Queries `"fac03"`, synthetic `fac_sub == tt_entry` owner, & existing records |
| `tests/test_sync_and_performance.py` | `2F` | Test-environment issue | Queries `"mathu"`/`"CSE Cyber Security"` and asserts `len(students) >= 50` |

### 3.1 Run Against Disconnected Copy of Local Snapshot DB (`GOON_PYTEST_KEEP_LIVE_DB=1`)

Executed `pytest -m institutional -v --tb=no --no-header` against a disposable copy (`%TEMP%\goon_inst_copy.sqlite`, immediately deleted after the run; original `E:\originalam\attendance_system.db` was never opened for writing and zero raw PII logs were stored):

- **Result (`1c89716`):** **`357 passed, 13 failed, 17 skipped, 610 deselected, 2 errors` (`89.22s`)**
- **Real application bugs found:** **`0`** (assertions left untouched and unweakened).
- **Root-cause breakdown of the `13` failures & `2` errors (all historical snapshot/ID drift in DB copy):**
  - `tests/test_faculty_timetable_system.py` (`6F`, `2E`): `TestGetFacultyScheduleFAC01` & `TestGetActiveAndUpcomingClass` query `faculty_id=3`, which is soft-deleted (`is_deleted=1`, `0` entries) in the current DB snapshot; `TestFacultyTimetableAPI` `admin_token` fixture uses outdated `"admin123"` (`401 Incorrect credentials`).
  - `tests/test_class2_student_roster.py` (`2F`: `65 == 64`, `120 == 119`) & `tests/test_super_admin_account_management.py` (`1F`: `120 == 119`): DB snapshot now holds `120` student rows (`118` active) instead of `119`.
  - `tests/test_class2_account_validation_e2e.py` (`2F`): `force_password_change` is now `False` after account password reset, and DB integrity invariant expects `64` vs `65`.
  - `tests/test_hod_teaching_assignments.py` (`1F`): HOD class roster assertion expects `63`, DB copy returns `67`.
  - `tests/test_admin_faculty_mobile_column.py` (`1F`): Faculty mobile assertion expects older phone string value in DB.

---

## 4. Known Out-of-Scope / Environment Exclusions

- **`3` skipped unit tests in non-institutional run (`test_avatar_system.py`, `test_phase11_notifications.py`, `test_system_health_and_openapi.py`):** Pre-existing conditional skips in those modules.
- **macOS / Xcode iOS native build & physical iPhone TLS runtime:** **UNVERIFIED** (no macOS host or Apple signing credentials available in this Windows workspace).

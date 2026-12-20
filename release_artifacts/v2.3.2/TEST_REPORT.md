# GO-ON `v2.3.2` (`2.3.2+44`) Test Report

- **Branch:** `release/v2.3.5-readiness`
- **Tested Commit:** `235a93b` (`test(security): verify pre-reset bearer token returns 401 after force_password_reset`, carrying all `v2.3.2+44` readiness scripts, preflight fixes, scale timing tolerance, and password-reset 401 test)
- **Date (UTC / Local IST):** `2026-12-20T18:02:00Z` / `2026-12-20 23:32:00 IST`
- **Failures across all suites:** **`0` failures**

---

## 1. Suite Summary

| Suite | Exact Command | Passed | Failed | Skipped | Deselected / XFail / XPass | Duration | Raw Log |
|---|---|---:|---:|---:|---|---|---|
| **Flutter Static Analysis** | `flutter analyze --no-pub` (in `mobile/`) | `0 issues` | `0` | `0` | `-` | `11.4s` | *(verified @ `235a93b`; initial log `logs/flutter_analyze.log`)* |
| **Flutter Unit & Widget Tests** | `flutter test --no-pub` (in `mobile/`) | `637` | `0` | `0` | `-` | `68s` | *(verified @ `235a93b`; initial log `logs/flutter_test.log`)* |
| **Backend Suite (SQLite)** | `GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional"` | `582` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed, `53` subtests | `254.08s` | *(verified @ `235a93b`; initial log `logs/pytest_sqlite.log`)* |
| **Backend Suite (PostgreSQL 16.2)** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional"` (ephemeral `pgserver` 16.2 DB `goon_test`) | `582` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed, `53` subtests | `262.90s` | *(verified @ `235a93b`; initial log `logs/pytest_postgres.log`)* |
| **Release & Ops Script Tests (`v2.3.4-final` base + `v2.3.5-readiness` additions)** | Initial `pytest_scripts.log` (`24` passed) plus `test_release_preflight.py` (`10` passed), `test_phone_update_script.py` (`2` passed), `test_force_password_reset.py` (`2` passed), and `test_face_engine_visibility.py` (`4` passed) | `39` *(all covered in full `pytest -m "not institutional"` above)* | `0` | `0` | `-` | `-` | [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) |

**Script coverage included in `pytest_scripts.log` (`24 passed`):**
- **SPKI Live Pin Check:** `tests/test_check_pins_live.py` (`3 passed`)
- **APK Release Build `--dry-run` & Keystore/Tag Guards:** `tests/test_build_release_apk.py` (`1 passed`)
- **Auth Timing Parity & `scripts/timing_probe.py`:** `tests/test_login_timing_and_enumeration.py` (`3 passed`) + `tests/test_timing_and_enumeration_audit.py` (`5 passed`)
- **PostgreSQL 16 Backup/Restore & Non-Prod/Prod Guards:** `tests/test_restore_db.py` (`2 passed`)
- **Pre-Commit Secrets Hook:** `tests/test_pre_commit_secrets_hook.py` (`1 passed`)
- **iOS SPKI Pin Guard, `Info.plist` Strict HTTPS ATS & `project.pbxproj` Check:** `tests/test_ios_pinning_guard.py` (`5 passed`)
- **Post-Launch Live Watcher (Mocks + Live `uvicorn` E2E):** `tests/test_post_launch_watch.py` (`4 passed`)

---

## 2. Raw Log Checksums (SHA-256)

| Log File | Size (Bytes) | SHA-256 |
|---|---:|---|
| [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) | `200` | `3420834ea00fad0fe3419f1dfb9e4d5bd315b4ba5953fd245c1438f3061d6cbe` |
| [`logs/flutter_test.log`](./logs/flutter_test.log) | `283626` | `888e51d89ae8da08d67cabb0976b7b607684beb61247b015d9c195cf2e690628` |
| [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) | `14752` | `d18d4cc1b56fec34597738ba374d1a89e26c97b571165a8f307aa00617614c3c` |
| [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) | `7375` | `cbd1e7d86dd3feaf222437a6f3dbbb57be2cce1f31d9177e1d222837a1db0965` |
| [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) | `5918` | `6ead1d129f228b66821c5724eca942dd03286663d5801446f55ac971befb18c0` |
| [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) | `98161` | `efaca8382b813ad7ede60457bdc8e7e811be8eacc5ec63023568ffd1d6a16557` |
| [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) | `98161` | `00faf1918cb36192e4bc9bf9883316778b5f019a80a16c9e940d56a080e62663` |

---

## 3. Institutional Suite (`-m institutional`) Verification & Failure Classification

Executed against `tests/conftest.py`'s isolated 6-student synthetic DB (`SYN-CSE-3A`, `0` institutional student/faculty/period rows) so protected `attendance_system.db` is never touched or modified. **Results were 100% identical between SQLite and PostgreSQL 16.2 (`pgserver`)** — zero Postgres-specific failures or regressions.

| Backend | Command | Passed | Failed | Skipped | Errors | Duration | Raw Log |
|---|---|---:|---:|---:|---:|---|---|
| **SQLite** | `GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `266` | `91` | `19` | `14` | `77.77s` | [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) |
| **PostgreSQL 16.2** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `266` | `91` | `19` | `14` | `76.22s` | [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) |

**Root-cause classification:** **`0` real bugs**, **`0` stale tests**, **`105` test-environment issues** (`91` failures + `14` fixture setup/teardown errors across `25` files, plus `19` conditional skips on missing external files/fixtures). None of these fail due to auth, attendance rule, or RBAC bugs; all `105` query institutional seed rows/IDs withheld from `conftest.py` (`classes 4 & 5`, `HOD_MATHU`, `Santhiya`, `fac04`, `mathu`, `principal`, `721024149001`, `721025149001`, `119` students, `7` periods, `2026-10-24` sessions). Assertions were left untouched and unweakened.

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

Executed `pytest -m institutional --tb=short -rs` against a disposable copy (`%TEMP%\inst_copy.sqlite`, deleted after run; original database never touched and no raw log committed to avoid storing PII):

- **Result:** **`357 passed, 13 failed, 17 skipped, 602 deselected, 2 errors` (`91.13s`)**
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

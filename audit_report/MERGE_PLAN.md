# GO-ON Merge Plan (`audit/fix-v2.2.21` → `main`)

> **Do NOT execute until the owner completes `SEC-001..003` in [OWNER_ACTIONS.md](file:///E:/originalam/audit_report/OWNER_ACTIONS.md) and supplies the production Android keystore.**

## 1. Recommended Merge Method
- **Merge commit (`git merge --no-ff audit/fix-v2.2.21`)** (preserves granular per-pass audit trail & allows single-commit revert via `git revert -m 1 <merge-sha>`). Do **not** rebase/squash away the audit history.

## 2. Commits Grouped by Area (`6e497d3..HEAD`)
| Area | Commit(s) | Summary |
|---|---|---|
| Core Bug Fixes & Initial Audit | `b966b07`, `bc6499d` | `P1-OD-500`, `P1-BATCH-001`, `P2-UI-001`, `LOGIC-001/002`, `SEC-004/005`, `UI-001/002`, `PERF-001` |
| N+1, Bandit, Web Perf, Write AuthZ | `d057231` | `PERF-N1-001`, `SEC-006/009`, `UI-003/005`, `LOGIC-003`, batch-photo E2E |
| Production Security Hardening | `a5297bf`, `abe2f59`, `a637360` | `SEC-007` HttpOnly auth, `SEC-008` enforcing CSP, `PERF-WEB-001` self-hosted CanvasKit, `SEC-010` CSRF middleware + proxy/env hardening, Postgres migration tool |
| Live Phone & Live PG 16.2 | `704f230`, `b90cb20` | `UI-004` landscape verified live, `PG-001` 5 DISTINCT/ORDER BY fixes, startup legacy 8-key token purge, real Sign Out, 18-page PDF |
| Pre-Merge N+1 & Diff Verification | `1013343`, `6e4b427`, `70ae3e3`, `0c03023` | `PERF-N1-002` (`/departments` `178→14`, `/attendance` `127→18`), `SEC-011` release manifest hardening, `SEC-012` `api_config.dart` guard, 394-test paired diff (`0` regressions), 60-failure triage (`0` real bugs, `15` fixed), `LAUNCH_RUNBOOK.md` |

## 3. Exact Code Review Order (Highest Risk First)
1. **Auth, Cookies, CSRF, CSP & Secrets:** `app/main.py`, `app/core/config.py`, `app/api/admin.py` (`SEC-009`), `app/api/student.py` (`SEC-005`), `app/static/js/admin_app.js`, `mobile/lib/core/storage/*`, `mobile/lib/core/network/*`, `mobile/lib/core/config/api_config.dart`, `mobile/web/index.html`, `mobile/web/goon-webpush.js`, `mobile/android/app/src/main/AndroidManifest.xml`.
2. **Database & PostgreSQL:** `app/core/database.py`, `app/api/hod.py` (`PG-001`), `app/engines/attendance_engine.py`, `app/engines/timetable_engine.py`, `app/api/principal.py` (`PERF-N1-001/002`), `app/services/principal_export_service.py`, `scripts/migrate_sqlite_to_postgres.py`.
3. **Attendance Logic:** `app/api/faculty_sessions.py` (`P1-OD-500`), `mobile/lib/faculty/screens/faculty_class_advisor_entry_screen.dart` (`P1-BATCH-001`).
4. **Mobile Build & UI Polish:** `mobile/android/app/build.gradle.kts`, `hod_dashboard_screen.dart`, `student_dashboard_screen.dart`, `app/static/css/admin_style.css`, `app/templates/admin_panel.html`.
5. **Tests & Audit Docs:** `tests/test_*.py`, `mobile/test/*.dart`, `audit_report/**`.

## 4. Tests to Run Immediately After Merge
```powershell
# 1. Core Python suite (SQLite)
pytest -rs -q --ignore=tests/test_admin_attendance_order.py --ignore=tests/test_admin_notification_center.py

# 2. Flutter unit tests
cd mobile
flutter test test/api_config_release_test.dart test/legacy_token_purge_test.dart test/unmarked_attendance_entry_test.dart

# 3. Production readiness gate (against target env vars)
ENVIRONMENT=production python scripts/verify_prod_readiness.py

# 4. Staging smoke test (read-only first, then --write on synthetic class)
python scripts/smoke_test.py
```

## 5. Rollback Plan
1. **Code rollback:** `git revert -m 1 <merge-commit-sha>` and redeploy the previous known-good bundle.
2. **Database rollback:** Revert `DATABASE_URL` to the immutable pre-migration SQLite backup (`E:\backups\attendance_system-<stamp>.db`, SHA-256 verified) **only if no new production writes exist**; otherwise restore the managed PostgreSQL point-in-time snapshot.
3. **Verify recovery:** Confirm `/health` returns `200`, Admin login/refresh/logout works, and Faculty attendance submission succeeds.

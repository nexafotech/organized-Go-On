# Next Steps for Owner — Reviewing, Merging & Launching `v2.3.1-rc3`

**Pilot-tools release candidate:** `release/v2.3.1-pilot-tools` (based on `release/v2.3.1-clean` / `v2.3.1-rc2`, **local annotated tag `v2.3.1-rc3`**)
**Clean release branch:** `release/v2.3.1-clean` (2 commits above `6e497d3`: `bcc6a59` + `728eb75`, **local annotated tag `v2.3.1-rc2`**)
**Full audit branch (preserved):** `audit/fix-v2.2.21` (local annotated tag `audit-complete-v2.3.1` + Pass 15 commits `bc734ee`, `d51cf4e`)
**External audit archive (copied, originals untouched):** `E:\originalam_audit_archive\` (`3` PDFs + `232` evidence files)

Nothing has been pushed, merged, deployed, published, or rotated.

---

## 1. Review the Clean Release Branch (Local)

```powershell
# Inspect the single squashed commit summary
git show --stat release/v2.3.1-clean

# Review the code-only diff (excluding audit_report/)
git diff 6e497d3..release/v2.3.1-clean -- . ':!audit_report/'

# Confirm code parity between release/v2.3.1-clean and audit/fix-v2.2.21 (must be empty)
git diff release/v2.3.1-clean audit/fix-v2.2.21 -- . ':!audit_report/'
```

---

## 2. Decide on Your Uncommitted Files Before Merging

Read [UNCOMMITTED_REPORT.md](file:///E:/originalam/audit_report/UNCOMMITTED_REPORT.md) before touching your working tree in `E:\originalam`:
- **5 class `(a)` mobile product/test files** (`faculty_attendance_entry_screen.dart`, `batch_photo_picker_dialog.dart`, `pubspec.yaml`, and 2 test files) — save as a patch or commit on a separate feature branch if you want to keep them.
- **6 deleted `client/models/face_recognition/*` files** — confirm intentional (server-only inference) or restore them.
- **Do NOT commit** APKs (`release/*.apk`, `client/downloads/*.apk`), `mobile/android/build/`, or `go-on twstws report/REPORT.pdf` (`34 MB`).

---

## 3. Merge `release/v2.3.1-clean` Into Your Main Branch (When Ready)

Replace `<YOUR_MAIN_BRANCH>` (e.g., `main` or `master`):

```powershell
# Recommended: work in a clean checkout or after stashing/saving your uncommitted files
git checkout <YOUR_MAIN_BRANCH>
git merge --no-ff release/v2.3.1-pilot-tools -m "Merge release/v2.3.1-pilot-tools (v2.3.1-rc3)"

# Optional fast post-merge check
python -m pytest -m "not institutional" -q
cd mobile; flutter analyze; flutter test
```

*(Pass 15 fixed deterministic PostgreSQL pagination `ORDER BY` across all 6 paginated queries, verifying `513 passed, 3 skipped` on both SQLite and PostgreSQL 16.2. Pass 16 added pilot tooling — `scripts/pilot_photo_eval.py`, `audit_report/PHOTO_PILOT_PROTOCOL.md`, `scripts/pilot_daily_report.py`, `audit_report/PILOT_CHECKLIST.md` — and rehearsed the SQLite→PostgreSQL 16.2 migration on a disposable copy: `31` tables / `20,954` rows in `4.336 s`, `0` count mismatches, `0` key-SHA256 mismatches, `smoke_test.py` `25/25`, `post_deploy_check.py` `12/12`.)*

---

## 4. Owner-Only Actions Required Before Public Launch

All code-side audit work is complete (`25/28` defects fixed & verified). Complete these steps yourself before opening GO-ON to all college users:

1. **`SEC-001` — Rotate `SECRET_KEY`:** Set a new cryptographically random `SECRET_KEY` (`≥ 32` characters) in Catalyst / production environment variables. Never commit or print it.
2. **`SEC-002` — Provision Persistent PostgreSQL (`DATABASE_URL`):** Attach a managed PostgreSQL database in production (never run live traffic on `/tmp/attendance_system.db`). Migrate using `scripts/migrate_sqlite_to_postgres.py` following `docs/POSTGRES_MIGRATION_AND_ROLLBACK.md`, and verify row counts and checksums.
3. **`SEC-003` — Rotate Previously Exposed Credentials:** Regenerate Firebase Admin SDK service-account keys, VAPID keys, and any real passwords that appeared in the 4 previously tracked files (already removed from Git tracking and `.gitignore`d).
4. **Set Production Environment Variables:** Follow the env-var table in `README.md` (`SECRET_KEY`, `DATABASE_URL`, `CSRF_TRUSTED_ORIGINS`, `ENVIRONMENT=production`, Firebase/VAPID vars) and verify with `python scripts/verify_prod_readiness.py`.
5. **Create & Back Up Official Android Release Keystore:** Follow [SIGNING_GUIDE.md](file:///E:/originalam/audit_report/SIGNING_GUIDE.md) (`keytool` placeholders, untracked `mobile/android/key.properties`, **2 independent backups**), then build with `GOON_REQUIRE_RELEASE_SIGNING=true flutter build apk --release --dart-define=GOON_ENV=production` and verify with `apksigner verify --print-certs`.
6. **Deploy to Staging & Run Smoke Test:** Deploy to staging first and run `python scripts/smoke_test.py --write` (env-var driven) per [LAUNCH_RUNBOOK.md](file:///E:/originalam/audit_report/LAUNCH_RUNBOOK.md).
7. **Run Classroom Photo Pilot & 1–2 Week Department Pilot:** Follow [PHOTO_PILOT_PROTOCOL.md](file:///E:/originalam_release_wt/audit_report/PHOTO_PILOT_PROTOCOL.md) (evaluate with `scripts/pilot_photo_eval.py`) and [PILOT_CHECKLIST.md](file:///E:/originalam_release_wt/audit_report/PILOT_CHECKLIST.md) (monitor daily with `scripts/pilot_daily_report.py`).
8. **Monitor First 48 Hours Post-Launch:** Run `scripts/post_deploy_check.py` regularly and follow rollback thresholds/commands in [FIRST_48_HOURS.md](file:///E:/originalam/audit_report/FIRST_48_HOURS.md).

---

## 5. Pre-Existing Docs Note (Non-Blocking Info)

During the Pass 14 hygiene scan on `release/v2.3.1-clean`, **0 secrets, 0 keystores, and 0 PII hits** were found in `audit_report/` or code/env files. Note that **older pre-audit repo docs** under `docs/` (`CLASS1_STUDENT_ONBOARDING.md`, `CLASS2_STUDENT_ONBOARDING.md`, `DATA_RECONCILIATION_AUDIT.md`, `DEVELOPER_SETUP_AND_HANDOFF.md`, `docs/audit/*`, etc.) and pre-existing tracked large binaries (`models/face_recognition/*`, `dist/go-On-latest.apk`, `release/go-On-latest.apk`, `tools/cloudflared.exe`, `tools/ngrok.exe`) were untouched from base `6e497d3` — consider scrubbing/moving those in a separate repo-cleanup task if you ever make the repo public.

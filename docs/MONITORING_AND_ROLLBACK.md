# GO-ON Post-Launch 72-Hour Monitoring & Rollback Plan

**Applies to:** GO-ON `v2.3.x` (FastAPI + Zoho Catalyst AppSail backend, Managed PostgreSQL 16, Flutter Web, Android pilot APK — see [`docs/OWNER_ACTIONS.md`](./OWNER_ACTIONS.md) for iOS exclusions).  
**Automated probe:** `python scripts/post_launch_watch.py <base_url>` (plus optional role env vars; never prints secrets).

---

## 1. First 72 Hours: What to Watch

Check the automated watcher every **15 minutes** during active college hours (08:00–17:00 IST) on Day 1–3, plus Zoho Catalyst AppSail metrics/logs and PostgreSQL connection/disk telemetry:

| Metric | How to Measure | Healthy Baseline | Warning Threshold (Investigate Within 15m) | Rollback Trigger Threshold |
|---|---|---|---|---|
| **1. Login failure rate** | AppSail access logs (`POST /api/v1/auth/login` HTTP `401`/`429`) + `scripts/post_deploy_check.py --log-file` | `< 3%` of login attempts (typos only) | `5% – 10%` over 15 min, or `1` synthetic probe login fails | **`> 15%`** over 15 min **OR** **2 consecutive** `post_launch_watch.py` / valid test-account login failures |
| **2. HTTP 5xx error rate** | Catalyst AppSail HTTP metrics + `/health` & `/health/ready` (`post_launch_watch.py`) | `0%` sustained (`< 0.1%` transient) | `0.2% – 0.5%` in 15 min OR single traceback in logs | **`> 0.5%`** sustained for 10 min **OR** **any unhandled `500` blocking attendance submission / PDF export** **OR** `/health/ready != 200` for `> 2` min |
| **3. Face-match false rejects** | Batch-photo pilot feedback (`scripts/pilot_photo_eval.py`) + faculty reporting `recognised=0` on clear enrolled photos | `< 5%` missed clear faces; **`0` false accepts** | `5% – 10%` missed clear faces, or `FACE_ENGINE` degrades to headless fallback | **`> 15%`** false rejects across `>= 3` sessions **OR** **any single false accept** (wrong student marked Present) |
| **4. Account lockouts** | DB/audit log count of `423 Locked` / 6-attempt lockouts (`auth.py` 15-min window) | `0 – 2` isolated lockouts/day | `>= 5` distinct users locked out inside 1 hour | **`>= 15` distinct users locked out in 30 min** (indicates clock skew, proxy IP collapse, or credential-stuffing/misconfiguration) |
| **5. Notification delivery** | FCM + Web Push logs + `scripts/pilot_daily_report.py` push error counts (`push_failures`) | `>= 98%` token accept rate; `0` crashes | `2% – 10%` delivery errors or stale FCM key warnings | **`> 20%`** push delivery errors across active device tokens **OR** Admin broadcast endpoint `5xx` |
| **6. TLS certificate expiry & SPKI pin validity** | `scripts/post_launch_watch.py https://goonapi.catalystappsail.in` + `./scripts/check_pins_live.sh` daily check | `>= 30` days remaining; live leaf matches `GOON_SPKI_PINS` | **`< 30` days** remaining to `notAfter` (prepare rotation APK immediately per `docs/CERT_PINNING.md`) | **`< 7` days** remaining without new pinned APK live **OR** live SPKI pin mismatch (`CERT_PIN_MISMATCH` blocking mobile clients) |

---

## 2. Decision Authority (Who Decides)

Do **not** wait for consensus meetings during an active class-hour outage:

| Role | Decision Scope | Escalation SLA |
|---|---|---|
| **Principal / Institution Owner (Release Owner)** | Authorizes **Production Go/No-Go**, **APK Rollback / Emergency Pull**, and **Full Platform Rollback** to prior release; signs off on campus-wide communication. | Immediate (`<= 10` min) |
| **Engineering / Deployment Lead (Technical IC)** | Executes **Backend AppSail Rollback** autonomously if `5xx > 0.5%`, `/health/ready` stays down `> 2` min, or any DB/data-integrity bug occurs; advises Owner on DB restore vs hotfix. | Autonomous for backend P1; notifies Owner within `5` min |
| **Department Pilot Coordinator (HOD)** | Triggers **Pilot Pause** (switches affected department back to manual entry or temporary paper backup) if false rejects `> 15%` or **`>= 1` false accept** occurs; notifies Engineering Lead immediately. | Immediate during lecture hours |

**Tie-breaker rule:** If data integrity (wrong student marked Present or attendance disappearing after submit) is in doubt, **pause batch-photo / revert immediately first, investigate second**.

---

## 3. Exact Rollback Procedures

### A. Backend Rollback (Zoho Catalyst AppSail)
1. **Promote last known-good AppSail deployment:**
   - In **Zoho Catalyst Console → AppSail → `goonapi` → Deployments**, select the previous verified green deployment and click **Rollback / Promote**.
2. **Verify environment variables remain intact:**
   - Confirm `ENVIRONMENT=production`, `DATABASE_URL`, `SECRET_KEY`, `TRUSTED_ORIGINS`, `ALLOW_MOCK_FACE_ENGINE=false`, and rotated `FIREBASE_*` / `VAPID_*` keys did not revert to stale defaults.
3. **Verify recovery immediately:**
   ```bash
   python scripts/post_launch_watch.py https://goonapi.catalystappsail.in --max-ms 3000
   ```
   Confirm `/health`, `/health/ready`, and role logins return `PASS`.

### B. Database Rollback (PostgreSQL 16 via `scripts/restore_db.sh`)
> **CRITICAL SAFETY RULE:** Never blindly overwrite a production database that has already recorded live post-launch attendance without first taking an emergency safety dump of the current state.

1. **Take an immediate pre-rollback snapshot of the current database** (preserving any attendance marked since launch):
   ```bash
   ./scripts/backup_db.sh "$DATABASE_URL" ./tmp_emergency_backups/pre_rollback_$(date -u +%Y%m%dT%H%M%SZ).dump
   ```
2. **Scenario 1 — Cutover failed BEFORE real attendance traffic** (or schema/migration corruption blocking startup):
   - Point a staging/temporary DB or clean target database URL at `TARGET_DB_URL` and restore the verified pre-cutover dump produced before deploy:
     ```bash
     ./scripts/restore_db.sh <pre_cutover_dump.dump> "$TARGET_DB_URL" --i-know-this-is-prod
     ```
   - `restore_db.sh` verifies `<dump>.sha256` automatically, runs `pg_restore --clean --if-exists --no-owner --no-privileges --exit-on-error`, and checks non-empty counts + zero orphan foreign keys on `users`, `students`, `attendance_records`, and `class_sessions`.
   - Update `DATABASE_URL` in Catalyst AppSail (or promote the prior snapshot in your managed PostgreSQL provider console) and restart AppSail.
3. **Scenario 2 — Partial failure AFTER live attendance was already submitted:**
   - Keep the current PostgreSQL database online on the rolled-back AppSail revision if schema is compatible; **only** use full snapshot restore after exporting/reconciling post-launch `attendance_records` from the emergency dump taken in Step 1.

### C. Android APK Rollback / Pin Recovery
Android never downgrades `versionCode` in place (`adb install` / PackageInstaller rejects lower `versionCode`). Therefore APK rollback is always **halt distribution + ship forward hotfix**:

1. **Stop the bad rollout in Super Admin Console (`/admin` → App Updates):**
   - Deactivate / delete the faulty APK release entry and ensure `is_mandatory=false` so remaining users are no longer prompted to install it.
2. **If clients can still reach the API (functional/UI bug, TLS pins valid):**
   - Re-publish the prior known-good codebase bumped to `versionCode + 1` via `./scripts/build_release_apk.sh` (signed with the **same permanent release keystore**) and upload it in `/admin` → **App Updates** (`is_mandatory=true` if critical).
3. **If TLS SPKI pins broke on deployed APKs (`CERT_PIN_MISMATCH`):**
   - Deployed APKs cannot fetch `/app-updates` over a mismatched pin. Follow **`docs/CERT_PINNING.md` Section 5 (Manual Out-of-Band Recovery Procedure)**:
     1. Run `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"` with the new live leaf pin + an owned backup pin.
     2. Bump `versionCode` in `mobile/pubspec.yaml` and rebuild with `./scripts/build_release_apk.sh` (same release keystore so Android updates cleanly in place without data loss).
     3. Distribute the signed `app-release.apk` + SHA-256 checksum out-of-band via campus web portal / MDM / staff channels, then mirror it in `/admin` → **App Updates** once recovered.
4. **Broadcast clear instructions to staff/students:**
   - If rolling back face-recognition features, instruct Faculty/HODs via official staff channel to use **Manual Attendance / Class Advisor entry** until the hotfix APK is installed.

# GO-ON `v2.3.3` (`2.3.3+45`) Staged Rollout & Rollback Plan

**Applies to:** Branch `release/v2.3.3-final` (`2.3.3+45`), Web + Admin Console + Android Pilot APK (`release_artifacts/v2.3.3/SUPER_ADMIN_UPDATE_ENTRY.md`), backed by [`docs/MONITORING_AND_ROLLBACK.md`](./MONITORING_AND_ROLLBACK.md) and [`docs/NOTIF_PROD_DEPLOY_PLAN.md`](./NOTIF_PROD_DEPLOY_PLAN.md).

---

## MANDATORY HARD GATE BEFORE STAGE 1 (BLOCKER — DO NOT SKIP)

> **HARD GATE:** **Deploy backend+web to `go-on-backend-50047625121.development.catalystappsail.in`, then rerun the Step 1.3 multi-role notification/push parity check against that real host with real Dev VAPID keys and Dev test accounts, and confirm `/health` and `/openapi.json` report `v2.3.3` before proceeding.**

Execution requirements for clearing Gate 0:
1. Deploy `release/v2.3.3-final` AppSail (`backend`) + synced `client/` (`web`) onto `go-on-backend-50047625121.development.catalystappsail.in` with real Dev `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, and `VAPID_CLAIMS_EMAIL` env vars.
2. Confirm `GET https://go-on-backend-50047625121.development.catalystappsail.in/health` reports `"version": "2.3.3"` and `/openapi.json` reports `"2.3.3"` alongside WP2 routes (`/api/v1/admin/notifications/departments`, `/api/v1/admin/notifications/outbox/{batch_id}`).
3. Execute Step 1.3 across Admin, Principal, HOD, Faculty, and Student Dev test accounts confirming `DB unread = API unread = UI badge`, `Push Delivery Accepted` attempted/accepted counts with zero duplicates, and active `goon-webpush-sw.js` (no stale `firebase-messaging-sw.js`).
4. Confirm [`scripts/release_preflight.py`](../scripts/release_preflight.py) `--live` exits `0` (`VERDICT: GO`) and signed `v2.3.3+45` APK `file_size_bytes`, `sha256_checksum`, and `download_url` are populated in [`release_artifacts/v2.3.3/SUPER_ADMIN_UPDATE_ENTRY.md`](../release_artifacts/v2.3.3/SUPER_ADMIN_UPDATE_ENTRY.md).

---

## 1. Staged Rollout Sequence (`>= 24` Hours Between Stages)

### Stage 1 — Test / Pilot Audience (Silent Pre-Flight Publish)
- **Super Admin Entry:** `version_name="2.3.3"`, `version_code=45`, `min_supported_version_code=1`, `is_mandatory=false`, `send_notifications=false`.
- **Scope:** Verified QA + Faculty/Student pilot cohort installs `go-on-v2.3.3.apk` (alongside deployed `2.3.3` backend + `client/` Web portal).
- **Mandatory Wait:** Observe **minimum 24 hours** before advancing to Stage 2.

### Stage 2 — Broad Campus Rollout (All Users)
- **Prerequisite:** Stage 1 passes >= 24h watch with `0` stop triggers fired.
- **Super Admin Entry:** `version_name="2.3.3"`, `version_code=45`, `min_supported_version_code=1`, `is_mandatory=false`, `send_notifications=true`.
- **Scope:** All Android + Web users receive update prompt / push notification without hard-blocking older clients yet.
- **Mandatory Wait:** Observe **minimum 24 hours** covering active class hours (`08:00–17:00 IST`) before considering Stage 3.

### Stage 3 — Minimum Supported Version Enforcement *(Owner Explicit Decision Only)*
- **Prerequisite:** Stage 2 passes >= 24h clean AND Owner explicitly approves retiring older client builds.
- **Super Admin Entry:** Raise `min_supported_version_code` (e.g. `45`), `is_mandatory=true`, `send_notifications=false` (avoid duplicate notification blast).

---

## 2. What to Watch During Each 24-Hour Stage Window

Run automated health probes every **15 minutes** during active class hours (`08:00–17:00 IST`) and review dashboard/log telemetry:

```bash
python scripts/post_launch_watch.py https://goonapi.catalystappsail.in --max-ms 3000
```

| Signal | Where Checked | Healthy Target |
|---|---|---|
| **Synthetic Health & Auth Probe** | `scripts/post_launch_watch.py` (`/health`, `/health/ready`, env role logins) | `100%` PASS, response `< 3000` ms |
| **Login Failure Rate** | AppSail access logs (`POST /api/v1/auth/login` HTTP `401`/`429`) & `post_deploy_check.py` | `< 3%` (typos only); `0` synthetic probe failures |
| **HTTP `5xx` Error Rate** | Catalyst AppSail HTTP logs + `/health/ready` | `0%` sustained (`< 0.1%` transient) |
| **Push Acceptance Rate** | `push_delivery_jobs` (`ACCEPTED` vs `FAILED`/`EXPIRED`), FCM logs, Super Admin banner | `>= 98%` active-subscription acceptance; `0` duplicate pushes per job |
| **Notification Count Mismatches** | Cross-portal UI checks vs `GET /api/v1/notifications/unread-count` & `notification_logs` | `0` mismatches (`DB unread == API unread == UI badge` across all 5 roles) |
| **App / Web Crashes & Lockouts** | Mobile crash reports, browser console errors, `423 Locked` audit counts | `0` startup/attendance crashes; `<= 2` isolated lockouts/day |

---

## 3. Numeric Stop / Rollback Triggers

Halt promotion to the next stage **immediately** and execute rollback if **any** threshold below occurs (aligned with [`docs/MONITORING_AND_ROLLBACK.md`](./MONITORING_AND_ROLLBACK.md)):

| Metric | Numeric Stop / Rollback Trigger |
|---|---|
| **Login failure rate** | **`> 15%`** over `15` min **OR** **`2` consecutive** `post_launch_watch.py` / valid test-account login failures |
| **HTTP `5xx` error rate** | **`> 0.5%`** sustained for `10` min **OR** **any unhandled `500`** blocking attendance submission / PDF export **OR** `/health/ready != 200` for **`> 2` min** |
| **Face-match accuracy** | **`> 15%`** false rejects across **`>= 3` sessions** **OR** **`>= 1` false accept** (wrong student marked Present) |
| **Account lockouts** | **`>= 15`** distinct users locked out within **`30` min** |
| **Push & notification integrity** | **`> 20%`** push delivery error rate across active subscriptions/tokens, Admin broadcast `5xx`, duplicate pushes on single dispatch, **OR** verified unread-count / inbox mismatch across portals |
| **Crashes / Pin / TLS failure** | **`>= 1` reproducible crash** blocking login or attendance entry, `CERT_PIN_MISMATCH` blocking live traffic, **OR** `< 7` days remaining before leaf cert expiry without new pinned APK live |

---

## 4. Exact Rollback Procedure (From [`docs/MONITORING_AND_ROLLBACK.md`](./MONITORING_AND_ROLLBACK.md))

1. **Backend Rollback (Zoho Catalyst AppSail — Engineering Lead, SLA `<= 5` min notice):**
   - In **Zoho Catalyst Console → AppSail → `goonapi` → Deployments**, promote/rollback to the previous verified deployment and confirm `ENVIRONMENT=production`, `DATABASE_URL`, `SECRET_KEY`, `TRUSTED_ORIGINS`/`CSRF_TRUSTED_ORIGINS`, `ALLOW_MOCK_FACE_ENGINE=false`, and `FIREBASE_*` / `VAPID_*` vars remain intact.
   - Verify recovery immediately: `python scripts/post_launch_watch.py https://goonapi.catalystappsail.in --max-ms 3000`.
2. **Database Safety & Rollback (`scripts/restore_db.sh`):**
   - Take an immediate safety dump of current PostgreSQL state before any restore:
     `./scripts/backup_db.sh "$DATABASE_URL" ./tmp_emergency_backups/pre_rollback_$(date -u +%Y%m%dT%H%M%SZ).dump`
   - **Before live writes:** Restore pre-cutover dump via `./scripts/restore_db.sh <pre_cutover_dump.dump> "$TARGET_DB_URL" --i-know-this-is-prod`.
   - **After live attendance writes:** Keep current PostgreSQL online with rolled-back AppSail revision when schema-compatible, or reconcile post-launch `attendance_records` from the safety dump before restoring; never blindly drop `push_delivery_jobs` or `notification_logs`.
3. **Android APK & Web Client Rollback:**
   - Immediately unpublish / disable the `v2.3.3+45` release entry in `/admin` → **App Updates** (`is_mandatory=false`) — Android rejects `versionCode` downgrades, so ship any emergency fix forward as `versionCode + 1` signed with the **same permanent release keystore**.
   - If TLS SPKI pins broke (`CERT_PIN_MISMATCH`), follow `docs/CERT_PINNING.md` out-of-band APK distribution (`check_pins_live.sh` + `versionCode + 1` rebuild + portal/MDM/staff link).
   - For Web, re-deploy the prior verified `client/` bundle if client regressions occur.

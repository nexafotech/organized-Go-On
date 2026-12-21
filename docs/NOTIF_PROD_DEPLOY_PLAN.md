# GO-ON Production Notification, Web Push & Admin UI Deployment Plan (`WP1`–`WP4`)

This plan covers deploying the `fix/web-notifications-bulkimport-ui` hardening work (`WP1`–`WP4`) into **Zoho Catalyst AppSail**, **Catalyst Web Client**, and **Managed PostgreSQL** without modifying live production secrets or discarding valid notification history.

> **Version note:** Code on `fix/web-notifications-bulkimport-ui` keeps `2.3.2+44` pending owner decision on whether to cut a new patch version before building release APKs. The prior `1e7bbb4` `TEST_REPORT.md` snapshot and any APK built prior to these changes are **STALE** and must be rebuilt/re-verified after merging.

---

## 1. Required Zoho Catalyst AppSail Environment Variables

Configure these keys in **Catalyst Console -> AppSail -> Environment Variables** before deploying backend code (never commit values or bundle `secrets/` into `deploy_bundle.zip`):

| Variable | Required Setting in Production | Purpose |
|---|---|---|
| `ENVIRONMENT` | `production` | Activates fail-fast startup checks (`validate_production_configuration()`), HSTS, `Secure` cookies, enforcing CSP, and strict VAPID fail-fast. |
| `SECRET_KEY` | Random high-entropy string (`>= 32` chars) | JWT signing key (must not use dev default). |
| `DATABASE_URL` | `postgresql+psycopg2://<user>:<pass>@<host>:5432/<db>?sslmode=require` | Persistent managed PostgreSQL (never `/tmp` SQLite). |
| `VAPID_PRIVATE_KEY` | Rotated EC P-256 PEM string (newlines or `\n`-escaped) | Satisfies both `app/core/vapid_config.py` (`VAPID_PRIVATE_KEY_PEM` / `VAPID_PRIVATE_KEY`) and `scripts/verify_prod_readiness.py` (`VAPID_CONFIG`). |
| `VAPID_PUBLIC_KEY` | Matching URL-safe base64 X9.62 VAPID public key | Returned to Web browsers via `GET /api/v1/notifications/web-push/vapid-public-key`. |
| `VAPID_CLAIMS_EMAIL` | `mailto:<ops-or-admin-email>` | `sub` claim included in RFC 8292 VAPID JWT headers (`defaults` to `mailto:admin@go-on.edu` if omitted). |
| `CSRF_TRUSTED_ORIGINS` | Exact comma-separated HTTPS web origins | Enables same-origin admin POST/PUT/DELETE CSRF verification. |
| `CORS_ORIGINS` | Exact comma-separated HTTPS web origins | Browser API access from production Web domain. |
| `ALLOW_MOCK_FACE_ENGINE` | `false` | Ensures strict face recognition checks fail loudly if models/runtimes are absent. |
| `FIREBASE_CREDENTIALS_JSON` | Rotated Firebase Admin SDK service account JSON | Native Android FCM delivery (`device_tokens`). |

> **Bundle safety warning:** Do **not** include `secrets/vapid_private_key.pem` or any `*firebase-adminsdk*.json` inside deployment zip scripts (`scripts/prepare_appsail_bundle.py`, `scripts/build_deployment_bundle.py`). When `ENVIRONMENT=production`, `app/core/vapid_config.py` raises `RuntimeError` on startup if `VAPID_PRIVATE_KEY_PEM`/`VAPID_PRIVATE_KEY` + `VAPID_PUBLIC_KEY` (or explicit external key paths) are missing, rather than silently regenerating ephemeral keys that invalidate existing browser subscriptions.

---

## 2. Database Schema & Non-Destructive Notification Policy

1. **Snapshot first (mandatory):**
   ```bash
   ./scripts/backup_db.sh --out-dir ./backups
   ```
   Verify the generated `.sha256` sidecar file before any schema or cutover operation (see [`docs/POSTGRES_MIGRATION_AND_ROLLBACK.md`](./POSTGRES_MIGRATION_AND_ROLLBACK.md)).
2. **Schema additions (`WP2`):**
   - App startup `init_db()` (`app/core/database.py`) creates table **`push_delivery_jobs`** (`PushDeliveryJob`) and index **`ix_push_jobs_status_next` (`status`, `next_attempt_at`)** cleanly and idempotently.
   - Because `init_db()` runs during FastAPI lifespan startup, ensure the PostgreSQL role configured in `DATABASE_URL` has `CREATE TABLE` / `CREATE INDEX` privileges during rollout (or apply DDL first in staging rehearsal).
3. **Non-destructive history invariant:**
   - Do **not** delete existing `notification_logs` rows during rollout.
   - `NotificationService.get_user_notification_counts(db, user_id)` defensively treats `is_read IS NULL` as unread and strictly filters `is_deleted == False OR is_deleted IS NULL` so legacy rows stay accounted for without migration risk.

---

## 3. Flutter Web CDN-Free Build, Client Sync & Service Worker Rollout

### Build Flutter Web (Zero CDN Dependencies)
```bash
cd mobile
flutter build web --release \
  --no-web-resources-cdn \
  --dart-define=GOON_ENV=production
```

### Sync `mobile/build/web` vs `client/`
- `app/main.py` serves `mobile/build/web/` at `/` inside AppSail (`StaticFiles(..., html=True)`), while `catalyst.json` declares `"client": { "source": "client" }` for Catalyst Web Client hosting.
- If production web traffic uses Catalyst Client Hosting (`client/`), copy the freshly built `mobile/build/web/*` artifacts into `client/` before deploying **and verify `client/firebase-messaging-sw.js` matches the WP2 self-unregistering shim** (`mobile/web/firebase-messaging-sw.js`) — **never** deploy an older `client/firebase-messaging-sw.js` containing legacy Firebase config or conflicting SW scopes.

### Service Worker Unification & Cache Bypass Behavior
- **Canonical Push Service Worker:** `goon-webpush-sw.js` (`CACHE_NAME = 'goon-webpush-v2'`), registered by `mobile/web/goon-webpush.js?v=2.2.2` with `updateViaCache: 'none'`.
- **Legacy SW Cleanup:** On startup, `goon-webpush.js` actively unregisters any old `/firebase-messaging-sw.js` registration, and `firebase-messaging-sw.js` itself calls `self.registration.unregister()` + reloads clients on activate so stale browser tabs clear automatically.
- **Admin Console Asset Cache Busting:** `app/templates/admin_panel.html` appends `?v=20261221-wp3b` to `/static/css/admin_style.css` and loads updated `/static/js/admin_app.js` cleanly.
- **Cache Header Note (`app/main.py`):** `/`, `/index.html`, `/flutter_bootstrap.js`, `/flutter_service_worker.js`, `/main.dart.js`, `/version.json`, and `/api/*` carry `Cache-Control: no-cache, no-store, must-revalidate`; `/goon-webpush-sw.js` relies on standard browser SW byte comparison (`updateViaCache: 'none'`) and `/goon-webpush.js?v=2.2.2` uses versioned query params.

---

## 4. Ordered Deployment & Live Verification Checklist

1. Confirm Catalyst AppSail env vars from Section 1 and run:
   ```bash
   ENVIRONMENT=production python scripts/verify_prod_readiness.py --strict-face-engine
   ```
2. Back up database (`./scripts/backup_db.sh`), build CDN-free Flutter Web bundle, and sync `mobile/build/web/*` -> `client/` if deploying Catalyst client hosting.
3. Deploy AppSail (`catalyst deploy --only appsail`) and Catalyst client if applicable (`catalyst deploy --only client`).
4. Verify live health & readiness:
   - `GET /health` -> `200 OK`
   - `GET /health/ready` -> `200 OK` (`database: connected`, strict face engine active)
   - `GET /api/v1/notifications/web-push/vapid-public-key` -> `200 OK` returning expected public key
5. Browser verification on staging/production (using designated test accounts only):
   - **Notification counts (`WP1`):** In `/admin`, confirm `#unreadTicketsBadge` reflects open support tickets independently of `#unreadNotificationsBadge` / `#headerNotifBadge` / `#adminInboxUnreadBadge`. Open two tabs of the same portal user, mark 1 notification read in Tab 1, and confirm Tab 2 badge updates via `BroadcastChannel('goon_notifications_sync')` (no truncation to `20` or `50`).
   - **Web Push & Outbox (`WP2`):** Grant browser notification permission, verify `POST /api/v1/notifications/web-push/subscribe` succeeds (`is_active=True`), send a targeted broadcast (`DEPARTMENT` or test `USER`) from Admin Notification Center, verify `/api/v1/admin/notifications/outbox/{batch_id}` transitions to accepted (`Push Delivery Accepted`), confirm exactly **one** notification popup appears (atomic outbox claim), and verify zero `firebase-messaging-sw.js` registrations remain in DevTools -> Application -> Service Workers.
   - **Bulk Import Center (`WP3`):** Open `/admin#bulk-import` in Dark & Light modes across desktop (`1366x768`) and mobile (`390x844`) viewports; confirm balanced 2-column desktop / 1-column mobile layout and zero horizontal scroll (`scrollWidth <= clientWidth`).

---

## 5. Rollback Procedure (Zero Data Loss)

1. **Revert application version:** Promote the previous known-good Catalyst AppSail revision and previous `client/` static build if needed.
2. **Pause outbound Web Push if a push regression occurs:** Clear/unset push scheduling toggles via `/admin` -> Notification Settings rather than dropping tables.
3. **Database safety:** Keep `push_delivery_jobs` and `notification_logs` intact during rollback (`is_deleted` / status rows preserve audit history). Do **not** restore over live attendance writes without taking an intervening PostgreSQL dump first (see [`docs/POSTGRES_MIGRATION_AND_ROLLBACK.md`](./POSTGRES_MIGRATION_AND_ROLLBACK.md)).

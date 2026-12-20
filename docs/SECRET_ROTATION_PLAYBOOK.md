# GO-ON Secret Rotation & Account Reset Playbook

> **Zero Secrets Policy:** Never paste real keys, passwords, JWTs, or database URLs into documentation, chat logs, or Git history. Record only completion dates, operator names, and status in [`docs/SECRET_ROTATION_LOG.md`](./SECRET_ROTATION_LOG.md).

---

## 1. Exact Rotation Order

Rotate credentials in this sequence before turning public traffic onto `v2.3.2`:

### Step 1 — Generate & Configure a New `SECRET_KEY`
1. Generate a fresh cryptographically random key (`>= 32` characters, never commit):
   ```bash
   python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
   ```
2. Store it only in the Catalyst / production environment variable store (`SECRET_KEY`).
   - All previously signed JWTs immediately stop validating once the backend restarts with the new `SECRET_KEY`.

### Step 2 — Rotate Firebase Admin SDK Credentials
1. Open Google Cloud Console / Firebase Project Settings -> **Service accounts**.
2. Create a new private key for the Firebase Admin SDK service account.
3. Configure `FIREBASE_CREDENTIALS_JSON` (or the mounted untracked path outside the repository) in Catalyst production environment variables.
4. **Revoke/Delete** the old service account key ID in Google Cloud IAM so leaked keys from earlier history become permanently useless.
5. In Google Cloud **APIs & Services -> Credentials**, verify any Firebase Web/Android client API key (`AIza...`) is restricted to your exact Android package name + release SHA-1 fingerprint and allowed web origins.

### Step 3 — Rotate Web Push VAPID Keys
1. Generate a fresh P-256 ECDSA VAPID keypair (using `py_vapid` / `vapid --gen` in a disposable shell; do not save private keys inside the repo).
2. Set `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, and `VAPID_SUBJECT` (`mailto:admin@<your-domain>`) in Catalyst production environment variables.
3. Note: existing browser push subscriptions will automatically re-subscribe against the new public key on next dashboard load.

### Step 4 — Rotate PostgreSQL Database Password (`DATABASE_URL`)
1. Rotate the PostgreSQL application role password in your managed database console (never SQLite `/tmp/attendance_system.db`).
2. Update `DATABASE_URL` (`postgresql+psycopg://<user>:<new_pass>@<host>:5432/<db>?sslmode=require`) in Catalyst production environment variables only.
3. Re-verify connectivity cleanly via [`scripts/verify_prod_readiness.py`](../scripts/verify_prod_readiness.py).

### Step 5 — Force Password Change & Revoke Sessions for All Previously Exposed / Seeded Accounts
Run [`scripts/force_password_reset.py`](../scripts/force_password_reset.py) against the target database. It defaults to `--dry-run` so you can verify exact target usernames before applying.

1. Put the affected usernames (from the old credential exports / seeded defaults) into a temporary untracked file outside the repo (one username per line, no passwords), **or** pass `--usernames`:
   ```bash
   # Dry-run first (makes zero DB writes)
   DATABASE_URL="postgresql+psycopg://..." \
     python3 scripts/force_password_reset.py --file /path/outside/repo/reset_accounts.txt

   # Apply revocation + mandatory password rotation
   DATABASE_URL="postgresql+psycopg://..." \
     python3 scripts/force_password_reset.py --file /path/outside/repo/reset_accounts.txt --apply
   ```
2. What `--apply` sets atomically on every matched `User`:
   - `force_password_change = True` (user is blocked from protected endpoints until they set a new password)
   - `session_token = "REVOKED"` (immediately rejected with HTTP `401` by `get_current_user`)
   - `password_changed_at = <current UTC timestamp>` (rejects any token issued prior to cutover)
3. Delete the temporary username list file if no longer needed (it never contains passwords).

### Step 6 — Restart Backend & Verify Cutover
1. Restart/deploy the Catalyst AppSail service so new `SECRET_KEY`, Firebase, VAPID, and `DATABASE_URL` values take effect.
2. Confirm:
   - Old JWT Bearer token returns HTTP `401`.
   - Logging in to a reset account returns `"force_password_change": true` and forces password replacement before portal access.
   - `GET /health` and `scripts/post_launch_watch.py` report healthy status.

### Step 7 — Review History & Sign Off
1. Follow [`docs/HISTORY_SCRUB_PLAN.md`](./HISTORY_SCRUB_PLAN.md) if earlier Git commits are ever mirrored publicly.
2. Record completion dates and operator sign-off in [`docs/SECRET_ROTATION_LOG.md`](./docs/SECRET_ROTATION_LOG.md) (no secret values).
3. Run `python3 scripts/release_preflight.py` — confirm the `Rotation` gate passes (`[PASS] Rotation: ...`).

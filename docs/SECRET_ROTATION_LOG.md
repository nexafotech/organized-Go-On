# GO-ON Secret Rotation Sign-Off Log

> Fill in dates (`YYYY-MM-DD`), operator names, and final status (`ROTATED` / `DONE`) once each rotation step is completed.
> **NEVER record secret values, passwords, tokens, key strings, or DB URLs in this file.**
> `scripts/release_preflight.py` requires at least one signed-off completed row (not `PENDING`) before returning `GO`.

| Item | Verification / Reference (No Secret Values) | Date (YYYY-MM-DD) | Completed By | Status |
|---|---|---|---|---|
| `SECRET_KEY` (>= 32 chars random) | Set in Catalyst production env; old tokens rejected (401) | YYYY-MM-DD | PENDING | PENDING |
| Firebase Admin SDK key (`FIREBASE_CREDENTIALS_JSON`) | New JSON key generated; old key deleted in GCP IAM | YYYY-MM-DD | PENDING | PENDING |
| Web Push VAPID keypair (`VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY`) | Fresh keypair configured in Catalyst production env | YYYY-MM-DD | PENDING | PENDING |
| Managed PostgreSQL `DATABASE_URL` credentials | DB user password rotated; verified with `verify_prod_readiness.py` | YYYY-MM-DD | PENDING | PENDING |
| Previously exported / seeded user accounts | `force_password_reset.py --apply` executed; all matched sessions revoked | YYYY-MM-DD | PENDING | PENDING |
| Development backend `admin` account password (hardcoded in historical `scripts/publish_release_live.py` @ `99a051a`, `c153f07`) | Rotate `admin` password on `https://go-on-backend-50047625121.development.catalystappsail.in` (rotate first, scrub Git history second per `docs/HISTORY_SCRUB_PLAN.md`); revoke active sessions | YYYY-MM-DD | PENDING | PENDING |

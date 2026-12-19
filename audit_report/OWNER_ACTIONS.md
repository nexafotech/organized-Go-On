# GO-ON Owner Actions Required Before Production (`audit/fix-v2.2.21`)

> **Policy:** No secret values, private keys, or credential contents are stored in this document.

## 1. Rotate & Purge Tracked Secrets (`SEC-003`)
The following 4 files were removed from Git tracking (`git rm --cached`) and added to `.gitignore`, **without deleting them from disk or rewriting Git history**:
- `GO_ON_MASTER_CREDENTIALS_2026.csv`
- `GO_ON_MASTER_CREDENTIALS_2026.xlsx`
- `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`
- `secrets/vapid_public_key.txt`

**Required Owner Actions:**
1. Rotate the Firebase Admin SDK service account key in Firebase Console and revoke the old key ID.
2. Rotate institutional passwords exported in `GO_ON_MASTER_CREDENTIALS_2026.*` (force password reset on next login).
3. If this repository is shared or pushed to any remote, purge those paths from Git history using `git filter-repo` (owner decision; not run automatically).
4. Delete or move local plaintext exports into an encrypted password manager / vault.

## 2. Configure Production Environment Secrets (`SEC-001` & `SEC-002`)
`app-config.json` no longer hardcodes `SECRET_KEY` or an ephemeral `/tmp` `DATABASE_URL`. `app/core/config.py` now **fails fast at startup** if `ENVIRONMENT=production` is missing either variable or uses `/tmp/` SQLite.

**Required Owner Actions in Zoho Catalyst AppSail:**
1. Set `SECRET_KEY` to a freshly generated 64-hex random string (`python -c "import secrets; print(secrets.token_hex(32))"`).
2. Rotate the previously hardcoded staging `SECRET_KEY` removed from `scripts/deploy_appsail_python.py:76` (now read via `GOON_STAGING_SECRET_KEY` / `SECRET_KEY` env var) and purge/rewrite history if shared externally.
3. Provision a persistent managed database (PostgreSQL / MySQL / Catalyst DataStore) and set `DATABASE_URL` via Catalyst environment variables.
4. Inject Firebase Admin SDK credentials via `FIREBASE_CREDENTIALS_JSON` or `FIREBASE_CREDENTIALS_PATH` env var (never committed).
5. Set `FACE_MODEL_BASE_URL` to your HTTPS model mirror hosting `manifest.json`, `det_10g.onnx`, and `w600k_r50.onnx.part00..03` (unless deploying a custom container image with `models/face_recognition/`). `.catalystignore` excludes `models/**` (`182 MB`), `lib/cv2`, `lib/onnxruntime*`, and `audit_report*` so the Catalyst CLI upload stays `~62 MB` zipped while `requirements.txt` installs `opencv-python-headless` and `onnxruntime` during container build. (If uploading `backups/deploy_bundle.zip` via `build_deployment_bundle.py`, `lib/onnxruntime` is bundled and Pillow+NumPy handle image decode/alignment cleanly within `~73 MB`.)

## 3. Release APK Signing (`mobile/android/key.properties`)
Provide an untracked `E:\originalam\mobile\android\key.properties` (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`) and set `GOON_REQUIRE_RELEASE_SIGNING=true` in release CI pipelines.

## 4. Empty-Session Completion Policy (`LOGIC-001`)
`POST /api/v1/faculty/sessions/{id}/complete` now rejects completing a session with `0` marked records unless `?force_empty=true` is passed. Confirm this policy matches your college rules.

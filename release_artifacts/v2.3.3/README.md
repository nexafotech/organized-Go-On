# GO-ON `v2.3.3` (`2.3.3+45`) Release Package

**Status Summary:**
- **Web Bundle (`mobile/build/web/` & `client/`):** **BUILT & VERIFIED** (`flutter build web --release --no-web-resources-cdn --dart-define=GOON_ENV=production`, `95/95` SHA-256 parity match). See [`MANIFEST.json`](./MANIFEST.json) & [`WEB_SHA256SUMS.txt`](./WEB_SHA256SUMS.txt).
- **Android Signed Release APK:** **NOT BUILT (`RELEASE BUILD BLOCKED`)** — real `GOON_SPKI_PINS` and an outside-repo production release keystore are owner-only prerequisites not present in this environment.
- **iOS `.ipa`:** **Pending Codemagic** (no macOS/Xcode toolchain on Windows).

---

## Package Contents
- [`TEST_REPORT.md`](./TEST_REPORT.md) — Exact suite commands, `0` non-institutional failures (`639` Flutter, `591` SQLite, `591` PostgreSQL 16.2, `67` script tests), SQLite + PostgreSQL 16 institutional DB-copy comparison, and SHA-256 log checksums.
- [`logs/`](./logs/) — Captured raw outputs from `flutter analyze`, `flutter test`, SQLite, PostgreSQL 16.2, script modules, and synthetic institutional suites.
- [`MANIFEST.json`](./MANIFEST.json) & [`WEB_SHA256SUMS.txt`](./WEB_SHA256SUMS.txt) — Web bundle build metadata (`2.3.3+45`, `30f674b`) and SHA-256 checksums across `mobile/build/web/` and `client/`.
- [`RELEASE_NOTES.md`](./RELEASE_NOTES.md) — End-user facing summary for `v2.3.3`.
- [`SUPER_ADMIN_UPDATE_ENTRY.md`](./SUPER_ADMIN_UPDATE_ENTRY.md) — Exact `/admin` → App Updates Stage 1 / Stage 2 / Stage 3 field entries (`file_size_bytes`, `sha256_checksum`, `download_url` left as `FILL_AFTER_APK_BUILD`).
- [`ios app version/`](./ios%20app%20version/) — iOS `2.3.3+45` metadata snapshot & Codemagic build instructions (**pending Codemagic**).

---

## Owner-Only Actions (Cannot Be Run Here)
1. **Supply `GOON_SPKI_PINS` & Permanent Android Keystore Outside Repo:** Obtain live primary + owned backup SPKI pins (`./scripts/check_pins_live.sh`) and configure outside-repo `key.properties` / `GOON_KEYSTORE_*` (`docs/KEYSTORE_GUIDE.md`, `docs/CERT_PINNING.md`).
2. **Build & Verify Signed Release APK:** Run `./scripts/build_release_apk.sh --dry-run`, confirm build (`./scripts/build_release_apk.sh --expected-tag v2.3.3` after Phase 4 merge/tagging), run `apksigner verify --print-certs` & `aapt dump badging`, and fill `file_size_bytes` / `sha256_checksum` / `download_url` in [`SUPER_ADMIN_UPDATE_ENTRY.md`](./SUPER_ADMIN_UPDATE_ENTRY.md).
3. **Rotate Production Secrets & Restrict Firebase Client Keys:** Rotate `SECRET_KEY`, Firebase Admin SDK JSON, `VAPID_PRIVATE_KEY` / `VAPID_PUBLIC_KEY` / `VAPID_CLAIMS_EMAIL`, and historical spreadsheet passwords; scrub shared Git history (`docs/HISTORY_SCRUB_PLAN.md`).
4. **Provision Managed PostgreSQL & Deploy AppSail + Synced `client/`:** Run backup + SQLite-to-PostgreSQL migration + remote restore drill, deploy `appsail` and synced `client/` bundle per `docs/NOTIF_PROD_DEPLOY_PLAN.md`, and complete deferred remote Dev check once WP1–WP4 is live on Dev.
5. **iOS Release Build:** Run Codemagic `flutter-ios-workflow` (with `GOON_SPKI_PINS` + Apple Developer profiles) after replacing placeholder `mobile/ios/Runner/GoogleService-Info.plist`.

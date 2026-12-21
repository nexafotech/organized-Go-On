# Super Admin App Updates Form Entry (`v2.3.3+45`)

Use **Super Admin Console → App Updates** (`#tab-app-updates` in [app/templates/admin_panel.html](../../app/templates/admin_panel.html)) or the endpoints in [app/api/admin_app_updates.py](../../app/api/admin_app_updates.py) after building and verifying the signed `v2.3.3+45` production APK with `./scripts/build_release_apk.sh`.

> **OWNER ACTION:** **Signed APK not yet built.** Populate `file_size_bytes`, `sha256_checksum`, and `download_url` ONLY from the real signed `app-release.apk` output produced after supplying `GOON_SPKI_PINS` and your permanent release keystore. Never publish a debug-signed or unpinned APK.

---

## Common Fixed Release Metadata (`AppRelease` / `PublishReleaseRequest` / `RegisterRemoteReleaseRequest`)

| Backend Field | UI Control / Source | Exact Value (`v2.3.3+45`) |
|---|---|---|
| `platform` | Hidden / JSON field | `"android"` |
| `package_name` | Parsed automatically from signed APK | `"com.aifaceattendance.mobile_app"` |
| `version_name` | Parsed from APK (`pubspec.yaml` `2.3.3+45`) | `"2.3.3"` |
| `version_code` | Parsed from APK (`pubspec.yaml` `2.3.3+45`) | `45` |
| `min_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `24`) | `24` |
| `target_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `36`) | `36` |
| `file_name` | Uploaded APK filename | `"go-on-v2.3.3.apk"` |
| `file_size_bytes` | Exact byte size of signed APK | `FILL_AFTER_APK_BUILD` |
| `sha256_checksum` | Lowercase 64-char hex SHA-256 digest of signed APK | `FILL_AFTER_APK_BUILD` |
| `download_url` | Server download path (`/api/v1/app-updates/download/id/{id}` or direct HTTPS URL) | `FILL_AFTER_APK_BUILD` |

### `release_notes` (`#apkReleaseNotes`)
```text
• Go-On Android v2.3.3 (Build 45) — Notifications, Reliability & Security Update
• Faster and more accurate notification unread counts synced across sessions
• Reliability and UI improvements across web & mobile portals
• Production security hardening and stability fixes
```

---

## Staged Rollout Entries (Execute in Order with 24h Observation Between Stages)

### Stage 1 — Test / Pilot Audience (Silent Pre-Flight Publish)
| Field | Exact Value | Notes |
|---|---|---|
| `min_supported_version_code` | `1` | Allows existing users to remain active during pilot checks |
| `is_mandatory` | `false` | Optional update only |
| `send_notifications` | `false` | Do **not** broadcast push notifications yet; share download/check with pilot testers only |
| `file_size_bytes` | `FILL_AFTER_APK_BUILD` | Populate from signed APK |
| `sha256_checksum` | `FILL_AFTER_APK_BUILD` | Populate from signed APK |
| `download_url` | `FILL_AFTER_APK_BUILD` | Auto-generated on upload or direct HTTPS URL |

### Stage 2 — Broad Campus Rollout (All Users)
| Field | Exact Value | Notes |
|---|---|---|
| `min_supported_version_code` | `1` | Non-blocking rollout while users upgrade organically |
| `is_mandatory` | `false` | Recommended non-blocking broad rollout for 24h stability window |
| `send_notifications` | `true` | Sends push notifications alerting active users that `v2.3.3` is available |
| `file_size_bytes` | `FILL_AFTER_APK_BUILD` | Same verified artifact from Stage 1 |
| `sha256_checksum` | `FILL_AFTER_APK_BUILD` | Same verified digest from Stage 1 |
| `download_url` | `FILL_AFTER_APK_BUILD` | Same verified URL from Stage 1 |

### Stage 3 — Minimum Supported Version Enforcement *(Optional — Owner Explicit Decision Only)*
> Execute **only** after Stage 2 has run smoothly for >= 24h with clean metrics (`docs/ROLLOUT_v2.3.3.md`).

| Field | Exact Value | Notes |
|---|---|---|
| `min_supported_version_code` | `45` *(or `44` if keeping `v2.3.2` active)* | Blocks builds below this `version_code` from continuing without upgrading |
| `is_mandatory` | `true` | Forces older builds to update to `v2.3.3+45` |
| `send_notifications` | `false` | Avoid duplicate broadcast blast if already notified in Stage 2 |
| `file_size_bytes` | `FILL_AFTER_APK_BUILD` | Same verified artifact |
| `sha256_checksum` | `FILL_AFTER_APK_BUILD` | Same verified digest |
| `download_url` | `FILL_AFTER_APK_BUILD` | Same verified URL |

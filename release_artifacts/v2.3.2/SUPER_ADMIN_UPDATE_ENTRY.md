# Super Admin App Updates Form Entry (`v2.3.2+44`)

Use **Super Admin Console → App Updates** (`#tab-app-updates` in [app/templates/admin_panel.html](../../app/templates/admin_panel.html)) or the backend endpoints in [app/api/admin_app_updates.py](../../app/api/admin_app_updates.py) after building the signed production APK with real pins and your permanent release keystore.

> **OWNER ACTION:** **Signed APK not built.** `sha256_checksum`, `file_size_bytes`, and hosted URL values below MUST be populated from the real signed `app-release.apk` output printed by `./scripts/build_release_apk.sh`. Never publish a debug or throwaway APK.

---

## 1. Exact Model / API Field Values (`AppRelease` / `PublishReleaseRequest` / `RegisterRemoteReleaseRequest`)

| Backend Field (`app_releases` / API) | UI Control / Source | Exact Value for `v2.3.2` |
|---|---|---|
| `platform` | Hidden / JSON field | `"android"` |
| `package_name` | Parsed automatically from signed APK | `"com.aifaceattendance.mobile_app"` |
| `version_name` | Parsed from APK (`pubspec.yaml` `2.3.2+44`) | `"2.3.2"` |
| `version_code` | Parsed from APK (`pubspec.yaml` `2.3.2+44`) | `44` |
| `min_supported_version_code` | API `PublishReleaseRequest` / `RegisterRemoteReleaseRequest` | `43` (allows soft in-app upgrade prompt from `v2.3.1+43`) or `44` (forces upgrade to `v2.3.2+44`) |
| `min_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `24`) | `24` *(column default `21`)* |
| `target_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `36`) | `36` *(column default `34`)* |
| `is_mandatory` | UI Checkbox `#apkIsMandatory` | `false` *(recommended for initial pilot)* or `true` *(recommended once production pinning is required for all devices)* |
| `send_notifications` | UI Checkbox `#apkSendNotifications` | `true` |
| `file_name` | Uploaded APK filename (`RegisterRemoteReleaseRequest` optional) | `"go-on-v2.3.2.apk"` *(or `"app-release.apk"`)* |
| `file_size_bytes` | Exact byte count of signed APK (`wc -c < app-release.apk`) | `PLACEHOLDER_EXACT_BYTE_SIZE` |
| `sha256_checksum` | Lowercase 64-char hex digest (`sha256sum app-release.apk`) | `PLACEHOLDER_64_CHAR_SHA256_HEX_FROM_REAL_SIGNED_APK` |
| `download_url` | Generated automatically on server publish as `/api/v1/app-updates/download/id/{id}` (or direct HTTPS URL if calling `/register-remote`) | `PLACEHOLDER_HTTPS_DOWNLOAD_URL_OR_SERVER_GENERATED` |

---

## 2. Exact Release Notes Text (`release_notes` / `#apkReleaseNotes`)

```text
• Go-On Android v2.3.2 (Build 44) — Security & Reliability Update
• Hardened sign-in response consistency and SPKI certificate pinning on production API connections
• Consistent app version reporting across mobile and web portals
• Background stability, backup verification, and performance improvements
```

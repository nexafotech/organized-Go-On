# GO-ON Client Firebase API Key Restriction Guide

Client Firebase API keys (`AIza...`) are embedded into mobile/web client bundles by design to identify the Firebase project, **not** as backend admin credentials. However, unrestricted client keys can be abused for unauthorized Firebase API quota usage or signup calls. Restrict every client key in **Google Cloud Console** before production launch.

> **Policy:** Key values are never printed in documentation. Only `file:line` references are listed below.

---

## 1. Client Key References Found in Repository Scan

| Location (`file:line`) | Firebase Project / Platform | Status / Classification | Restriction Required |
|---|---|---|---|
| `mobile/android/app/google-services.json:18` | `go-on-f0b90` / Android (`com.aifaceattendance.mobile_app`) | **Active Android client key** | **Restrict to Android apps** (`com.aifaceattendance.mobile_app` + release keystore SHA-1/SHA-256) |
| `mobile/ios/Runner/GoogleService-Info.plist:10` | `go-on-attendance` / iOS (`com.aifaceattendance.attendanceMarkerMobile`) | Simulated placeholder string in repo (`AIzaSyDevSimulated...`) | Replace with real `GoogleService-Info.plist` for `go-on-f0b90` before iOS build, then **restrict to iOS bundle ID** |
| `mobile/web/firebase-messaging-sw.js:6` | `go-on-attendance` / Web Service Worker | Simulated placeholder string in repo (`AIzaSyDevSimulated...`) | Replace with real web app config if Web FCM SDK is enabled, then **restrict by HTTP referrer** *(note: current Web Push uses VAPID directly via `WebPushService`)* |
| `client/firebase-messaging-sw.js:6` | `go-on-attendance` / Legacy Web Client Service Worker | Simulated placeholder string in repo (`AIzaSyDevSimulated...`) | Same as `mobile/web/firebase-messaging-sw.js:6`; retire or update & restrict by HTTP referrer |
| `scripts/generate_token_registration_results_and_pdf.py:43` | Prose explanation inside diagnostic report script | Benign documentation of the historical simulated placeholder | No live key present; no console restriction needed |

---

## 2. Exact Steps in Google Cloud Console

Open **Google Cloud Console -> APIs & Services -> Credentials** under Firebase project **`go-on-f0b90`** (`project_number: 319757090232`).

### A. Android Key (`mobile/android/app/google-services.json:18`)
1. Locate the Android API key created by Firebase (matching the key at `mobile/android/app/google-services.json:18`) and click **Edit API key**.
2. Under **Application restrictions**, select **Android apps**.
3. Click **Add an item** and enter:
   - **Package name:** `com.aifaceattendance.mobile_app`
   - **SHA-1 certificate fingerprint:** Copy the exact SHA-1 from your production release keystore:
     ```bash
     keytool -list -v -keystore /path/to/goon-release.jks -alias <YOUR_ALIAS> | grep SHA1
     ```
   *(Optionally add a second entry with the debug SHA-1 ONLY on a separate staging/dev key, never mix debug SHA-1 into the production key if avoidable.)*
4. Under **API restrictions**, select **Restrict key** and allow **only** the required Firebase client APIs:
   - **Firebase Cloud Messaging API**
   - **Firebase Installations API**
   - *(Remove any broad Google Cloud / Maps / Storage permissions if enabled.)*
5. Click **Save** and wait 2–5 minutes for propagation, then verify FCM token registration on a signed APK build.

### B. iOS Key (`mobile/ios/Runner/GoogleService-Info.plist:10` once provisioned for `go-on-f0b90`)
1. Edit the iOS API key in **APIs & Services -> Credentials**.
2. Under **Application restrictions**, select **iOS apps**.
3. Add bundle identifier: `com.aifaceattendance.attendanceMarkerMobile`.
4. Under **API restrictions**, restrict to **Firebase Cloud Messaging API** and **Firebase Installations API**.
5. Click **Save**.

### C. Web Browser Key (`mobile/web/firebase-messaging-sw.js:6`, `client/firebase-messaging-sw.js:6` if enabled)
1. Edit the Web API key in **APIs & Services -> Credentials**.
2. Under **Application restrictions**, select **Websites (HTTP referrers)**.
3. Add exact production web origins only (never `*`):
   - `https://go-on.nexafotech.com/*`
   - `https://goonapi.catalystappsail.in/*`
   - *(Plus your production Catalyst Web domain if hosted separately, e.g. `https://<prod-host>/*`.)*
4. Under **API restrictions**, restrict strictly to **Firebase Cloud Messaging API** and **Firebase Installations API**.
5. Click **Save**.

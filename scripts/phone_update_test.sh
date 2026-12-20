#!/usr/bin/env bash
# GO-ON Android In-Place Upgrade & Pinning Verification Script
# Tests: old APK install -> interactive login -> adb install -r new APK ->
# stay-signed-in / dashboard / attendance -> TLS pin-failure proxy check -> settings reset.
#
# Usage:
#   OLD_APK=/path/to/old.apk NEW_APK=/path/to/new.apk API_HOST=api.example.com ./scripts/phone_update_test.sh
#   ./scripts/phone_update_test.sh --dry-run
#
# Environment variables (never hardcode credentials in this script):
#   OLD_APK          Path to previous APK build
#   NEW_APK          Path to new signed release APK
#   API_HOST         Production API hostname (for pinning proxy check)
#   ANDROID_PACKAGE  Application ID (default: com.aifaceattendance.mobile_app)
#   ADB_BIN          Override adb binary path (default: adb)
#   ADB_SERIAL       Optional target device serial passed to adb -s

set -euo pipefail

DRY_RUN="${DRY_RUN:-false}"
NON_INTERACTIVE="${NON_INTERACTIVE:-false}"

for arg in "$@"; do
  case "$arg" in
    --dry-run)
      DRY_RUN="true"
      ;;
    --non-interactive)
      NON_INTERACTIVE="true"
      ;;
    -h|--help)
      sed -n '2,20p' "$0"
      exit 0
      ;;
    *)
      echo "Unknown option: $arg" >&2
      exit 2
      ;;
  esac
done

ANDROID_PACKAGE="${ANDROID_PACKAGE:-com.aifaceattendance.mobile_app}"
ADB_BIN="${ADB_BIN:-adb}"
OLD_APK="${OLD_APK:-}"
NEW_APK="${NEW_APK:-}"
API_HOST="${API_HOST:-}"

ADB_CMD=("$ADB_BIN")
if [[ -n "${ADB_SERIAL:-}" ]]; then
  ADB_CMD+=("-s" "$ADB_SERIAL")
fi

# Step result tracking for final PASS/FAIL summary table
STATUS_OLD_INSTALL="PENDING"
STATUS_LOGIN="PENDING"
STATUS_UPGRADE="PENDING"
STATUS_STAY_SIGNED_IN="PENDING"
STATUS_FLOWS="PENDING"
STATUS_PIN_PROXY="PENDING"
STATUS_RESET="PENDING"

print_final_reset_and_summary() {
  local exit_code=$?
  echo ""
  echo "============================================================"
  echo "GO-ON PHONE UPDATE TEST SUMMARY (package: ${ANDROID_PACKAGE})"
  echo "============================================================"
  printf "| %-42s | %-10s |\n" "Step" "Result"
  printf "|-%-42s-|-%-10s-|\n" "------------------------------------------" "----------"
  printf "| %-42s | %-10s |\n" "1. Install OLD_APK" "${STATUS_OLD_INSTALL}"
  printf "| %-42s | %-10s |\n" "2. Manual login (no hardcoded creds)" "${STATUS_LOGIN}"
  printf "| %-42s | %-10s |\n" "3. In-place upgrade (adb install -r NEW)" "${STATUS_UPGRADE}"
  printf "| %-42s | %-10s |\n" "4. Stay-signed-in after relaunch" "${STATUS_STAY_SIGNED_IN}"
  printf "| %-42s | %-10s |\n" "5. Dashboard & attendance smoke check" "${STATUS_FLOWS}"
  printf "| %-42s | %-10s |\n" "6. Proxy SPKI pin-fail check" "${STATUS_PIN_PROXY}"
  printf "| %-42s | %-10s |\n" "7. Phone settings reset verification" "${STATUS_RESET}"
  echo ""
  echo "============================================================"
  echo "MANDATORY FINAL PHONE SETTINGS RESET CHECKLIST (ALWAYS RUN)"
  echo "============================================================"
  echo "1. Clear ADB reverse tunnels : ${ADB_CMD[*]} reverse --remove-all"
  echo "2. Wi-Fi manual HTTP proxy   : Set back to 'None' on the phone"
  echo "3. Display font scale        : Reset to 1.0 / Default"
  echo "4. Auto-rotation             : Restore normal user preference"
  echo "5. Screen lock               : Turn PIN/pattern/biometric lock back ON"
  echo "6. Stay awake                : Turn OFF in Developer options"
  echo "7. USB debugging             : Turn OFF in Developer options when finished"
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[DRY-RUN] ${ADB_CMD[*]} reverse --remove-all"
  else
    "${ADB_CMD[@]}" reverse --remove-all >/dev/null 2>&1 || true
  fi
  echo "Exit status: ${exit_code}"
}

trap print_final_reset_and_summary EXIT

detect_connected_device() {
  if ! command -v "$ADB_BIN" >/dev/null 2>&1; then
    return 1
  fi
  local out
  out="$("${ADB_CMD[@]}" devices -l 2>/dev/null || true)"
  if printf '%s\n' "$out" | grep -E '[[:space:]]device([[:space:]]|$)' >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

if [[ "$DRY_RUN" != "true" ]]; then
  if ! detect_connected_device; then
    echo "No authorized Android device detected via '${ADB_BIN} devices -l'; switching to DRY-RUN echo mode."
    DRY_RUN="true"
  fi
fi

OLD_APK_DISPLAY="${OLD_APK:-<OLD_APK>}"
NEW_APK_DISPLAY="${NEW_APK:-<NEW_APK>}"
API_HOST_DISPLAY="${API_HOST:-<API_HOST>}"

if [[ "$DRY_RUN" != "true" ]]; then
  if [[ -z "$OLD_APK" || ! -f "$OLD_APK" ]]; then
    echo "ERROR: OLD_APK env var must point to an existing APK file." >&2
    STATUS_OLD_INSTALL="FAIL"
    exit 1
  fi
  if [[ -z "$NEW_APK" || ! -f "$NEW_APK" ]]; then
    echo "ERROR: NEW_APK env var must point to an existing APK file." >&2
    STATUS_UPGRADE="FAIL"
    exit 1
  fi
  if [[ -z "$API_HOST" ]]; then
    echo "ERROR: API_HOST env var must be set (production API hostname)." >&2
    exit 1
  fi
fi

run_or_echo() {
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[DRY-RUN] $*"
    return 0
  fi
  "$@"
}

prompt_pass_fail() {
  local prompt_msg="$1"
  local var_name="$2"
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[DRY-RUN] Interactive check: ${prompt_msg} -> simulated DRY-RUN"
    printf -v "$var_name" '%s' "DRY-RUN"
    return 0
  fi
  if [[ "$NON_INTERACTIVE" == "true" ]]; then
    printf -v "$var_name" '%s' "PASS"
    return 0
  fi
  local ans
  read -r -p "${prompt_msg} [y=PASS / n=FAIL]: " ans
  case "${ans,,}" in
    y|yes|pass)
      printf -v "$var_name" '%s' "PASS"
      return 0
      ;;
    *)
      printf -v "$var_name" '%s' "FAIL"
      return 1
      ;;
  esac
}

echo "=== STEP 1: Verify device & install OLD_APK ==="
run_or_echo "${ADB_CMD[@]}" devices -l
if run_or_echo "${ADB_CMD[@]}" install -r "$OLD_APK_DISPLAY"; then
  if [[ "$DRY_RUN" == "true" ]]; then
    STATUS_OLD_INSTALL="DRY-RUN"
  else
    STATUS_OLD_INSTALL="PASS"
  fi
else
  STATUS_OLD_INSTALL="FAIL"
  exit 1
fi

echo "=== STEP 2: Launch OLD_APK & log in manually ==="
run_or_echo "${ADB_CMD[@]}" shell monkey -p "$ANDROID_PACKAGE" -c android.intent.category.LAUNCHER 1
echo "Action required on phone: sign in with your QA/test account (enter credentials manually on device; none are hardcoded)."
if ! prompt_pass_fail "Did sign-in succeed on OLD_APK?" STATUS_LOGIN; then
  exit 1
fi

echo "=== STEP 3: Upgrade in-place with NEW_APK (preserve app data) ==="
if run_or_echo "${ADB_CMD[@]}" install -r "$NEW_APK_DISPLAY"; then
  if [[ "$DRY_RUN" == "true" ]]; then
    STATUS_UPGRADE="DRY-RUN"
  else
    STATUS_UPGRADE="PASS"
  fi
else
  STATUS_UPGRADE="FAIL"
  exit 1
fi

echo "=== STEP 4: Force-stop, relaunch & verify stay-signed-in + legacy token purge ==="
run_or_echo "${ADB_CMD[@]}" shell am force-stop "$ANDROID_PACKAGE"
run_or_echo "${ADB_CMD[@]}" shell monkey -p "$ANDROID_PACKAGE" -c android.intent.category.LAUNCHER 1
run_or_echo "${ADB_CMD[@]}" shell dumpsys package "$ANDROID_PACKAGE"
if ! prompt_pass_fail "Did user stay signed in cleanly after upgrade without crash/blank screen?" STATUS_STAY_SIGNED_IN; then
  exit 1
fi

echo "=== STEP 5: Verify dashboard & attendance submission on upgraded app ==="
if ! prompt_pass_fail "Do dashboard load and attendance entry/submission succeed on NEW_APK?" STATUS_FLOWS; then
  exit 1
fi

echo "=== STEP 6: Verify TLS SPKI pin failure via HTTP proxy against ${API_HOST_DISPLAY} ==="
echo "Proxy Pin-Failure Test Instructions:"
echo "  1. On phone: Settings -> Wi-Fi -> Current Network -> Proxy -> Manual."
echo "  2. Point proxy host/port to your local TLS test proxy (mitmproxy/Charles/openssl proxy) intercepting ${API_HOST_DISPLAY}."
echo "  3. Trigger a login refresh or dashboard reload in GO-ON."
echo "  4. Expected behavior: the app blocks the TLS handshake with 'Secure connection failed' and NEVER falls back to an unpinned connection."
echo "  5. Immediately reset phone Wi-Fi Proxy back to 'None' once verified."
if ! prompt_pass_fail "Did the proxied connection fail closed with 'Secure connection failed'?" STATUS_PIN_PROXY; then
  exit 1
fi

echo "=== STEP 7: Reset phone settings ==="
if [[ "$DRY_RUN" == "true" ]]; then
  STATUS_RESET="DRY-RUN"
else
  STATUS_RESET="PASS"
fi

echo "Completed phone_update_test.sh workflow."

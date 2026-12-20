#!/usr/bin/env bash
# Shared SPKI pin validator for Android and iOS release builds.
# Modes:
#   scripts/validate_spki_pins.sh            Validate GOON_SPKI_PINS from environment.
#   scripts/validate_spki_pins.sh --xcode    Validate during Xcode Release builds (decodes DART_DEFINES).

set -euo pipefail

XCODE_MODE=0
if [[ "${1:-}" == "--xcode" ]]; then
  XCODE_MODE=1
elif [[ -n "${1:-}" ]]; then
  echo "ERROR: Unknown argument: $1" >&2
  exit 2
fi

decode_b64() {
  local token="$1"
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import base64, sys; print(base64.b64decode(sys.argv[1]).decode("utf-8", errors="replace"))' "$token" 2>/dev/null || true
  elif command -v python >/dev/null 2>&1; then
    python -c 'import base64, sys; print(base64.b64decode(sys.argv[1]).decode("utf-8", errors="replace"))' "$token" 2>/dev/null || true
  else
    printf '%s' "$token" | base64 -d 2>/dev/null || printf '%s' "$token" | base64 -D 2>/dev/null || true
  fi
}

ENV_VALUE="${GOON_ENV:-production}"
PINS_VALUE="${GOON_SPKI_PINS:-}"

if (( XCODE_MODE == 1 )); then
  CONFIG_NAME="${CONFIGURATION:-Release}"
  if [[ "$CONFIG_NAME" != "Release" ]]; then
    echo "INFO: Skipping SPKI pin gate for non-Release Xcode configuration (${CONFIG_NAME})."
    exit 0
  fi

  if [[ -n "${DART_DEFINES:-}" ]]; then
    IFS=',' read -ra _DEFINES <<< "$DART_DEFINES"
    for _raw in "${_DEFINES[@]}"; do
      _decoded="$(decode_b64 "$_raw")"
      case "$_decoded" in
        GOON_ENV=*)
          ENV_VALUE="${_decoded#GOON_ENV=}"
          ;;
        GOON_SPKI_PINS=*)
          PINS_VALUE="${_decoded#GOON_SPKI_PINS=}"
          ;;
      esac
    done
  fi
fi

if [[ "$ENV_VALUE" != "production" ]]; then
  echo "INFO: Skipping SPKI pin gate for non-production GOON_ENV (${ENV_VALUE})."
  exit 0
fi

if [[ -z "${PINS_VALUE// }" ]]; then
  echo "ERROR: RELEASE BUILD BLOCKED: GOON_SPKI_PINS is required for production release builds." >&2
  echo "Pass --dart-define=GOON_SPKI_PINS=sha256/<primary>,sha256/<backup> or export GOON_SPKI_PINS." >&2
  exit 1
fi

if echo "$PINS_VALUE" | grep -qiE 'PLACEHOLDER|REPLACE|DUMMY|CHANGEME|TODO|EXAMPLE'; then
  echo "ERROR: RELEASE BUILD BLOCKED: GOON_SPKI_PINS contains placeholder values." >&2
  exit 1
fi

PIN_COUNT="$(
  {
    echo "$PINS_VALUE" \
      | tr ',; ' '\n' \
      | tr -d '\r' \
      | grep -E '^sha256//?[A-Za-z0-9+/=]{43,}$' \
      | sed 's|^sha256//|sha256/|' \
      | sort -u || true
  } | wc -l | tr -d ' '
)"
if (( PIN_COUNT < 2 )); then
  echo "ERROR: RELEASE BUILD BLOCKED: GOON_SPKI_PINS must contain at least 2 distinct valid sha256/<base64> pins (primary + backup). Found: ${PIN_COUNT}." >&2
  exit 1
fi

echo "PASS: ${PIN_COUNT} distinct valid SPKI pin(s) configured for production release."

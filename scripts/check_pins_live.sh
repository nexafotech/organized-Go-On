#!/usr/bin/env bash
# GO-ON Live TLS Certificate SPKI Pin Verifier
# Connects to a live HTTPS host via OpenSSL, computes SPKI SHA-256 hashes for
# the leaf certificate (and any returned intermediate certificates), checks leaf
# expiry (< 30 days warning), and fails unless at least one supplied pin matches
# the live leaf certificate (required because dart:io inspects only the leaf).
#
# Usage:
#   ./scripts/check_pins_live.sh <host[:port]> <pin1,pin2,...>

set -euo pipefail

if [[ $# -lt 2 || -z "${1:-}" || -z "${2:-}" ]]; then
  echo "Usage: $0 <host[:port]> <pin1,pin2,...>" >&2
  exit 2
fi

TARGET="$1"
RAW_PINS="$2"

if [[ "$TARGET" == *:* ]]; then
  HOST="${TARGET%%:*}"
  PORT="${TARGET##*:}"
else
  HOST="$TARGET"
  PORT="443"
fi

if ! command -v openssl >/dev/null 2>&1; then
  echo "ERROR: openssl is required to inspect live TLS certificates." >&2
  exit 2
fi

normalize_pin() {
  local p="$1"
  p="${p#"${p%%[![:space:]]*}"}"
  p="${p%"${p##*[![:space:]]}"}"
  if [[ "$p" == sha256/* || "$p" == SHA256/* ]]; then
    p="${p#sha256/}"
    p="${p#SHA256/}"
    # Only strip an extra '/' if caller wrote sha256//<44-char-base64> (length 45 with leading /),
    # never when the 44-char Base64 SHA-256 hash itself begins with '/'.
    if (( ${#p} == 45 )) && [[ "$p" == /* ]]; then
      p="${p#/}"
    fi
  fi
  printf '%s' "$p"
}

SUPPLIED_NORMALIZED=()
while IFS= read -r token; do
  norm="$(normalize_pin "$token")"
  if [[ -n "$norm" ]]; then
    SUPPLIED_NORMALIZED+=("$norm")
  fi
done < <(printf '%s\n' "$RAW_PINS" | tr ',;' '\n')

if (( ${#SUPPLIED_NORMALIZED[@]} == 0 )); then
  echo "ERROR: No pins provided." >&2
  exit 2
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

CHAIN_RAW="${TMP_DIR}/s_client_out.txt"
if ! MSYS_NO_PATHCONV=1 openssl s_client -showcerts -servername "$HOST" -connect "${HOST}:${PORT}" </dev/null >"$CHAIN_RAW" 2>"${TMP_DIR}/s_client_err.txt"; then
  if ! grep -q "BEGIN CERTIFICATE" "$CHAIN_RAW" 2>/dev/null; then
    echo "ERROR: Failed to retrieve TLS certificate chain from ${HOST}:${PORT}." >&2
    cat "${TMP_DIR}/s_client_err.txt" >&2 || true
    exit 1
  fi
fi

# Split certificates into chain_1.pem (leaf), chain_2.pem (intermediate #1), etc.
awk -v dir="$TMP_DIR" '
  /-----BEGIN CERTIFICATE-----/ { in_cert=1; idx++; out=sprintf("%s/chain_%d.pem", dir, idx) }
  in_cert { print > out }
  /-----END CERTIFICATE-----/ { in_cert=0; close(out) }
' "$CHAIN_RAW"

CERT_COUNT="$(ls -1 "${TMP_DIR}"/chain_*.pem 2>/dev/null | wc -l | tr -d ' ')"
if (( CERT_COUNT == 0 )); then
  echo "ERROR: No X.509 certificates returned by ${HOST}:${PORT}." >&2
  exit 1
fi

LEAF_PEM="${TMP_DIR}/chain_1.pem"
LEAF_SPKI="$(openssl x509 -pubkey -noout < "$LEAF_PEM" | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64 | tr -d '\r\n')"
LEAF_SUBJECT="$(openssl x509 -noout -subject < "$LEAF_PEM" | tr -d '\r\n')"
LEAF_ENDDATE="$(openssl x509 -noout -enddate < "$LEAF_PEM" | tr -d '\r\n')"

echo "Host: ${HOST}:${PORT}"
echo "Leaf: sha256/${LEAF_SPKI} (${LEAF_SUBJECT}; ${LEAF_ENDDATE})"

# Check expiration: warn if expired or expiring in < 30 days (2592000s)
if ! openssl x509 -noout -checkend 0 < "$LEAF_PEM" >/dev/null 2>&1; then
  echo "WARNING: Live leaf certificate for ${HOST}:${PORT} is EXPIRED (${LEAF_ENDDATE})!" >&2
elif ! openssl x509 -noout -checkend 2592000 < "$LEAF_PEM" >/dev/null 2>&1; then
  echo "WARNING: Live leaf certificate for ${HOST}:${PORT} expires in under 30 days (${LEAF_ENDDATE})!" >&2
fi

INTERMEDIATE_SPKIS=()
if (( CERT_COUNT > 1 )); then
  for ((i=2; i<=CERT_COUNT; i++)); do
    INT_PEM="${TMP_DIR}/chain_${i}.pem"
    INT_SPKI="$(openssl x509 -pubkey -noout < "$INT_PEM" | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64 | tr -d '\r\n')"
    INT_SUBJ="$(openssl x509 -noout -subject < "$INT_PEM" | tr -d '\r\n')"
    echo "Intermediate #$((i-1)): sha256/${INT_SPKI} (${INT_SUBJ})"
    INTERMEDIATE_SPKIS+=("$INT_SPKI")
  done
else
  echo "Intermediates: none returned in handshake chain."
fi

LEAF_MATCHED=0
INTERMEDIATE_MATCHED=0

for sup in "${SUPPLIED_NORMALIZED[@]}"; do
  if [[ "$sup" == "$LEAF_SPKI" ]]; then
    LEAF_MATCHED=1
  fi
  for int_spki in "${INTERMEDIATE_SPKIS[@]:-}"; do
    if [[ -n "$int_spki" && "$sup" == "$int_spki" ]]; then
      INTERMEDIATE_MATCHED=1
    fi
  done
done

if (( LEAF_MATCHED == 1 )); then
  echo "PASS: At least one supplied pin matches the live leaf certificate of ${HOST}:${PORT}."
  exit 0
fi

if (( INTERMEDIATE_MATCHED == 1 )); then
  echo "ERROR: Supplied pin matched an intermediate CA only, NOT the live leaf certificate of ${HOST}:${PORT}." >&2
  echo "ERROR: dart:io SecureSocket only inspects the leaf certificate on mobile; shipping without the live leaf pin will brick clients." >&2
else
  echo "ERROR: None of the supplied SPKI pins match the live leaf certificate (sha256/${LEAF_SPKI}) on ${HOST}:${PORT}." >&2
fi
exit 1

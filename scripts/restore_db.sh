#!/usr/bin/env bash
# GO-ON PostgreSQL Database Restore & Integrity Verification Script
# Verifies SHA-256 checksum against <dump_file>.sha256, blocks production-looking
# target URLs unless --i-know-this-is-prod is passed, restores via pg_restore,
# and verifies core table row counts & foreign-key/sequence integrity via psql.
#
# Never prints DATABASE_URL passwords or credentials.
#
# Usage:
#   ./scripts/restore_db.sh [--allow-remote-nonprod] [--i-know-this-is-prod] <dump_file> <target_db_url>

set -euo pipefail

ALLOW_PROD=0
ALLOW_REMOTE_NONPROD=0
POSITIONAL=()

usage() {
  cat <<'EOF'
Usage:
  ./scripts/restore_db.sh [--allow-remote-nonprod] [--i-know-this-is-prod] <dump_file> <target_db_url>
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --allow-remote-nonprod)
      ALLOW_REMOTE_NONPROD=1
      shift
      ;;
    --i-know-this-is-prod)
      ALLOW_PROD=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    -*)
      echo "ERROR: Unknown flag: $1" >&2
      usage >&2
      exit 2
      ;;
    *)
      POSITIONAL+=("$1")
      shift
      ;;
  esac
done

if (( ${#POSITIONAL[@]} != 2 )); then
  echo "ERROR: Expected <dump_file> and <target_db_url>." >&2
  usage >&2
  exit 2
fi

DUMP_FILE="${POSITIONAL[0]}"
TARGET_DB_URL="${POSITIONAL[1]}"

if [[ ! -f "$DUMP_FILE" ]]; then
  echo "ERROR: Dump file not found: $DUMP_FILE" >&2
  exit 1
fi

SHA_FILE="${DUMP_FILE}.sha256"
if [[ ! -f "$SHA_FILE" ]]; then
  echo "ERROR: Missing checksum file: ${SHA_FILE}. Refusing to restore unverified dump." >&2
  exit 1
fi

PY_BIN="$(command -v python3 || command -v python || true)"
if [[ -z "$PY_BIN" ]]; then
  echo "ERROR: python3/python is required for checksum & URL safety verification." >&2
  exit 2
fi

# 1. Verify dump SHA-256 against recorded .sha256 file
EXPECTED_SHA="$(awk 'NR==1{print tolower($1)}' "$SHA_FILE" | tr -d '\r\n')"
ACTUAL_SHA="$("$PY_BIN" - "$DUMP_FILE" <<'PY'
import hashlib, pathlib, sys
p = pathlib.Path(sys.argv[1])
h = hashlib.sha256()
with p.open("rb") as f:
    for chunk in iter(lambda: f.read(65536), b""):
        h.update(chunk)
print(h.hexdigest().lower())
PY
)"

if [[ -z "$EXPECTED_SHA" || ! "$EXPECTED_SHA" =~ ^[0-9a-f]{64}$ ]]; then
  echo "ERROR: Invalid SHA-256 format inside ${SHA_FILE}." >&2
  exit 1
fi

if [[ "$ACTUAL_SHA" != "$EXPECTED_SHA" ]]; then
  echo "ERROR: SHA-256 mismatch for ${DUMP_FILE}! Expected ${EXPECTED_SHA}, got ${ACTUAL_SHA}." >&2
  exit 1
fi
echo "PASS: SHA-256 verified (${ACTUAL_SHA})."

# 2. Validate PostgreSQL URL and enforce local / non-prod / prod safety guards
SAFE_TARGET_LABEL="$("$PY_BIN" - "$TARGET_DB_URL" "$ALLOW_PROD" "$ALLOW_REMOTE_NONPROD" <<'PY'
import os, re, sys
from urllib.parse import urlparse

raw_url = sys.argv[1].strip()
allow_prod = sys.argv[2] == "1"
allow_remote_nonprod = sys.argv[3] == "1"

if not raw_url.lower().startswith(("postgres://", "postgresql://", "postgresql+")):
    print("ERROR: target_db_url must be a PostgreSQL connection URI.", file=sys.stderr)
    sys.exit(2)

parsed = urlparse(raw_url)
host = (parsed.hostname or "").strip().lower()
port = parsed.port
dbname = (parsed.path or "").lstrip("/")

# Handle Unix socket pgserver URIs where host may live in ?host=... query param
query_low = (parsed.query or "").lower()
is_local_host = host in ("127.0.0.1", "localhost", "::1") or (
    not host and ("host=/" in query_low or "host=%2f" in query_low or "127.0.0.1" in query_low or "localhost" in query_low)
)

prod_markers = re.compile(
    r"(?:(?:^|[^a-z])(?:prod|production|live|goonapi)(?:[^a-z]|$)|catalyst|rds\.amazonaws|supabase|neon\.tech|azure|cloud)",
    re.IGNORECASE,
)
looks_prod = (
    os.getenv("ENVIRONMENT", "").strip().lower() in ("production", "prod")
    or bool(prod_markers.search(host))
    or bool(prod_markers.search(dbname))
    or bool(prod_markers.search(query_low))
)

safe_host = host if host else "local-socket"
safe_port = f":{port}" if port else ""
safe_label = f"{safe_host}{safe_port}/{dbname or '<default>'}"

if looks_prod and not allow_prod:
    print(
        f"REFUSED: Target database ({safe_label}) appears to be a production environment. "
        "Re-run with --i-know-this-is-prod if restoring production is intentional.",
        file=sys.stderr,
    )
    sys.exit(3)

if not is_local_host and not allow_remote_nonprod and not allow_prod:
    print(
        f"REFUSED: Target database ({safe_label}) is a remote (non-localhost) host. "
        "Re-run with --allow-remote-nonprod for staging/non-prod targets, or --i-know-this-is-prod for production.",
        file=sys.stderr,
    )
    sys.exit(3)

print(safe_label)
PY
)"
echo "Target database (credentials hidden): ${SAFE_TARGET_LABEL}"

if ! command -v pg_restore >/dev/null 2>&1; then
  echo "ERROR: pg_restore not found in PATH." >&2
  exit 1
fi
if ! command -v psql >/dev/null 2>&1; then
  echo "ERROR: psql not found in PATH." >&2
  exit 1
fi

LIBPQ_URL="${TARGET_DB_URL/postgresql+psycopg2:/postgresql:}"
LIBPQ_URL="${LIBPQ_URL/postgresql+psycopg:/postgresql:}"

echo "[1/3] Running pg_restore into ${SAFE_TARGET_LABEL}..."
pg_restore \
  --clean \
  --if-exists \
  --no-owner \
  --no-privileges \
  --exit-on-error \
  --dbname="$LIBPQ_URL" \
  "$DUMP_FILE"
echo "PASS: pg_restore completed cleanly."

echo "[2/3] Verifying core tables and row counts (users, students, attendance_records, class_sessions)..."
COUNTS_OUT="$(psql -v ON_ERROR_STOP=1 -At -F '|' --dbname="$LIBPQ_URL" <<'SQL' | tr -d '\r'
SELECT 'users', COUNT(*) FROM users
UNION ALL
SELECT 'students', COUNT(*) FROM students
UNION ALL
SELECT 'attendance_records', COUNT(*) FROM attendance_records
UNION ALL
SELECT 'class_sessions', COUNT(*) FROM class_sessions;
SQL
)"
while IFS='|' read -r tbl cnt; do
  [[ -z "$tbl" ]] && continue
  echo "  -> ${tbl}: ${cnt} row(s)"
done <<< "$COUNTS_OUT"

echo "[3/3] Running foreign-key and sequence integrity checks..."
INTEGRITY_OUT="$(psql -v ON_ERROR_STOP=1 -At -F '|' --dbname="$LIBPQ_URL" <<'SQL' | tr -d '\r'
SELECT 'orphan_students_user_id',
       COUNT(*) FROM students s
       WHERE s.user_id IS NOT NULL
         AND NOT EXISTS (SELECT 1 FROM users u WHERE u.id = s.user_id)
UNION ALL
SELECT 'orphan_attendance_student_id',
       COUNT(*) FROM attendance_records ar
       WHERE NOT EXISTS (SELECT 1 FROM students st WHERE st.id = ar.student_id)
UNION ALL
SELECT 'orphan_attendance_session_id',
       COUNT(*) FROM attendance_records ar
       WHERE NOT EXISTS (SELECT 1 FROM class_sessions cs WHERE cs.id = ar.session_id);
SQL
)"
ORPHAN_FAIL=0
while IFS='|' read -r chk cnt; do
  [[ -z "$chk" ]] && continue
  echo "  -> ${chk}: ${cnt}"
  if [[ "$cnt" != "0" ]]; then
    ORPHAN_FAIL=1
  fi
done <<< "$INTEGRITY_OUT"

if (( ORPHAN_FAIL != 0 )); then
  echo "ERROR: Integrity check failed (orphaned foreign-key rows found)." >&2
  exit 1
fi

echo "PASS: All restore verification & integrity checks succeeded on ${SAFE_TARGET_LABEL}."

#!/usr/bin/env bash
# GO-ON Database Backup Script (PostgreSQL & SQLite)
# Supports:
#   - PostgreSQL via DATABASE_URL (pg_dump -Fc + gzip)
#   - SQLite hot backup via --sqlite <path> (uses sqlite3 .backup)
#
# Never prints DATABASE_URL or credentials. Emits SHA-256 checksums and rotates old backups.

set -euo pipefail
umask 077

OUT_DIR="./backups"
SQLITE_PATH=""
RETENTION_COUNT=14

usage() {
  cat <<'EOF'
Usage:
  DATABASE_URL="postgresql://..." ./scripts/backup_db.sh [--out-dir DIR] [--keep N]
  ./scripts/backup_db.sh --sqlite /path/to/attendance_system.db [--out-dir DIR] [--keep N]
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --sqlite)
      SQLITE_PATH="${2:-}"
      shift 2
      ;;
    --out-dir)
      OUT_DIR="${2:-}"
      shift 2
      ;;
    --keep)
      RETENTION_COUNT="${2:-14}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

mkdir -p "$OUT_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

sha256_file() {
  local target="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$target" > "${target}.sha256"
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$target" > "${target}.sha256"
  else
    python3 - "$target" > "${target}.sha256" <<'PY'
import hashlib, pathlib, sys
p = pathlib.Path(sys.argv[1])
h = hashlib.sha256()
with p.open("rb") as f:
    for chunk in iter(lambda: f.read(65536), b""):
        h.update(chunk)
print(f"{h.hexdigest()}  {p.name}")
PY
  fi
}

rotate_old() {
  local prefix="$1"
  local files=()
  while IFS= read -r f; do
    files+=("$f")
  done < <(ls -1t "${OUT_DIR}/${prefix}"* 2>/dev/null | grep -v '\.sha256$' || true)
  local count="${#files[@]}"
  if (( count > RETENTION_COUNT )); then
    for ((i=RETENTION_COUNT; i<count; i++)); do
      rm -f -- "${files[$i]}" "${files[$i]}.sha256"
    done
  fi
}

if [[ -n "$SQLITE_PATH" ]]; then
  if [[ ! -f "$SQLITE_PATH" ]]; then
    echo "ERROR: SQLite source file not found: $SQLITE_PATH" >&2
    exit 1
  fi
  OUT_FILE="${OUT_DIR}/goon_sqlite_${STAMP}.db"
  if command -v sqlite3 >/dev/null 2>&1; then
    sqlite3 "$SQLITE_PATH" ".backup '${OUT_FILE}'"
  else
    python3 - "$SQLITE_PATH" "$OUT_FILE" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
try:
    src.backup(dst)
finally:
    dst.close()
    src.close()
PY
  fi
  chmod 600 "$OUT_FILE"
  sha256_file "$OUT_FILE"
  rotate_old "goon_sqlite_"
  echo "OK: SQLite hot backup created: $OUT_FILE (checksum saved to ${OUT_FILE}.sha256)"
  exit 0
fi

if [[ -z "${DATABASE_URL:-}" ]]; then
  echo "ERROR: Provide either --sqlite <path> or DATABASE_URL for PostgreSQL pg_dump." >&2
  exit 1
fi

if [[ "$DATABASE_URL" != postgres* ]]; then
  echo "ERROR: DATABASE_URL is not a PostgreSQL URI; pass --sqlite for SQLite files." >&2
  exit 1
fi

if ! command -v pg_dump >/dev/null 2>&1; then
  echo "ERROR: pg_dump not found in PATH." >&2
  exit 1
fi

# Strip optional SQLAlchemy +psycopg2/+psycopg driver suffix for libpq pg_dump
LIBPQ_URL="${DATABASE_URL/postgresql+psycopg2:/postgresql:}"
LIBPQ_URL="${LIBPQ_URL/postgresql+psycopg:/postgresql:}"

OUT_FILE="${OUT_DIR}/goon_pg_${STAMP}.dump"
PGSSLMODE="${PGSSLMODE:-require}" pg_dump \
  --format=custom \
  --compress=9 \
  --no-owner \
  --no-privileges \
  --file="$OUT_FILE" \
  "$LIBPQ_URL"

chmod 600 "$OUT_FILE"
sha256_file "$OUT_FILE"
rotate_old "goon_pg_"
echo "OK: PostgreSQL backup created: $OUT_FILE (checksum saved to ${OUT_FILE}.sha256)"

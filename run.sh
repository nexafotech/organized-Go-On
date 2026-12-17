#!/bin/bash
set -e
export HOST="${HOST:-0.0.0.0}"
export PORT="${X_ZOHO_CATALYST_LISTEN_PORT:-${PORT:-8000}}"
echo "[AppSail] Starting go-On application on port ${PORT}..."
exec python main.py

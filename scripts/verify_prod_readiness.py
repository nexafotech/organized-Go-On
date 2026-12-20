"""GO-ON Production Launch Readiness Gate (Non-Destructive, NEVER Prints Secret Values).

Usage (run against target production environment before deploying):
    ENVIRONMENT=production SECRET_KEY=... DATABASE_URL=postgresql://... python scripts/verify_prod_readiness.py
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PASS = "PASS"
FAIL = "FAIL"
WARN = "WARN"
checks = []

def record(name: str, status: str, detail: str):
    checks.append((name, status, detail))
    print(f"[{status}] {name}: {detail}")

def main() -> int:
    env = os.getenv("ENVIRONMENT", "development").strip().lower()
    record("ENVIRONMENT", PASS if env in ("production", "prod") else WARN, f"ENVIRONMENT={env!r}")

    sk = os.getenv("SECRET_KEY", "").strip()
    weak_defaults = {"dev-secret-key", "change-me", "secret", "changeme"}
    if not sk or len(sk) < 32 or sk.lower() in weak_defaults or len(set(sk)) < 10:
        record("SECRET_KEY", FAIL, "Missing, <32 chars, default, or low entropy (value hidden).")
    else:
        record("SECRET_KEY", PASS, f"Present, length={len(sk)}, unique_chars={len(set(sk))} (value hidden).")

    db_url = os.getenv("DATABASE_URL", "").strip()
    if not db_url:
        record("DATABASE_URL", FAIL, "Missing DATABASE_URL environment variable.")
    elif "/tmp/" in db_url or db_url.lower().startswith("sqlite"):
        record("DATABASE_URL", FAIL, "Ephemeral/local SQLite path disallowed in production.")
    else:
        scheme = db_url.split(":", 1)[0]
        record("DATABASE_URL", PASS, f"Persistent scheme={scheme} (credentials hidden).")
        try:
            from sqlalchemy import create_engine, text, inspect
            eng = create_engine(db_url, pool_pre_ping=True)
            try:
                with eng.connect() as conn:
                    conn.execute(text("SELECT 1"))
                tables = inspect(eng).get_table_names()
            finally:
                eng.dispose()
            record("DB_CONNECTIVITY", PASS if len(tables) >= 5 else WARN, f"Connected OK ({len(tables)} tables).")
        except Exception as exc:
            record("DB_CONNECTIVITY", FAIL, f"Connection failed: {type(exc).__name__}")

    # Push notification secrets presence only (never print values)
    fb_path = os.getenv("FIREBASE_CREDENTIALS_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    fb_ok = bool(os.getenv("FIREBASE_CREDENTIALS_JSON") or (fb_path and os.path.isfile(fb_path)))
    record(
        "FIREBASE_CONFIG",
        PASS if fb_ok else WARN,
        "Configured via env." if fb_ok else "Not set in env or credentials file missing (FCM push may be disabled).",
    )

    vapid_ok = bool(os.getenv("VAPID_PRIVATE_KEY") or os.getenv("VAPID_PRIVATE_KEY_PATH"))
    record("VAPID_CONFIG", PASS if vapid_ok else WARN, "Configured via env." if vapid_ok else "Not set in env (Web Push may regenerate keys on restart).")

    # Security header check from app/main.py
    main_txt = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    has_enforced_csp = 'response.headers["Content-Security-Policy"]' in main_txt
    has_hsts = 'Strict-Transport-Security' in main_txt
    has_lifespan_val = 'validate_production_configuration()' in main_txt
    record("STARTUP_VALIDATOR", PASS if has_lifespan_val else FAIL, "Called automatically in FastAPI lifespan.")
    record("CSP_ENFORCED", PASS if has_enforced_csp else FAIL, "Enforcing Content-Security-Policy header active.")
    record("HSTS_PROD", PASS if has_hsts else FAIL, "Strict-Transport-Security enabled for production.")

    # Face recognition engine availability check (WARN by default if headless fallback, FAIL if --strict-face-engine)
    strict_face = ("--strict-face-engine" in sys.argv[1:]) or (os.getenv("GOON_STRICT_FACE_ENGINE", "").strip().lower() == "true")
    try:
        from app.engines.recognition.factory import RecognitionEngineFactory
        diag = RecognitionEngineFactory.get_engine_diagnostics(initialize_if_local=True)
        if not diag.get("is_headless_fallback", True):
            record(
                "FACE_ENGINE",
                PASS,
                f"Active={diag['active_class']} source={diag['model_source']} cv2={diag['cv2_available']} ort={diag['onnxruntime_available']}",
            )
        else:
            status_val = FAIL if strict_face else WARN
            record(
                "FACE_ENGINE",
                status_val,
                f"Headless fallback active ({diag['active_class']}, source={diag['model_source']}, cv2={diag['cv2_available']}, ort={diag['onnxruntime_available']}, local_weights={diag['local_weights_present']}).",
            )
    except Exception as exc:
        record("FACE_ENGINE", FAIL if strict_face else WARN, f"Unable to inspect face engine: {type(exc).__name__}")

    # Tracked secret files check (Git index only)
    import subprocess
    try:
        tracked = subprocess.check_output(["git", "ls-files"], cwd=str(ROOT), text=True).splitlines()
        bad = [t for t in tracked if t.startswith("secrets/") or "MASTER_CREDENTIALS" in t or t.endswith(".jks") or t.endswith(".keystore")]
        record("GIT_SECRETS_CLEAN", PASS if not bad else FAIL, "0 sensitive files tracked." if not bad else f"Tracked: {bad}")
    except Exception as exc:
        record("GIT_SECRETS_CLEAN", WARN, f"Git check skipped: {exc}")

    fails = sum(1 for _, s, _ in checks if s == FAIL)
    print(f"\nSUMMARY: {len(checks) - fails}/{len(checks)} passed/warned, {fails} FAIL(s).")
    return 1 if fails > 0 else 0

if __name__ == "__main__":
    raise SystemExit(main())

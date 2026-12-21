import os
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base, init_db
from app.api import api_router

# Module-level DB init deferred to lifespan to guarantee instant container cold-start
# (Lifespan handler initializes tables and migrations safely)

import asyncio
import logging
from contextlib import asynccontextmanager

scheduler_logger = logging.getLogger("scheduler")

async def next_class_reminder_scheduler_loop():
    """
    Lightweight, efficient periodic scheduler running every 60 seconds
    to check timetable windows and dispatch next-class reminders in Asia/Kolkata timezone.
    """
    while True:
        try:
            await asyncio.sleep(60)
            from app.core.database import SessionLocal
            from app.services.notification_service import NotificationService
            db = SessionLocal()
            try:
                NotificationService.process_due_scheduled_notifications(db)
                NotificationService.check_and_send_next_class_reminders(db)
                NotificationService.sync_active_college_announcements(db)
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as e:
            scheduler_logger.warning("Next-class scheduler loop encountered error: %s", e)


async def push_outbox_worker_loop():
    """
    Lightweight persistent outbox worker draining due Web Push jobs with backoff
    across retries and container restarts without blocking request threads.
    """
    while True:
        try:
            await asyncio.sleep(2)
            from app.core.database import SessionLocal
            from app.services.push_outbox_service import PushOutboxService
            db = SessionLocal()
            try:
                await asyncio.to_thread(PushOutboxService.process_pending_jobs, db, 50)
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as e:
            scheduler_logger.warning("Push outbox worker encountered error: %s", e)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast on insecure production config (SEC-001 / SEC-002)
    settings.validate_production_configuration()

    # Ensure database schema, tables, and indexes are initialized
    try:
        from app.core.database import init_db
        init_db()
    except Exception as exc:
        scheduler_logger.warning("Database schema init warning: %s", exc)

    # Startup: Launch background scheduler + Web Push outbox worker tasks
    task = asyncio.create_task(next_class_reminder_scheduler_loop())
    outbox_task = asyncio.create_task(push_outbox_worker_loop())
    try:
        from app.engines.recognition.factory import RecognitionEngineFactory
        eng_diag = RecognitionEngineFactory.get_engine_diagnostics(initialize_if_local=True)
        scheduler_logger.info(
            "Face recognition engine startup: engine=%s active_class=%s headless_fallback=%s model_source=%s",
            eng_diag["configured_engine"],
            eng_diag["active_class"],
            eng_diag["is_headless_fallback"],
            eng_diag["model_source"],
        )
    except Exception as exc:
        scheduler_logger.warning("Face engine startup status warning: %s", exc)
    if (os.getenv("FACE_MODEL_BASE_URL") or "").strip():
        import threading
        def _prewarm_face_engine():
            try:
                from app.engines.recognition.factory import RecognitionEngineFactory
                RecognitionEngineFactory.get_engine()
                diag = RecognitionEngineFactory.get_engine_diagnostics(initialize_if_local=False)
                scheduler_logger.info(
                    "Face recognition engine prewarmed: engine=%s active_class=%s headless_fallback=%s model_source=%s",
                    diag["configured_engine"],
                    diag["active_class"],
                    diag["is_headless_fallback"],
                    diag["model_source"],
                )
            except Exception as exc:
                scheduler_logger.warning("Face engine prewarm warning: %s", exc)
        threading.Thread(target=_prewarm_face_engine, name="face-engine-prewarm", daemon=True).start()
    try:
        from app.core.database import SessionLocal
        from app.services.notification_service import NotificationService
        startup_db = SessionLocal()
        try:
            NotificationService.sync_active_college_announcements(startup_db)
        finally:
            startup_db.close()
    except Exception as exc:
        scheduler_logger.warning("Startup announcement sync error: %s", exc)
    yield
    # Shutdown: Cancel background scheduler & outbox worker tasks
    task.cancel()
    outbox_task.cancel()
    for bg_task in (task, outbox_task):
        try:
            await bg_task
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# CORS middleware setup - restrict origins safely when credentials are enabled
cors_origins = list(settings.CORS_ALLOWED_ORIGINS)
env_cors = os.getenv("CORS_ORIGINS", "")
if env_cors:
    for origin in env_cors.split(","):
        o = origin.strip()
        if o and o not in cors_origins:
            cors_origins.append(o)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def csrf_origin_protection(request: Request, call_next):
    """SEC-010: Block cross-origin cookie-authenticated state-changing requests (CSRF).

    Trusted origins are derived dynamically from:
    - Request Host (or X-Forwarded-Host + X-Forwarded-Proto behind a reverse proxy)
    - Env var CSRF_TRUSTED_ORIGINS (comma-separated, preferred)
    - CORS_ORIGINS / settings.CORS_ALLOWED_ORIGINS / settings.CORS_ORIGIN_REGEX
    """
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        has_auth_header = (request.headers.get("authorization") or "").lower().startswith("bearer ")
        has_session_cookie = bool(
            request.cookies.get(settings.COOKIE_NAME) or request.cookies.get("am_token")
        )
        if has_session_cookie and not has_auth_header:
            import re as _re
            from urllib.parse import urlparse as _urlparse
            from fastapi.responses import JSONResponse as _JSONResponse

            sec_fetch_site = (request.headers.get("sec-fetch-site") or "").strip().lower()
            origin = (request.headers.get("origin") or "").strip()
            referer = (request.headers.get("referer") or "").strip()

            # Block explicit cross-site browser requests even when Origin is stripped
            if sec_fetch_site == "cross-site":
                return _JSONResponse(
                    status_code=403,
                    content={"detail": "Cross-site cookie request rejected (CSRF protection)."},
                )

            candidate = ""
            if origin and origin.lower() != "null":
                candidate = origin.rstrip("/")
            elif origin.lower() == "null":
                return _JSONResponse(
                    status_code=403,
                    content={"detail": "Cross-origin cookie request rejected (CSRF protection)."},
                )
            elif referer:
                p = _urlparse(referer)
                if p.scheme and p.netloc:
                    candidate = f"{p.scheme}://{p.netloc}"

            if candidate:
                env_csrf = [
                    o.strip().rstrip("/")
                    for o in (os.getenv("CSRF_TRUSTED_ORIGINS", "")).split(",")
                    if o.strip()
                ]
                req_host = (request.headers.get("host") or "").split(",")[0].strip().lower()
                fwd_host = (request.headers.get("x-forwarded-host") or "").split(",")[0].strip().lower()
                fwd_proto = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
                cand_parsed = _urlparse(candidate)
                cand_host = (cand_parsed.netloc or "").lower()
                cand_scheme = (cand_parsed.scheme or "").lower()

                same_host = bool(req_host and cand_host == req_host)
                same_fwd = bool(
                    fwd_host and cand_host == fwd_host and (not fwd_proto or cand_scheme == fwd_proto)
                )
                in_allowlist = (candidate in cors_origins) or (candidate in env_csrf)
                matches_regex = bool(
                    settings.CORS_ORIGIN_REGEX and _re.match(settings.CORS_ORIGIN_REGEX, candidate)
                )
                if not (same_host or same_fwd or in_allowlist or matches_regex):
                    return _JSONResponse(
                        status_code=403,
                        content={"detail": "Cross-origin cookie request rejected (CSRF protection)."},
                    )
    return await call_next(request)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self' https: data: blob:; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval' https:; "
        "style-src 'self' 'unsafe-inline' https:; "
        "img-src 'self' data: blob: https:; "
        "font-src 'self' data: https:; "
        "connect-src 'self' blob: https: wss:; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'self';"
    )
    if settings.ENVIRONMENT in ("production", "prod"):
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/") or request.url.path in (
        "/",
        "/index.html",
        "/flutter_bootstrap.js",
        "/flutter_service_worker.js",
        "/main.dart.js",
        "/version.json",
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    # Avoid duplicate Access-Control-Allow-Origin headers when deployed on Zoho Catalyst AppSail.
    # Catalyst ZGS edge gateway automatically injects its own Access-Control-Allow-Origin header
    # for sibling Catalyst serverless domains. Multiple headers violate W3C Fetch specification.
    if os.getenv("X_ZOHO_CATALYST_LISTEN_PORT"):
        origin = request.headers.get("origin", "")
        if origin and ("catalystserverless" in origin or "catalystappsail" in origin):
            if "access-control-allow-origin" in response.headers:
                del response.headers["access-control-allow-origin"]
            if "access-control-allow-credentials" in response.headers:
                del response.headers["access-control-allow-credentials"]

    return response

# Mount Static Files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Register API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

from app.api.admin_web import router as admin_web_router
app.include_router(admin_web_router)

from app.api.admin_export import router as admin_export_router
app.include_router(admin_export_router)

from fastapi.responses import JSONResponse

@app.get("/openapi.json", include_in_schema=False)
def root_openapi_alias():
    return JSONResponse(content=app.openapi())

from fastapi import Response, status
from sqlalchemy import text

@app.get("/health")
def health_check():
    """Basic liveness probe."""
    return {"status": "ok", "project": settings.PROJECT_NAME, "version": settings.VERSION}

@app.get("/health/live")
def liveness_check():
    """Liveness probe verifying HTTP server responsiveness."""
    return {"status": "alive", "project": settings.PROJECT_NAME}

@app.get("/health/ready")
def readiness_check(response: Response):
    """Readiness probe verifying database connectivity."""
    try:
        from app.core.database import SessionLocal
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            from app.engines.recognition.factory import RecognitionEngineFactory
            return {
                "status": "ready",
                "database": "connected",
                "project": settings.PROJECT_NAME,
                "version": settings.VERSION,
                "face_engine": RecognitionEngineFactory.get_engine_diagnostics(initialize_if_local=True),
            }
        finally:
            db.close()
    except Exception as e:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "not_ready",
            "database": "disconnected",
            "error": "Database connectivity check failed"
        }

# Mount Flutter Web Application (if built)
flutter_web_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mobile", "build", "web")
if os.path.exists(flutter_web_dir):
    app.mount("/", StaticFiles(directory=flutter_web_dir, html=True), name="flutter_web")
else:
    @app.get("/", response_class=HTMLResponse)
    def index(request: Request):
        template_path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
        if os.path.exists(template_path):
            with open(template_path, "r", encoding="utf-8") as f:
                return f.read()
        return "<h1>Go-On Attendance System API Backend</h1><p>Visit <a href='/docs'>/docs</a> for API documentation.</p>"




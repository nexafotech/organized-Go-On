"""
go-On Catalyst AppSail Production Entry Point
Guarantees sub-second cold start, multi-port binding, and resilient ASGI proxying.
"""
import os
import sys
import shutil
import logging
import tempfile
import threading
import socket
import json
import traceback
import time
import asyncio

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("appsail")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.join(BASE_DIR, "lib")
if os.path.exists(LIB_DIR) and LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Safe writable folders and container SQLite database sync
tmp_root = "/tmp" if os.name != "nt" else tempfile.gettempdir()
for folder in ["secrets", "data", "uploads", "logs"]:
    target = os.path.join(BASE_DIR, folder)
    try:
        os.makedirs(target, exist_ok=True)
    except (PermissionError, OSError):
        try:
            os.makedirs(os.path.join(tmp_root, folder), exist_ok=True)
        except Exception:
            pass

tmp_db = os.path.join(tmp_root, "attendance_system.db")
seed_candidates = [
    os.path.join(BASE_DIR, "attendance_system.db"),
    os.path.join(BASE_DIR, "app", "attendance_system_seed.db"),
]
seed_found = None
for cand in seed_candidates:
    if os.path.exists(cand) and os.path.getsize(cand) > 100000:
        seed_found = cand
        break

if seed_found:
    try:
        shutil.copyfile(seed_found, tmp_db)
        logger.info("Synchronized container database from %s to %s (%d bytes)", seed_found, tmp_db, os.path.getsize(tmp_db))
        # Always clear any active lockouts on container boot
        import sqlite3
        conn = sqlite3.connect(tmp_db)
        conn.execute("UPDATE users SET failed_login_attempts = 0, locked_until = NULL WHERE role IN ('ADMIN', 'SUPER_ADMIN')")
        conn.commit()
        conn.close()
    except Exception as e:
        logger.warning("Could not copy seed database %s to %s: %s", seed_found, tmp_db, e)
else:
    logger.warning("No seed database found in candidates: %s", seed_candidates)

raw_port = (
    os.environ.get("X_ZOHO_CATALYST_LISTEN_PORT")
    or os.environ.get("PORT")
    or "9000"
)
try:
    PORT = int(raw_port)
except ValueError:
    PORT = 9000

HOST = "0.0.0.0"

def forward_socket(src, dst):
    try:
        while True:
            data = src.recv(4096)
            if not data: break
            dst.sendall(data)
    except Exception:
        pass
    finally:
        try: src.close()
        except Exception: pass
        try: dst.close()
        except Exception: pass

def start_auxiliary_forwarder(from_port, to_port):
    if from_port == to_port:
        return
    def run():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(('0.0.0.0', from_port))
            s.listen(20)
            logger.info("Auxiliary port forwarder active: %d -> %d", from_port, to_port)
            while True:
                client_sock, _ = s.accept()
                try:
                    target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    target_sock.connect(('127.0.0.1', to_port))
                    t1 = threading.Thread(target=forward_socket, args=(client_sock, target_sock), daemon=True)
                    t2 = threading.Thread(target=forward_socket, args=(target_sock, client_sock), daemon=True)
                    t1.start()
                    t2.start()
                except Exception:
                    client_sock.close()
        except Exception as e:
            logger.debug("Port forwarder %d -> %d stopped: %s", from_port, to_port, e)
    t = threading.Thread(target=run, daemon=True)
    t.start()

# Bind auxiliary ports so 8000, 8080, and 9000 are all reachable
for aux_port in [8000, 8080, 9000]:
    if aux_port != PORT:
        start_auxiliary_forwarder(aux_port, PORT)

real_fastapi_app = None
startup_error = None
is_ready = False
scheduler_task = None

def load_backend():
    global real_fastapi_app, startup_error, is_ready
    t0 = time.time()
    try:
        logger.info("Loading FastAPI backend application...")
        from app.main import app as fastapi_app
        from app.core.database import init_db, SessionLocal
        from app.services.notification_service import NotificationService

        init_db()
        startup_db = SessionLocal()
        try:
            NotificationService.sync_active_college_announcements(startup_db)
        finally:
            startup_db.close()

        real_fastapi_app = fastapi_app
        is_ready = True
        logger.info("FastAPI backend loaded & migrated successfully in %.2f seconds", time.time() - t0)
    except Exception as e:
        startup_error = traceback.format_exc()
        logger.critical("Failed to load FastAPI application:\n%s", startup_error)

# Start backend loader in background immediately
loader_thread = threading.Thread(target=load_backend, daemon=True)
loader_thread.start()

async def _run_scheduler_when_ready():
    while not is_ready and startup_error is None:
        await asyncio.sleep(0.25)
    if not is_ready:
        return
    try:
        from app.main import next_class_reminder_scheduler_loop
        logger.info("Starting AppSail next-class reminder scheduler loop...")
        await next_class_reminder_scheduler_loop()
    except asyncio.CancelledError:
        pass
    except Exception as exc:
        logger.warning("AppSail scheduler loop exited: %s", exc)

async def app(scope, receive, send):
    global real_fastapi_app, startup_error, is_ready, scheduler_task

    scope_type = scope.get("type")

    if scope_type == "lifespan":
        while True:
            message = await receive()
            if message["type"] == "lifespan.startup":
                if scheduler_task is None or scheduler_task.done():
                    scheduler_task = asyncio.create_task(_run_scheduler_when_ready())
                await send({"type": "lifespan.startup.complete"})
            elif message["type"] == "lifespan.shutdown":
                if scheduler_task is not None and not scheduler_task.done():
                    scheduler_task.cancel()
                    try:
                        await scheduler_task
                    except asyncio.CancelledError:
                        pass
                await send({"type": "lifespan.shutdown.complete"})
                return

    if scope_type != "http":
        if is_ready and real_fastapi_app is not None:
            await real_fastapi_app(scope, receive, send)
        return

    path = scope.get("path", "")

    # Instant response for platform health checks
    if path in ("/health", "/", "/health/"):
        if is_ready and real_fastapi_app is not None:
            await real_fastapi_app(scope, receive, send)
            return

        body = json.dumps({
            "status": "ok",
            "service": "go-on-backend",
            "version": "2.2.20",
            "loading": not is_ready,
            "error": bool(startup_error)
        }).encode("utf-8")
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
        ]
        if not os.getenv("X_ZOHO_CATALYST_LISTEN_PORT"):
            headers.append((b"access-control-allow-origin", b"*"))
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": headers,
        })
        await send({"type": "http.response.body", "body": body})
        return

    # For API and data requests, wait briefly for backend to finish loading
    if not is_ready and startup_error is None:
        for _ in range(250):  # Wait up to 25 seconds for cold-start initialization
            if is_ready and real_fastapi_app is not None:
                break
            await asyncio.sleep(0.1)

    if is_ready and real_fastapi_app is not None:
        await real_fastapi_app(scope, receive, send)
        return

    if startup_error:
        body = json.dumps({
            "status": "error",
            "message": "Backend initialization failed",
            "traceback": startup_error
        }).encode("utf-8")
        status_code = 500
    else:
        body = json.dumps({
            "status": "starting",
            "message": "Backend is still initializing. Please retry in a few seconds."
        }).encode("utf-8")
        status_code = 503

    headers = [
        (b"content-type", b"application/json"),
        (b"content-length", str(len(body)).encode("ascii")),
    ]
    if not os.getenv("X_ZOHO_CATALYST_LISTEN_PORT"):
        headers.append((b"access-control-allow-origin", b"*"))
    await send({
        "type": "http.response.start",
        "status": status_code,
        "headers": headers,
    })
    await send({"type": "http.response.body", "body": body})

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting go-On backend server on %s:%d (PID %d)", HOST, PORT, os.getpid())
    uvicorn.run(
        app,
        host=HOST,
        port=PORT,
        proxy_headers=True,
        forwarded_allow_ips="*",
        log_level="info",
        access_log=False
    )

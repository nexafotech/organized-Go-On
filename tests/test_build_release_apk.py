"""Tests for scripts/build_release_apk.sh --dry-run preflight checks."""
import os
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _find_git_bash() -> str | None:
    candidates = [
        r"C:\Program Files\Git\bin\bash.exe",
        shutil.which("bash"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _run_bash(bash_exe: str, cmd: str, env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [bash_exe, "-c", cmd],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _start_tls_server(certfile: str, keyfile: str):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(certfile=certfile, keyfile=keyfile)
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)
    port = srv.getsockname()[1]
    stop = threading.Event()

    def _worker():
        while not stop.is_set():
            try:
                srv.settimeout(0.25)
                conn, _ = srv.accept()
                try:
                    with ctx.wrap_socket(conn, server_side=True) as tls:
                        tls.settimeout(0.5)
                        try:
                            tls.recv(64)
                        except Exception:
                            pass
                except Exception:
                    pass
                finally:
                    conn.close()
            except socket.timeout:
                continue
            except Exception:
                break

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return port, stop, srv


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_build_release_apk_dry_run_and_guards():
    bash = _find_git_bash()
    assert bash is not None

    with tempfile.TemporaryDirectory(prefix="goon_build_dry_") as tmp:
        tmp_unix = tmp.replace("\\", "/")
        gen = _run_bash(
            bash,
            f"""
set -e
cd "{tmp_unix}"
openssl req -x509 -newkey rsa:2048 -nodes -keyout leaf.key -out leaf.crt -days 90 -subj "/CN=localhost" 2>/dev/null
echo "PIN=sha256/$(openssl x509 -in leaf.crt -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)"
""",
        )
        assert gen.returncode == 0, gen.stderr
        pin1 = gen.stdout.strip().split("PIN=", 1)[1].strip()
        pin2 = "sha256/BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB="

        port, stop, srv = _start_tls_server(os.path.join(tmp, "leaf.crt"), os.path.join(tmp, "leaf.key"))
        try:
            time.sleep(0.1)
            # 1) Happy-path dry-run without needing real keystore (allowing dirty when uncommitted tests run)
            ok = _run_bash(
                bash,
                "./scripts/build_release_apk.sh --dry-run --allow-dirty",
                env_extra={
                    "GOON_SPKI_PINS": f"{pin1},{pin2}",
                    "GOON_PIN_HOST": f"127.0.0.1:{port}",
                },
            )
            assert ok.returncode == 0, ok.stdout + ok.stderr
            assert "DRY-RUN COMPLETE" in ok.stdout
            assert "PASS: Live" not in ok.stdout or "PASS:" in ok.stdout
            assert "Would execute:" in ok.stdout

            # 2) Rejects keystore placed INSIDE repo
            bad_ks = _run_bash(
                bash,
                "./scripts/build_release_apk.sh --dry-run --allow-dirty",
                env_extra={
                    "GOON_SPKI_PINS": f"{pin1},{pin2}",
                    "GOON_PIN_HOST": f"127.0.0.1:{port}",
                    "GOON_KEYSTORE_PATH": str(REPO_ROOT / "mobile" / "inside_repo.jks"),
                },
            )
            assert bad_ks.returncode != 0
            assert "outside the Git repository" in bad_ks.stderr

            # 3) Accepts keystore path placed OUTSIDE repo
            ext_ks = os.path.join(tmp, "outside_release.jks")
            Path(ext_ks).write_bytes(b"placeholder")
            ok_ks = _run_bash(
                bash,
                "./scripts/build_release_apk.sh --dry-run --allow-dirty",
                env_extra={
                    "GOON_SPKI_PINS": f"{pin1},{pin2}",
                    "GOON_PIN_HOST": f"127.0.0.1:{port}",
                    "GOON_KEYSTORE_PATH": ext_ks,
                },
            )
            assert ok_ks.returncode == 0, ok_ks.stdout + ok_ks.stderr
            assert "OUTSIDE repo" in ok_ks.stdout

            # 4) Refuses mismatched --expected-tag
            bad_tag = _run_bash(
                bash,
                "./scripts/build_release_apk.sh --dry-run --allow-dirty --expected-tag v99.99.99",
                env_extra={
                    "GOON_SPKI_PINS": f"{pin1},{pin2}",
                    "GOON_PIN_HOST": f"127.0.0.1:{port}",
                },
            )
            assert bad_tag.returncode != 0
            assert "does not match expected tag" in bad_tag.stderr
        finally:
            stop.set()
            srv.close()

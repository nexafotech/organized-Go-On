"""Tests for scripts/check_pins_live.sh against a real local OpenSSL TLS server."""
import os
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CHECK_SCRIPT = REPO_ROOT / "scripts" / "check_pins_live.sh"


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
def test_check_pins_live_against_local_tls_server():
    bash = _find_git_bash()
    assert bash is not None

    with tempfile.TemporaryDirectory(prefix="goon_pin_live_") as tmp:
        tmp_unix = tmp.replace("\\", "/")
        # Generate two certs: short-lived (10 days -> <30d warning) and long-lived (90 days -> no warning)
        gen = _run_bash(
            bash,
            f"""
set -e
cd "{tmp_unix}"
openssl req -x509 -newkey rsa:2048 -nodes -keyout short.key -out short.crt -days 10 -subj "/CN=localhost" 2>/dev/null
openssl req -x509 -newkey rsa:2048 -nodes -keyout long.key -out long.crt -days 90 -subj "/CN=localhost" 2>/dev/null
SHORT_PIN="sha256/$(openssl x509 -in short.crt -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)"
LONG_PIN="sha256/$(openssl x509 -in long.crt -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)"
echo "SHORT_PIN=$SHORT_PIN"
echo "LONG_PIN=$LONG_PIN"
""",
        )
        assert gen.returncode == 0, gen.stderr
        pins = dict(line.split("=", 1) for line in gen.stdout.strip().splitlines() if "=" in line)
        short_pin = pins["SHORT_PIN"].strip()
        long_pin = pins["LONG_PIN"].strip()
        bogus_pin = "sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="

        # 1) Short-lived cert (10 days): matching second pin succeeds AND emits <30d warning
        port, stop, srv = _start_tls_server(os.path.join(tmp, "short.crt"), os.path.join(tmp, "short.key"))
        try:
            time.sleep(0.1)
            ok = _run_bash(bash, f'scripts/check_pins_live.sh "127.0.0.1:{port}" "{bogus_pin},{short_pin}"')
            assert ok.returncode == 0, ok.stdout + ok.stderr
            assert "PASS:" in ok.stdout
            assert "expires in under 30 days" in ok.stderr

            # Mismatched pins fail non-zero
            bad = _run_bash(bash, f'scripts/check_pins_live.sh "127.0.0.1:{port}" "{bogus_pin},{long_pin}"')
            assert bad.returncode != 0
            assert "ERROR:" in bad.stderr
        finally:
            stop.set()
            srv.close()

        # 2) Long-lived cert (90 days): matching pin succeeds with NO expiry warning
        port2, stop2, srv2 = _start_tls_server(os.path.join(tmp, "long.crt"), os.path.join(tmp, "long.key"))
        try:
            time.sleep(0.1)
            ok2 = _run_bash(bash, f'scripts/check_pins_live.sh "127.0.0.1:{port2}" "{long_pin},{bogus_pin}"')
            assert ok2.returncode == 0, ok2.stdout + ok2.stderr
            assert "PASS:" in ok2.stdout
            assert "expires in under 30 days" not in ok2.stderr
        finally:
            stop2.set()
            srv2.close()

        # 3) Multi-cert chain (leaf + intermediate): both printed; intermediate-only fails because dart:io checks leaf only
        chain_gen = _run_bash(
            bash,
            f"""
set -e
cd "{tmp_unix}"
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 90 -subj "/CN=ChainRootCA" -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" 2>/dev/null
openssl req -newkey rsa:2048 -nodes -keyout pleaf.key -out pleaf.csr -subj "/CN=localhost" 2>/dev/null
openssl x509 -req -in pleaf.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out pleaf.crt -days 90 2>/dev/null
cat pleaf.crt ca.crt > chain.pem
echo "CA_PIN=sha256/$(openssl x509 -in ca.crt -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)"
echo "PLEAF_PIN=sha256/$(openssl x509 -in pleaf.crt -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)"
""",
        )
        assert chain_gen.returncode == 0, chain_gen.stderr
        cpins = dict(line.split("=", 1) for line in chain_gen.stdout.strip().splitlines() if "=" in line)
        port3, stop3, srv3 = _start_tls_server(os.path.join(tmp, "chain.pem"), os.path.join(tmp, "pleaf.key"))
        try:
            time.sleep(0.1)
            inter_only = _run_bash(bash, f'scripts/check_pins_live.sh "127.0.0.1:{port3}" "{cpins["CA_PIN"]},{bogus_pin}"')
            assert inter_only.returncode != 0
            assert "Intermediate #1:" in inter_only.stdout
            assert "intermediate CA only" in inter_only.stderr

            leaf_ok = _run_bash(bash, f'scripts/check_pins_live.sh "127.0.0.1:{port3}" "{cpins["PLEAF_PIN"]},{cpins["CA_PIN"]}"')
            assert leaf_ok.returncode == 0, leaf_ok.stdout + leaf_ok.stderr
            assert "Intermediate #1:" in leaf_ok.stdout
            assert "PASS:" in leaf_ok.stdout
        finally:
            stop3.set()
            srv3.close()


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_check_pins_live_unreachable_port_fails():
    bash = _find_git_bash()
    assert bash is not None
    # Bind and close immediately to guarantee closed port
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    closed_port = s.getsockname()[1]
    s.close()

    res = _run_bash(
        bash,
        f'scripts/check_pins_live.sh "127.0.0.1:{closed_port}" "sha256/AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="',
    )
    assert res.returncode != 0


@pytest.mark.skipif(_find_git_bash() is None, reason="bash not available")
def test_check_pins_live_handles_slash_prefixed_base64_digest():
    """Ensure sha256//<43chars>= (digest legitimately starting with '/') keeps its leading '/'."""
    bash = _find_git_bash()
    assert bash is not None
    cmd = (
        'source <(sed -n "/^normalize_pin()/,/^}/p" scripts/check_pins_live.sh); '
        'echo "SINGLE=$(normalize_pin \'sha256//DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84=\')"; '
        'echo "DOUBLE=$(normalize_pin \'sha256///DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84=\')"'
    )
    res = _run_bash(bash, cmd)
    assert res.returncode == 0, res.stderr
    lines = dict(l.split("=", 1) for l in res.stdout.strip().splitlines() if "=" in l)
    assert lines["SINGLE"] == "/DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84="
    assert lines["DOUBLE"] == "/DVrurASQJVeyUynbrUA2j6tbugUjM9Q1RCBUuo9H84="

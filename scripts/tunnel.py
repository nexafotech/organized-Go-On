"""
Robust Production Cloudflare Quick Tunnel Supervisor.
Directly provisions tunnel via Cloudflare API with generous timeout,
persists credentials to reports/cf_credentials.json,
and launches tools/cf_edge.exe tunnel run for rock-solid stability.
"""
import subprocess
import time
import json
import os
import sys
import threading
import urllib.request
import urllib.error

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
URL_FILE = os.path.join(ROOT_DIR, "reports", "tunnel_url.txt")
ACTIVE_FILE = os.path.join(ROOT_DIR, "reports", "active_tunnel_url.txt")
CRED_FILE = os.path.join(ROOT_DIR, "reports", "cf_credentials.json")
CF_BIN = os.path.join(ROOT_DIR, "tools", "cf_edge.exe")
if not os.path.exists(CF_BIN):
    CF_BIN = os.path.join(ROOT_DIR, "tools", "cloudflared.exe")

os.makedirs(os.path.dirname(URL_FILE), exist_ok=True)

active_proc = None
current_url = None

def acquire_tunnel_credentials(max_retries=5):
    """Provisions a fresh quick tunnel via Cloudflare API."""
    api_url = "https://api.trycloudflare.com/tunnel"
    for attempt in range(1, max_retries + 1):
        print(f"[CLOUDFLARE API] Requesting tunnel credentials (attempt {attempt}/{max_retries})...", flush=True)
        try:
            req = urllib.request.Request(
                api_url,
                data=b"{}",
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "cloudflared/2026.10.0"
                }
            )
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                result = data.get("result", {})
                if result.get("id") and result.get("secret"):
                    print(f"[CLOUDFLARE API] Successfully provisioned tunnel: {result.get('id')} -> {result.get('hostname')}", flush=True)
                    return result
        except Exception as e:
            print(f"[CLOUDFLARE API] Attempt {attempt} failed: {e}", flush=True)
            time.sleep(3)
    return None

def monitor_health():
    global active_proc, current_url
    time.sleep(20)  # Grace period during initialization
    while True:
        time.sleep(30)
        if current_url and active_proc and active_proc.poll() is None:
            try:
                req = urllib.request.Request(f"{current_url}/health", headers={"User-Agent": "TunnelKeepAlive/1.0"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if resp.status == 200:
                        pass
            except Exception as e:
                print(f"[TUNNEL MONITOR] Keepalive ping warning: {e}", flush=True)

def run_tunnel():
    global active_proc, current_url

    monitor_thread = threading.Thread(target=monitor_health, daemon=True)
    monitor_thread.start()

    while True:
        tunnel_info = acquire_tunnel_credentials()
        if not tunnel_info:
            print("[TUNNEL] Failed to acquire Cloudflare tunnel credentials. Retrying in 5 seconds...", flush=True)
            time.sleep(5)
            continue

        tunnel_id = tunnel_info["id"]
        hostname = tunnel_info["hostname"]
        current_url = f"https://{hostname}"

        cred_data = {
            "AccountTag": tunnel_info["account_tag"],
            "TunnelSecret": tunnel_info["secret"],
            "TunnelID": tunnel_id,
            "TunnelName": tunnel_info["name"]
        }
        with open(CRED_FILE, "w", encoding="utf-8") as f:
            json.dump(cred_data, f)

        with open(URL_FILE, "w", encoding="utf-8") as f:
            f.write(current_url)
        with open(ACTIVE_FILE, "w", encoding="utf-8") as f:
            f.write(current_url)

        print(f"\n{'='*70}\n[ACTIVE CLOUDFLARE TUNNEL URL]: {current_url}\n{'='*70}\n", flush=True)

        cmd = [
            CF_BIN, "tunnel",
            "run",
            "--protocol", "http2",
            "--cred-file", CRED_FILE,
            "--url", "http://127.0.0.1:3000",
            tunnel_id
        ]

        try:
            active_proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1
            )

            for line in iter(active_proc.stdout.readline, ""):
                try:
                    print(line, end="", flush=True)
                except Exception:
                    pass

            active_proc.wait()
            print("[TUNNEL] Cloudflare runner exited. Re-provisioning in 3 seconds...", flush=True)
            time.sleep(3)
        except Exception as e:
            print(f"[TUNNEL] Subprocess error: {e}. Retrying in 3 seconds...", flush=True)
            time.sleep(3)

if __name__ == "__main__":
    run_tunnel()

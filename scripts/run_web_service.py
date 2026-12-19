import subprocess
import sys
import time
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def run():
    cmd = [sys.executable, "scripts/serve_web.py"]
    while True:
        print("[WEB SUPERVISOR] Launching Go-On Web Gateway (port 3000)...", flush=True)
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=ROOT_DIR
            )
            proc.wait()
            print(f"[WEB SUPERVISOR] Process exited with code {proc.returncode}. Restarting in 2 seconds...", flush=True)
        except Exception as e:
            print(f"[WEB SUPERVISOR] Exception: {e}. Restarting in 3 seconds...", flush=True)
        time.sleep(2)

if __name__ == "__main__":
    run()

import subprocess
import sys
import time
import os

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def run():
    cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
    while True:
        print("[BACKEND SUPERVISOR] Launching FastAPI backend server...", flush=True)
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=ROOT_DIR
            )
            proc.wait()
            print(f"[BACKEND SUPERVISOR] Process exited with code {proc.returncode}. Restarting in 2 seconds...", flush=True)
        except Exception as e:
            print(f"[BACKEND SUPERVISOR] Exception occurred: {e}. Restarting in 3 seconds...", flush=True)
        time.sleep(2)

if __name__ == "__main__":
    run()

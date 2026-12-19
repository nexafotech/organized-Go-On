import os
import subprocess
import time
import hashlib
import sqlite3

DEVICE = "10BE3H02PL0007Y"
PACKAGE = "com.aifaceattendance.mobile_app"
APK_PATH = os.path.abspath("mobile/build/app/outputs/flutter-apk/app-release.apk")
EVIDENCE_DIR = os.path.abspath("GO-ON_FINAL_AUDIT/SCREENSHOTS_EVIDENCE/VIVO_V228")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def run_cmd(cmd, desc=""):
    print(f"--> [CMD] {desc}: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    res = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True)
    if res.returncode != 0:
        print(f"    [WARN] Returncode {res.returncode}: {res.stderr.strip()[:200]}")
    return res.stdout.strip()

def capture_screen(filename):
    out_path = os.path.join(EVIDENCE_DIR, filename)
    # Binary adb screencap
    raw = subprocess.check_output(["adb", "-s", DEVICE, "exec-out", "screencap", "-p"])
    with open(out_path, "wb") as f:
        f.write(raw)
    print(f"Captured: {out_path} ({len(raw)} bytes)")
    return out_path

def main():
    if not os.path.exists(APK_PATH):
        print(f"Error: APK not found at {APK_PATH}")
        return

    # 1. Compute SHA256
    with open(APK_PATH, "rb") as f:
        sha256 = hashlib.sha256(f.read()).hexdigest()
    apk_size = os.path.getsize(APK_PATH)
    print(f"APK Size: {apk_size} bytes, SHA256: {sha256}")

    # Copy to dist
    os.makedirs("dist", exist_ok=True)
    import shutil
    shutil.copy2(APK_PATH, "dist/go-On-latest.apk")
    shutil.copy2(APK_PATH, "dist/go-on-v2.2.8.apk")
    print("Copied APK to dist/go-On-latest.apk and dist/go-on-v2.2.8.apk")

    # Update DB
    db_path = "attendance_system.db"
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()
        cur.execute("UPDATE app_releases SET sha256_checksum = ?, file_size_bytes = ? WHERE version_code = 28;", (sha256, apk_size))
        conn.commit()
        conn.close()
        print("Updated app_releases record with real sha256 and size")

    # 2. Check Device
    devices = run_cmd(["adb", "devices"], "Check devices")
    if DEVICE not in devices:
        print(f"Error: Device {DEVICE} not connected!")
        return

    # 3. Setup reverse proxy
    run_cmd(["adb", "-s", DEVICE, "reverse", "tcp:8000", "tcp:8000"], "Reverse port 8000")

    # 4. Uninstall old app
    print("Uninstalling existing app from Vivo V2334...")
    run_cmd(["adb", "-s", DEVICE, "uninstall", PACKAGE], "Uninstall")

    # 5. Install newly built APK
    print(f"Installing v2.2.8 (Build 28) on Vivo V2334...")
    install_res = run_cmd(["adb", "-s", DEVICE, "install", "-r", APK_PATH], "Install APK")
    print(f"Install Result: {install_res}")

    # 6. Launch Application
    print("Launching Go-On v2.2.8...")
    run_cmd(["adb", "-s", DEVICE, "shell", "am", "start", "-n", f"{PACKAGE}/.MainActivity"], "Launch MainActivity")
    time.sleep(3)

    # 7. Capture initial screen
    capture_screen("01_VIVO_V228_FRESH_LAUNCH.png")

if __name__ == "__main__":
    main()

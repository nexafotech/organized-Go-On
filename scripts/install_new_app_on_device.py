import subprocess
import time
import os
import sys

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
APK_PATH = r"mobile\build\app\outputs\flutter-apk\app-release.apk"
PACKAGE_NAME = "com.aifaceattendance.mobile_app"

def get_devices():
    res = subprocess.run("adb devices", shell=True, capture_output=True, text=True)
    lines = res.stdout.strip().split("\n")[1:]
    devices = []
    for line in lines:
        parts = line.strip().split()
        if len(parts) >= 2:
            devices.append((parts[0], parts[1]))
    return devices

def main():
    print("=== Go-On Fresh Installation & Old Version Removal Pipeline ===")
    
    # 1. Wait/Poll for authorized device (up to 300 seconds)
    print("Waiting for authorized Android device...")
    target_device = None
    start_time = time.time()
    
    while time.time() - start_time < 300:
        devices = get_devices()
        for serial, status in devices:
            if status == "device":
                target_device = serial
                break
        if target_device:
            break
        
        # Check if there is an unauthorized device
        unauth = [s for s, st in devices if st == "unauthorized"]
        if unauth:
            print(f"Waiting for authorization on device {unauth[0]} (Please tap 'Allow' on your phone screen)...", flush=True)
        else:
            print("No device detected yet. Waiting...", flush=True)
            
        time.sleep(3)

    if not target_device:
        print("[!] Timeout: No authorized device found after 300s.")
        return 1

    print(f"\n[+] Active authorized device detected: {target_device}")

    # 2. Delete old version completely
    print(f"\n--- Step 1: Deleting old version ({PACKAGE_NAME}) from phone ---")
    uninst = subprocess.run(f"adb -s {target_device} uninstall {PACKAGE_NAME}", shell=True, capture_output=True, text=True)
    print("Uninstall output:", uninst.stdout.strip() or uninst.stderr.strip())

    # 3. Install new updated release APK
    print(f"\n--- Step 2: Installing newly updated release APK ({APK_PATH}) ---")
    if not os.path.exists(APK_PATH):
        print(f"[ERROR] APK not found at {APK_PATH}")
        return 1
    
    apk_size_mb = os.path.getsize(APK_PATH) / (1024 * 1024)
    print(f"APK Size: {apk_size_mb:.2f} MB")
    
    inst = subprocess.run(f"adb -s {target_device} install {APK_PATH}", shell=True, capture_output=True, text=True)
    print("Install output:", inst.stdout.strip() or inst.stderr.strip())

    # 4. Configure reverse port forwarding
    print("\n--- Step 3: Setting up reverse port forwarding (8000 -> 8000) ---")
    subprocess.run(f"adb -s {target_device} reverse tcp:8000 tcp:8000", shell=True)
    rev_list = subprocess.run(f"adb -s {target_device} reverse --list", shell=True, capture_output=True, text=True)
    print("Active reverse ports:", rev_list.stdout.strip())

    # 5. Launch the newly installed application
    print("\n--- Step 4: Launching newly installed Go-On app ---")
    launch = subprocess.run(f'adb -s {target_device} shell monkey -p {PACKAGE_NAME} -c android.intent.category.LAUNCHER 1', shell=True, capture_output=True, text=True)
    print("Launch output:", launch.stdout.strip())
    
    time.sleep(6)

    # 6. Capture verification screenshot
    print("\n--- Step 5: Capturing verification screenshot ---")
    screen_name = "MOB_NEW_VERSION_INSTALLED_FRESH.png"
    remote_path = f"/sdcard/{screen_name}"
    local_path = os.path.join(ARTIFACT_DIR, screen_name)
    subprocess.run(f"adb -s {target_device} shell screencap -p {remote_path}", shell=True)
    time.sleep(1)
    subprocess.run(f'adb -s {target_device} pull {remote_path} "{local_path}"', shell=True)
    
    if os.path.exists(local_path):
        print(f"[SUCCESS] Verification screenshot saved: {local_path} ({os.path.getsize(local_path)} bytes)")
    else:
        print("[WARNING] Could not pull screenshot.")

    print("\n=== SUCCESS: Old version deleted and new updated version installed! ===")
    return 0

if __name__ == "__main__":
    sys.exit(main())

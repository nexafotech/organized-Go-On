import subprocess
import time
import os

DEVICE = "10BE3H02PL0007Y"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    return subprocess.run(f"adb -s {DEVICE} {cmd}", shell=True, capture_output=True, text=True).stdout.strip()

def capture(name):
    out_path = os.path.join(ARTIFACT_DIR, f"{name}.png")
    with open(out_path, "wb") as f:
        subprocess.run(f"adb -s {DEVICE} exec-out screencap -p", shell=True, stdout=f)
    size = os.path.getsize(out_path) if os.path.exists(out_path) else 0
    print(f"Captured {name}.png ({size:,} bytes)")
    return size

def main():
    print("=== Verifying Login Screen Update on Vivo V2334 (Android 16) ===")
    
    # Ensure backend reverse tunnel
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")

    # Clear app data so it opens fresh on Login Screen
    print("Clearing app state to display pristine Login Screen...")
    adb("shell pm clear com.aifaceattendance.mobile_app")
    time.sleep(1)
    
    # Re-grant notifications
    adb("shell pm grant com.aifaceattendance.mobile_app android.permission.POST_NOTIFICATIONS")
    adb("reverse tcp:8000 tcp:8000")

    # Launch app
    print("Launching app...")
    adb("shell monkey -p com.aifaceattendance.mobile_app -c android.intent.category.LAUNCHER 1")
    time.sleep(5) # wait for splash to transition to login screen

    # Capture Login Screen
    print("Capturing Login Screen...")
    capture("LOGIN_SCREEN_OPTIMIZED_LIGHT")

    # Now verify login with valid credentials
    print("Entering valid test credentials (Student: 721025149007)...")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "721025149007" --es "GOON_PASS" "Student@123"')
    time.sleep(6)

    # Capture Authenticated Dashboard to prove backend connectivity is intact
    print("Capturing post-login authenticated dashboard...")
    capture("LOGIN_SUCCESS_VERIFICATION")

    print("\n=== Login Screen Physical Verification Complete! ===")

if __name__ == "__main__":
    main()

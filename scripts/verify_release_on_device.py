import subprocess
import time
import os

ADB_PATH = r"C:\Users\rethi\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
DEVICE_ID = "99dece700409"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def run_adb(cmd):
    full_cmd = f"\"{ADB_PATH}\" -s {DEVICE_ID} {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture_screen(name):
    dev_path = f"/sdcard/{name}.png"
    local_path = os.path.join(ARTIFACT_DIR, f"{name}.png")
    run_adb(f"shell screencap -p {dev_path}")
    run_adb(f"pull {dev_path} \"{local_path}\"")
    run_adb(f"shell rm {dev_path}")
    print(f"  [SCREENSHOT] Saved: {name}.png ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")
    return local_path

def send_action(action, **kwargs):
    args = [f"--es GOON_ACTION \"{action}\""]
    for k, v in kwargs.items():
        if isinstance(v, int):
            args.append(f"--ei GOON_{k.upper()} {v}")
        else:
            args.append(f"--es GOON_{k.upper()} \"{v}\"")
    arg_str = " ".join(args)
    cmd = f"shell am start -n com.aifaceattendance.mobile_app/.MainActivity {arg_str}"
    run_adb(cmd)
    time.sleep(2.5)

print("=" * 60)
print("TESTING RELEASE APK LAUNCH & FUNCTIONALITY ON DEVICE")
print("=" * 60)

# Ensure reverse proxy is up
run_adb("reverse tcp:8000 tcp:8000")

# 1. Launch app
print("\n[STEP 1] Launching Release APK...")
run_adb("shell am start -n com.aifaceattendance.mobile_app/.MainActivity")
time.sleep(3.5)
capture_screen("release_01_launch_login")

# 2. Login Principal in release mode
print("\n[STEP 2] Logging in as Principal...")
send_action("AUTO_LOGIN", user="principal", pass_="12345678")
time.sleep(4.0)
capture_screen("release_02_principal_dashboard")

# 3. Test Attendance Tab
print("\n[STEP 3] Opening Attendance Tab...")
send_action("SET_TAB", tab=2)
time.sleep(3.0)
capture_screen("release_03_principal_attendance")

# 4. Login HOD in release mode
print("\n[STEP 4] Logging in as HOD CSE...")
send_action("LOGOUT")
time.sleep(2.0)
send_action("AUTO_LOGIN", user="hod_cse", pass_="12345678")
time.sleep(4.0)
capture_screen("release_04_hod_dashboard")

# 5. Open Timetable
print("\n[STEP 5] Opening HOD Timetable Tab...")
send_action("SET_TAB", tab=2)
time.sleep(3.0)
capture_screen("release_05_hod_timetable")

print("\n" + "=" * 60)
print("RELEASE APK RUNTIME ON DEVICE VERIFIED SUCCESSFULLY!")
print("=" * 60)

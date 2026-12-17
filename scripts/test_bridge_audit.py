import subprocess
import time
import os

ADB = r"C:\Users\rethi\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
DEVICE = "99dece700409"

def run(cmd):
    full_cmd = f'"{ADB}" -s {DEVICE} {cmd}'
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

print("[1] Reverse port 8000...")
print(run("reverse tcp:8000 tcp:8000"))
print("Reverse list:", run("reverse --list"))

print("\n[2] Set Server URL...")
print(run('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION "SET_SERVER_URL" --es GOON_URL "http://127.0.0.1:8000"'))
time.sleep(2.0)

print("\n[3] Auto Login as Principal...")
print(run('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION "AUTO_LOGIN" --es GOON_USER "principal" --es GOON_PASS "12345678"'))
time.sleep(4.0)

print("\n[4] Capture Screen...")
run("shell screencap -p /sdcard/audit_prin_test.png")
local_path = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_prin_test.png"
run(f'pull /sdcard/audit_prin_test.png "{local_path}"')
run("shell rm /sdcard/audit_prin_test.png")

if os.path.exists(local_path):
    print(f"Screenshot saved successfully: {os.path.getsize(local_path)} bytes")
else:
    print("Screenshot failed!")

print("\n[5] Logcat flutter tags:")
print(run("logcat -d -s flutter:V"))

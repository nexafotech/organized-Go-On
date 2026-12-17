import subprocess
import time
import os

ADB_PATH = r"C:\Users\rethi\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
DEVICE_ID = "99dece700409"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens_after"

def run_adb(cmd):
    full_cmd = f"\"{ADB_PATH}\" -s {DEVICE_ID} {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture_screen(name):
    dev_path = f"/sdcard/{name}.png"
    local_path = os.path.join(OUTPUT_DIR, f"{name}.png")
    run_adb(f"shell screencap -p {dev_path}")
    run_adb(f"pull {dev_path} \"{local_path}\"")
    run_adb(f"shell rm {dev_path}")
    print(f"[RECAPTURED] {name}.png ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")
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

print("--- Recapturing Principal Light Screens with full data load ---")
send_action("AUTO_LOGIN", user="principal", pass_="12345678")
time.sleep(3.0)
send_action("SET_THEME", theme="light")
time.sleep(2.0)

for tab_idx, name in [(0, "overview"), (1, "departments"), (2, "attendance"), (3, "reports")]:
    send_action("SET_TAB", tab=tab_idx)
    time.sleep(3.0) # Allow network response to render
    capture_screen(f"prin_light_tab{tab_idx}_{name}")

print("--- Done ---")

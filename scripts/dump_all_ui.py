import subprocess
import time
import os

XML_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml"
os.makedirs(XML_DIR, exist_ok=True)

def run_adb(cmd):
    full_cmd = f"adb {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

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
    time.sleep(2.0)

def dump_ui(name):
    dev_path = f"/sdcard/{name}.xml"
    local_path = os.path.join(XML_DIR, f"{name}.xml")
    run_adb(f"shell uiautomator dump {dev_path}")
    run_adb(f"pull {dev_path} \"{local_path}\"")
    run_adb(f"shell rm {dev_path}")
    print(f"[UI DUMP] Saved: {name}.xml")

# 1. Principal
send_action("AUTO_LOGIN", user="principal", pass_="12345678")
send_action("SET_THEME", theme="light")
for i, name in enumerate(["overview", "departments", "attendance", "reports", "announcements", "support"]):
    send_action("SET_TAB", tab=i)
    dump_ui(f"prin_tab{i}_{name}")

# 2. HOD
send_action("LOGOUT")
send_action("AUTO_LOGIN", user="hod_cse", pass_="12345678")
send_action("SET_THEME", theme="light")
for i, name in enumerate(["overview", "students", "timetable", "substitute", "support"]):
    send_action("SET_TAB", tab=i)
    dump_ui(f"hod_tab{i}_{name}")

print("=== ALL UI DUMPS COMPLETE ===")

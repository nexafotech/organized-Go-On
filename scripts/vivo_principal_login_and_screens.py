import subprocess
import time
import os

DEVICE = '10BE3H02PL0007Y'
ARTIFACTS_DIR = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8'
EVIDENCE_DIR = r'GO-ON_FINAL_AUDIT\SCREENSHOTS_EVIDENCE\VIVO_V229'
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def adb(args):
    cmd = ['adb', '-s', DEVICE] + args
    return subprocess.run(cmd, capture_output=True, text=True)

def screencap(name):
    cmd = ['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p']
    raw = subprocess.check_output(cmd)
    p1 = os.path.join(ARTIFACTS_DIR, name)
    p2 = os.path.join(EVIDENCE_DIR, name)
    with open(p1, 'wb') as f:
        f.write(raw)
    with open(p2, 'wb') as f:
        f.write(raw)
    print(f"Captured {name}")

print("1. Restarting app...")
adb(['shell', 'am', 'force-stop', 'com.aifaceattendance.mobile_app'])
time.sleep(1)
adb(['shell', 'monkey', '-p', 'com.aifaceattendance.mobile_app', '-c', 'android.intent.category.LAUNCHER', '1'])
time.sleep(3.0)

print("2. Entering username...")
adb(['shell', 'input', 'tap', '540', '1390'])
time.sleep(0.5)
adb(['shell', 'input', 'text', 'principal'])
time.sleep(0.5)
# Hide keyboard
adb(['shell', 'input', 'keyevent', '4'])
time.sleep(0.6)

print("3. Entering password...")
adb(['shell', 'input', 'tap', '540', '1610'])
time.sleep(0.5)
adb(['shell', 'input', 'text', 'PrincipalPass123'])
adb(['shell', 'input', 'text', r'\!'])
time.sleep(0.5)
# Hide keyboard
adb(['shell', 'input', 'keyevent', '4'])
time.sleep(0.6)

print("4. Tapping Sign In...")
adb(['shell', 'input', 'tap', '540', '1900'])
time.sleep(4.0)

# 1. Overview Tab
print("5. Capturing Overview Tab...")
screencap('02_VIVO_V229_PRINCIPAL_OVERVIEW.png')

# 2. Tap Attendance Tab
# Principal tabs are: Overview, Attendance, Reports, etc.
# On 1080x2400 portrait, TabBar is below AppBar, around y=310
# Tab 1 (Overview) is at ~150, Tab 2 (Attendance) is at ~360, Tab 3 (Reports) is at ~570
print("6. Tapping Attendance Tab...")
adb(['shell', 'input', 'tap', '360', '310'])
time.sleep(2.0)
screencap('03_VIVO_V229_PRINCIPAL_ATTENDANCE.png')

# 3. Tap Reports Tab
print("7. Tapping Reports Tab...")
adb(['shell', 'input', 'tap', '570', '310'])
time.sleep(2.0)
screencap('04_VIVO_V229_PRINCIPAL_REPORTS.png')

# 4. Open Profile Popup Menu (top right avatar at ~1020, 160)
print("8. Opening Profile Menu...")
adb(['shell', 'input', 'tap', '1020', '160'])
time.sleep(1.5)
screencap('05_VIVO_V229_PRINCIPAL_PROFILE_MENU.png')

print("All screenshots captured successfully!")

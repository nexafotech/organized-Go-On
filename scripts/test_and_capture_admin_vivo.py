import subprocess
import time
import os
import sys

DEVICE_ID = '10BE3H02PL0007Y'
PACKAGE = 'com.aifaceattendance.mobile_app'
ACTIVITY = f'{PACKAGE}/.MainActivity'
ARTIFACT_DIR = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8'
LOCAL_DIR = r'GO-ON_FINAL_AUDIT\SCREENSHOTS\MOBILE'

def run_adb(args):
    cmd = ['adb', '-s', DEVICE_ID] + args
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.strip()

def screencap(filename):
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    os.makedirs(LOCAL_DIR, exist_ok=True)
    art_path = os.path.join(ARTIFACT_DIR, filename)
    loc_path = os.path.join(LOCAL_DIR, filename)
    
    # Use binary capture
    cmd = ['adb', '-s', DEVICE_ID, 'exec-out', 'screencap', '-p']
    res = subprocess.run(cmd, stdout=subprocess.PIPE)
    if res.returncode == 0 and len(res.stdout) > 1000:
        with open(art_path, 'wb') as f:
            f.write(res.stdout)
        with open(loc_path, 'wb') as f:
            f.write(res.stdout)
        print(f"Captured screenshot: {filename} ({len(res.stdout)} bytes)")
        return True
    else:
        print(f"Failed to capture screenshot {filename}")
        return False

def main():
    print(f"Connecting to device {DEVICE_ID}...")
    run_adb(['reverse', 'tcp:8000', 'tcp:8000'])
    
    apk_path = r'mobile\build\app\outputs\flutter-apk\app-release.apk'
    if not os.path.exists(apk_path):
        print(f"APK not found at {apk_path}")
        return False
        
    print(f"Installing {apk_path} on {DEVICE_ID}...")
    install_res = run_adb(['install', '-r', apk_path])
    print(f"Install result: {install_res}")
    
    # Launch app
    print("Launching app...")
    run_adb(['shell', 'am', 'force-stop', PACKAGE])
    time.sleep(1)
    run_adb(['shell', 'am', 'start', '-n', ACTIVITY])
    time.sleep(4)
    
    # Check if already logged in or on login screen
    screencap('01_VIVO_V2210_INITIAL.png')
    
    print("Device workflow ready for navigation and capture.")
    return True

if __name__ == '__main__':
    main()

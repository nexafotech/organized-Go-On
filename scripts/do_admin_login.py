import subprocess
import time
import os

DEVICE_ID = '10BE3H02PL0007Y'
ARTIFACT_DIR = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8'
LOCAL_DIR = r'GO-ON_FINAL_AUDIT\SCREENSHOTS\MOBILE'

def run_adb(args):
    cmd = ['adb', '-s', DEVICE_ID] + args
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.strip()

def tap(x, y):
    run_adb(['shell', 'input', 'tap', str(x), str(y)])
    time.sleep(0.4)

def screencap(filename):
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    os.makedirs(LOCAL_DIR, exist_ok=True)
    art_path = os.path.join(ARTIFACT_DIR, filename)
    loc_path = os.path.join(LOCAL_DIR, filename)
    
    cmd = ['adb', '-s', DEVICE_ID, 'exec-out', 'screencap', '-p']
    res = subprocess.run(cmd, stdout=subprocess.PIPE)
    if res.returncode == 0 and len(res.stdout) > 1000:
        with open(art_path, 'wb') as f:
            f.write(res.stdout)
        with open(loc_path, 'wb') as f:
            f.write(res.stdout)
        print(f"Captured: {filename} ({len(res.stdout)} bytes)")
        return True
    return False

def main():
    run_adb(['reverse', 'tcp:8000', 'tcp:8000'])
    
    # 1. Tap Username
    print("Selecting Username...")
    tap(540, 1391)
    run_adb(['shell', 'input', 'keyevent', 'KEYCODE_MOVE_END'])
    for _ in range(40):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'admin'])
    time.sleep(0.5)
    
    # 2. Tap Password
    print("Selecting Password...")
    tap(540, 1570)
    run_adb(['shell', 'input', 'keyevent', 'KEYCODE_MOVE_END'])
    for _ in range(40):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'AdminPass123'])
    time.sleep(0.2)
    run_adb(['shell', 'input', 'text', r'\!'])
    time.sleep(0.5)
    
    # 3. Dismiss keyboard
    print("Dismissing keyboard...")
    run_adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(1.0)
    
    # 4. Tap Sign In
    print("Tapping Sign In...")
    tap(540, 1854)
    print("Waiting 5s for dashboard...")
    time.sleep(5.0)
    
    screencap('18_VIVO_ADMIN_DASHBOARD_ALIGNED.png')
    print("Completed!")

if __name__ == '__main__':
    main()

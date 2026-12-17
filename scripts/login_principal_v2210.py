import subprocess
import time
import os
import re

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

def dump_nodes():
    res = subprocess.run(['adb', '-s', DEVICE_ID, 'exec-out', 'uiautomator', 'dump', '/dev/tty'],
                         stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.split('<node')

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
    print("1. Entering Principal username...")
    tap(540, 1391)
    time.sleep(0.6)
    for _ in range(40):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'principal'])
    time.sleep(0.6)
    
    # 2. Find Password field location
    nodes = dump_nodes()
    pw_bounds = None
    for n in nodes:
        if 'EditText' in n and 'hint="Password' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                pw_bounds = tuple(map(int, m.groups()))
                break
                
    if pw_bounds:
        cx = (pw_bounds[0] + pw_bounds[2]) // 2
        cy = (pw_bounds[1] + pw_bounds[3]) // 2
        print(f"2. Entering Principal password at ({cx}, {cy})...")
        tap(cx, cy)
        time.sleep(0.5)
        for _ in range(40):
            run_adb(['shell', 'input', 'keyevent', '67'])
        run_adb(['shell', 'input', 'text', 'PrincipalPass123'])
        time.sleep(0.2)
        run_adb(['shell', 'input', 'text', r'\!'])
        time.sleep(0.5)
        
    # 3. Dismiss keyboard
    run_adb(['shell', 'input', 'keyevent', '111'])
    time.sleep(0.8)
    
    # 4. Tap Sign In
    nodes = dump_nodes()
    for n in nodes:
        if 'content-desc="Sign In"' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                b = tuple(map(int, m.groups()))
                cx = (b[0] + b[2]) // 2
                cy = (b[1] + b[3]) // 2
                print(f"3. Tapping Sign In at ({cx}, {cy})...")
                tap(cx, cy)
                break
                
    print("Waiting 5s for Principal Dashboard...")
    time.sleep(5.0)
    
    # Capture Overview
    screencap('02_VIVO_V2210_PRINCIPAL_OVERVIEW.png')
    
    # Switch to Attendance Tab (Tab 3 of 6)
    nodes = dump_nodes()
    for n in nodes:
        if 'Attendance' in n and 'Tab' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                b = tuple(map(int, m.groups()))
                cx = (b[0] + b[2]) // 2
                cy = (b[1] + b[3]) // 2
                print(f"Navigating to Attendance Tab at ({cx}, {cy})...")
                tap(cx, cy)
                time.sleep(3.0)
                screencap('03_VIVO_V2210_PRINCIPAL_ATTENDANCE.png')
                break

    # Switch to Reports Tab (Tab 4 of 6)
    nodes = dump_nodes()
    for n in nodes:
        if 'Reports' in n and 'Tab' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                b = tuple(map(int, m.groups()))
                cx = (b[0] + b[2]) // 2
                cy = (b[1] + b[3]) // 2
                print(f"Navigating to Reports Tab at ({cx}, {cy})...")
                tap(cx, cy)
                time.sleep(3.0)
                screencap('04_VIVO_V2210_PRINCIPAL_REPORTS.png')
                break

    print("Principal portal capture sequence completed!")

if __name__ == '__main__':
    main()

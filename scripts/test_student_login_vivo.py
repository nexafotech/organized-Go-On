import subprocess
import time
import os
import re

DEVICE_ID = '10BE3H02PL0007Y'
ARTIFACT_DIR = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8'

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

def main():
    run_adb(['reverse', 'tcp:8000', 'tcp:8000'])
    
    # 1. Tap Username
    print("1. Entering Student Roll Number 721025149007...")
    tap(540, 1391)
    time.sleep(0.5)
    for _ in range(35):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', '721025149007'])
    time.sleep(0.5)
    
    # 2. Tap Password
    nodes = dump_nodes()
    for n in nodes:
        if 'EditText' in n and 'hint="Password' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                cx = (int(m.group(1)) + int(m.group(3))) // 2
                cy = (int(m.group(2)) + int(m.group(4))) // 2
                print(f"2. Entering Password at ({cx}, {cy})...")
                tap(cx, cy)
                break
                
    time.sleep(0.4)
    for _ in range(35):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'Student@123'])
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
                cx = (int(m.group(1)) + int(m.group(3))) // 2
                cy = (int(m.group(2)) + int(m.group(4))) // 2
                print(f"3. Tapping Sign In at ({cx}, {cy})...")
                tap(cx, cy)
                break
                
    print("Waiting 5s for dashboard...")
    time.sleep(5.0)
    
    # Capture screen
    with open(os.path.join(ARTIFACT_DIR, 'VIVO_STUDENT_LOGGED_IN.png'), 'wb') as f:
        subprocess.run(['adb', '-s', DEVICE_ID, 'exec-out', 'screencap', '-p'], stdout=f)
    print("Captured VIVO_STUDENT_LOGGED_IN.png")

if __name__ == '__main__':
    main()

import subprocess
import time
import os

DEVICE_ID = '10BE3H02PL0007Y'

def run_adb(args):
    cmd = ['adb', '-s', DEVICE_ID] + args
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.strip()

def tap(x, y):
    run_adb(['shell', 'input', 'tap', str(x), str(y)])
    time.sleep(0.4)

def main():
    # 1. Dismiss any current keyboard
    run_adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(0.5)
    
    # 2. Tap Username
    tap(540, 1357)
    time.sleep(0.5)
    run_adb(['shell', 'input', 'keyevent', 'KEYCODE_MOVE_END'])
    for _ in range(30):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'admin'])
    time.sleep(0.5)
    
    # 3. Tab to Password field
    run_adb(['shell', 'input', 'keyevent', '61']) # TAB
    time.sleep(0.5)
    run_adb(['shell', 'input', 'text', 'AdminPass123'])
    time.sleep(0.2)
    run_adb(['shell', 'input', 'text', r'\!'])
    time.sleep(0.5)
    
    # 4. Dismiss keyboard
    run_adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(1.0)
    
    # 5. Check what is in the fields
    res = subprocess.run(['adb', '-s', DEVICE_ID, 'exec-out', 'uiautomator', 'dump', '/dev/tty'],
                         stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    for node in res.stdout.split('<node'):
        if 'EditText' in node or 'Sign In' in node:
            print(node)
            
    # 6. Tap Sign In
    # Find Sign In button bounds
    for node in res.stdout.split('<node'):
        if 'content-desc="Sign In"' in node:
            import re
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', node)
            if m:
                x1, y1, x2, y2 = map(int, m.groups())
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                print(f"Tapping Sign In at ({cx}, {cy})...")
                tap(cx, cy)
                break

if __name__ == '__main__':
    main()

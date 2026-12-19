import subprocess
import time
import re

DEVICE_ID = '10BE3H02PL0007Y'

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
    
    # Tap Username
    print("1. Tapping username field...")
    tap(540, 1391)
    time.sleep(0.8)
    for _ in range(40):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'admin'])
    time.sleep(0.8)
    
    # Dump hierarchy to find Password field location now
    print("2. Finding password field location...")
    nodes = dump_nodes()
    pw_bounds = None
    for n in nodes:
        if 'EditText' in n and 'hint="Password' in n:
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                pw_bounds = tuple(map(int, m.groups()))
                print(f"Password field currently at: {pw_bounds}")
                break
                
    if pw_bounds:
        cx = (pw_bounds[0] + pw_bounds[2]) // 2
        cy = (pw_bounds[1] + pw_bounds[3]) // 2
        print(f"Tapping password field at ({cx}, {cy})...")
        tap(cx, cy)
        time.sleep(0.5)
        for _ in range(40):
            run_adb(['shell', 'input', 'keyevent', '67'])
        run_adb(['shell', 'input', 'text', 'AdminPass123'])
        time.sleep(0.2)
        run_adb(['shell', 'input', 'text', r'\!'])
        time.sleep(0.5)
    else:
        print("Could not find password field node!")
        return

    # Dismiss keyboard using IME hide command or KEYCODE_BACK
    print("3. Dismissing keyboard...")
    run_adb(['shell', 'input', 'keyevent', '111']) # Escape
    time.sleep(1.0)
    
    # Check if keyboard is still up, if so press Back
    nodes = dump_nodes()
    has_signin = False
    for n in nodes:
        if 'content-desc="Sign In"' in n:
            has_signin = True
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
            if m:
                b = tuple(map(int, m.groups()))
                cx = (b[0] + b[2]) // 2
                cy = (b[1] + b[3]) // 2
                print(f"4. Tapping Sign In at ({cx}, {cy})...")
                tap(cx, cy)
                break
                
    if not has_signin:
        print("Sign In button not visible yet, pressing Back to close keyboard...")
        run_adb(['shell', 'input', 'keyevent', '4'])
        time.sleep(1.0)
        nodes = dump_nodes()
        for n in nodes:
            if 'content-desc="Sign In"' in n:
                m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
                if m:
                    b = tuple(map(int, m.groups()))
                    cx = (b[0] + b[2]) // 2
                    cy = (b[1] + b[3]) // 2
                    print(f"Tapping Sign In at ({cx}, {cy})...")
                    tap(cx, cy)
                    break

    print("Waiting 5s for dashboard transition...")
    time.sleep(5.0)

if __name__ == '__main__':
    main()

import os
import subprocess

def inspect_apk(path):
    print("Checking:", path)
    if not os.path.exists(path):
        print("  File not found!")
        return
    res = subprocess.run(f'aapt dump badging "{path}"', shell=True, capture_output=True, text=True)
    if res.stdout:
        for line in res.stdout.splitlines():
            if "package:" in line:
                print(" ", line)
    else:
        print("  aapt output empty or aapt not on PATH")

inspect_apk("dist/go-On-latest.apk")
inspect_apk("dist/go-On-latest-debug.apk")
inspect_apk("mobile/build/app/outputs/flutter-apk/app-release.apk")

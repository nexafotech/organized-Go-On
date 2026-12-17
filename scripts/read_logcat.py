import subprocess

cmd = ["adb", "logcat", "-d", "-v", "time"]
res = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")

lines = res.stdout.splitlines()
print(f"Total logcat lines: {len(lines)}")

keywords = ["firebase", "fcm", "device_token", "device-token", "notification", "token", "aiface", "push"]

matches = []
for line in lines:
    low = line.lower()
    if any(k in low for k in keywords):
        matches.append(line)

print(f"Found {len(matches)} matching logcat lines. Showing last 60:")
for m in matches[-60:]:
    print(m)

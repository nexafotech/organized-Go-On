import os
import re

MOBILE_LIB = r"e:\originalam\mobile\lib"

issues = []

def scan_file(filepath):
    rel = os.path.relpath(filepath, MOBILE_LIB)
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    in_row = False
    row_start_line = 0
    row_bracket_depth = 0

    for i, line in enumerate(lines):
        line_num = i + 1
        stripped = line.strip()

        # Check hardcoded large widths
        width_match = re.search(r'\bwidth:\s*([0-9]{3,})\b', line)
        if width_match:
            val = int(width_match.group(1))
            if val > 320:
                issues.append({
                    "file": rel,
                    "line": line_num,
                    "type": "FIXED_WIDTH_OVERFLOW",
                    "details": f"Fixed width {val}px exceeds narrow mobile viewport (320px)",
                    "code": stripped
                })

        # Check SizedBox without width constraint in tight layouts
        if "Table(" in line and "SingleChildScrollView" not in "".join(lines[max(0, i-10):i]):
            issues.append({
                "file": rel,
                "line": line_num,
                "type": "UNSCROLLED_TABLE",
                "details": "Table widget without horizontal SingleChildScrollView may overflow horizontally",
                "code": stripped
            })

        # Check font sizes too small (< 10)
        font_match = re.search(r'fontSize:\s*([0-9]+(?:\.[0-9]+)?)\b', line)
        if font_match:
            size = float(font_match.group(1))
            if size < 10.0 and size > 0:
                issues.append({
                    "file": rel,
                    "line": line_num,
                    "type": "UNREADABLE_FONT_SIZE",
                    "details": f"Font size {size}sp is below minimum readable mobile standard (10sp)",
                    "code": stripped
                })

        # Check missing SafeArea on Scaffold body
        if "Scaffold(" in line:
            # check next 15 lines for safeArea
            sub = "".join(lines[i:min(len(lines), i+15)])
            if "body:" in sub and "SafeArea" not in sub and "extendBodyBehindAppBar: true" in sub:
                issues.append({
                    "file": rel,
                    "line": line_num,
                    "type": "STATUS_BAR_OVERLAP_RISK",
                    "details": "Scaffold extends behind app bar without explicit SafeArea wrapper",
                    "code": stripped
                })

print("Scanning Flutter codebase for mobile layout and UI issues...")
for root, dirs, files in os.walk(MOBILE_LIB):
    for file in files:
        if file.endswith(".dart"):
            scan_file(os.path.join(root, file))

print(f"Total potential issues detected: {len(issues)}")
for iss in issues[:30]:
    print(f"[{iss['type']}] {iss['file']}:{iss['line']} -> {iss['details']}")
    print(f"   Code: {iss['code']}")

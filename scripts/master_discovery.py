import os
import re
import json

ROOT = r"e:\originalam"
APP_DIR = os.path.join(ROOT, "app")
MOBILE_DIR = os.path.join(ROOT, "mobile")

print("=== STARTING COMPLETE DISCOVERY ACROSS GO-ON REPOSITORY ===")

# 1. Discover Backend APIs
api_dir = os.path.join(APP_DIR, "api")
endpoints = []

for root, _, files in os.walk(api_dir):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(root, f)
            rel_path = os.path.relpath(path, ROOT)
            with open(path, "r", encoding="utf-8", errors="ignore") as file:
                content = file.read()
                # Find @router.(get|post|put|delete|patch)
                matches = re.finditer(r'@router\.(get|post|put|delete|patch)\(\s*["\']([^"\']+)["\']', content)
                for m in matches:
                    method = m.group(1).upper()
                    ep = m.group(2)
                    endpoints.append({
                        "file": rel_path,
                        "method": method,
                        "endpoint": ep
                    })

print(f"Total API Endpoints discovered: {len(endpoints)}")

# 2. Discover Flutter Screens, Dialogs, Sheets
mobile_lib = os.path.join(MOBILE_DIR, "lib")
flutter_screens = []
flutter_controls = []

for root, _, files in os.walk(mobile_lib):
    for f in files:
        if f.endswith(".dart"):
            path = os.path.join(root, f)
            rel_path = os.path.relpath(path, ROOT)
            with open(path, "r", encoding="utf-8", errors="ignore") as file:
                lines = file.readlines()
                for i, line in enumerate(lines):
                    # Classes
                    class_m = re.match(r'class\s+([A-Za-z0-9_]+)\s+extends\s+(StatefulWidget|StatelessWidget)', line.strip())
                    if class_m:
                        c_name = class_m.group(1)
                        # Determine portal / module
                        portal = "Common"
                        if "admin" in rel_path: portal = "Super Admin"
                        elif "principal" in rel_path: portal = "Principal"
                        elif "hod" in rel_path: portal = "HOD"
                        elif "faculty" in rel_path: portal = "Faculty"
                        elif "student" in rel_path: portal = "Student"
                        elif "auth" in rel_path: portal = "Authentication"
                        
                        flutter_screens.append({
                            "portal": portal,
                            "class": c_name,
                            "file": rel_path,
                            "line": i + 1
                        })
                    
                    # Controls: ElevatedButton, OutlinedButton, TextButton, IconButton, DropdownButton, Switch, Checkbox, TextField, Tab
                    ctrl_m = re.search(r'(ElevatedButton|OutlinedButton|TextButton|IconButton|DropdownButton|DropdownButtonFormField|Switch|Checkbox|TextField|TextFormField|Tab|PopupMenuButton|ListTile|FloatingActionButton)', line)
                    if ctrl_m:
                        flutter_controls.append({
                            "type": ctrl_m.group(1),
                            "file": rel_path,
                            "line": i + 1
                        })

print(f"Total Flutter Screens/Widgets discovered: {len(flutter_screens)}")
print(f"Total Flutter Interactive Controls discovered: {len(flutter_controls)}")

# 3. Discover Web Admin Controls in static/js/admin_app.js and templates
web_controls = []
admin_js = os.path.join(APP_DIR, "static", "js", "admin_app.js")
if os.path.exists(admin_js):
    with open(admin_js, "r", encoding="utf-8", errors="ignore") as f:
        js_content = f.read()
        # Find functions, modals, click handlers
        btn_matches = re.findall(r'document\.(?:getElementById|querySelector(?:All)?)\(["\']([^"\']+)["\']\)\.addEventListener\(["\']click["\']', js_content)
        func_matches = re.findall(r'function\s+([A-Za-z0-9_]+)\s*\(', js_content)
        web_controls.append({"type": "click_listeners", "count": len(btn_matches), "samples": btn_matches[:10]})
        web_controls.append({"type": "js_functions", "count": len(func_matches), "samples": func_matches[:10]})

print(f"Web Admin Controls summary: {web_controls}")

# Write raw discovery json
out_json = os.path.join(ROOT, "GO_ON_MASTER_DISCOVERY.json")
with open(out_json, "w", encoding="utf-8") as f:
    json.dump({
        "endpoints": endpoints,
        "flutter_screens": flutter_screens,
        "flutter_controls_count": len(flutter_controls),
        "web_controls": web_controls
    }, f, indent=2)

print(f"Discovery complete. Saved raw discovery data to {out_json}")

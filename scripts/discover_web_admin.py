import re

with open(r'e:\originalam\app\templates\admin_panel.html', 'r', encoding='utf-8', errors='ignore') as f:
    html = f.read()

# Find navigation sections
nav_sections = re.findall(r'data-section=["\']([^"\']+)["\']', html)
nav_set = sorted(list(set(nav_sections)))
print(f"Discovered Web Admin Sections/Tabs ({len(nav_set)}):")
for s in nav_set:
    print(f"  - {s}")

# Find modals
modals = re.findall(r'id=["\']([A-Za-z0-9_-]*[Mm]odal[A-Za-z0-9_-]*)["\']', html)
modals_set = sorted(list(set(modals)))
print(f"\nDiscovered Web Modals ({len(modals_set)}):")
for m in modals_set:
    print(f"  - {m}")

# Find buttons
buttons = re.findall(r'<button[^>]*id=["\']([^"\']+)["\']', html)
btn_set = sorted(list(set(buttons)))
print(f"\nDiscovered Web Buttons with ID ({len(btn_set)}):")
for b in btn_set[:20]:
    print(f"  - {b}")

# Find tab sections
tabs = re.findall(r'id=["\']tab-([A-Za-z0-9_-]+)["\']', html)
tabs_set = sorted(list(set(tabs)))
print(f"\nDiscovered Web Admin Tabs ({len(tabs_set)}):")
for t in tabs_set:
    print(f"  - tab-{t}")

# Find switchTab calls in sidebar
sidebar_menu = re.findall(r'onclick=["\']switchTab\(["\']([^"\']+)["\']\)["\']', html)
print(f"\nDiscovered switchTab destinations ({len(set(sidebar_menu))}):")
for d in sorted(list(set(sidebar_menu))):
    print(f"  - {d}")

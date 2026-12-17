import glob
import re

for filepath in sorted(glob.glob('app/api/admin*.py')):
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()
    routes = re.findall(r'@router\.(get|post|put|delete|patch)\(["\']([^"\']+)["\']', text)
    print(f"\n--- {filepath} ({len(routes)} routes) ---")
    for method, path in routes[:15]:
        print(f"  {method.upper():6} {path}")
    if len(routes) > 15:
        print(f"  ... and {len(routes)-15} more")

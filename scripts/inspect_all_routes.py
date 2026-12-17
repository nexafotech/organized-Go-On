import sys, os
sys.path.insert(0, os.path.abspath("."))
import json
from app.main import app

all_endpoints = []

def extract_routes(routes, prefix=""):
    for r in routes:
        if hasattr(r, "routes"):
            new_prefix = prefix + getattr(r, "prefix", "")
            extract_routes(r.routes, new_prefix)
        elif hasattr(r, "methods") and hasattr(r, "path"):
            methods = list(r.methods)
            full_path = prefix + r.path
            name = getattr(r, "name", "")
            all_endpoints.append({"path": full_path, "methods": methods, "name": name})

extract_routes(app.routes)
print(f"Total API Endpoints: {len(all_endpoints)}")

modules = {}
for ep in all_endpoints:
    p = ep["path"]
    parts = p.split("/")
    # e.g. /api/v1/admin/users -> module: admin
    mod = parts[3] if len(parts) > 3 else (parts[2] if len(parts) > 2 else "root")
    modules.setdefault(mod, []).append(ep)

for mod, eps in sorted(modules.items()):
    print(f"  Module '{mod}': {len(eps)} endpoints")

with open("scripts/full_endpoint_inventory.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_endpoints": len(all_endpoints),
        "modules": {k: len(v) for k, v in modules.items()},
        "endpoints": all_endpoints
    }, f, indent=2)

print("Saved full endpoint inventory to scripts/full_endpoint_inventory.json")

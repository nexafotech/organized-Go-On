import sys, os
sys.path.insert(0, os.path.abspath("."))
import json
from app.main import app
from app.core.database import engine, Base
import sqlalchemy

print("=== 1. API ROUTE INVENTORY ===")
routes = []
for route in app.routes:
    if hasattr(route, "methods"):
        methods = list(route.methods)
        path = route.path
        name = getattr(route, "name", "")
        routes.append({"path": path, "methods": methods, "name": name})

print(f"Total API Routes Registered: {len(routes)}")

# Categorize routes
categories = {}
for r in routes:
    p = r["path"]
    prefix = p.split("/")[2] if len(p.split("/")) > 2 else "root"
    categories.setdefault(prefix, []).append(r)

for cat, r_list in sorted(categories.items()):
    print(f"  - {cat:<20}: {len(r_list)} endpoints")

print("\n=== 2. DATABASE MODELS & TABLES ===")
inspector = sqlalchemy.inspect(engine)
tables = inspector.get_table_names()
print(f"Total Database Tables: {len(tables)}")
for t in sorted(tables):
    cols = inspector.get_columns(t)
    print(f"  - {t:<30}: {len(cols)} columns")

with open("scripts/inventory_data.json", "w", encoding="utf-8") as f:
    json.dump({
        "total_routes": len(routes),
        "categories": {k: len(v) for k, v in categories.items()},
        "routes": routes,
        "tables": {t: [c["name"] for c in inspector.get_columns(t)] for t in tables}
    }, f, indent=2)

print("\nWrote inventory to scripts/inventory_data.json")

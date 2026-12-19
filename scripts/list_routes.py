from app.main import app
for route in app.routes:
    if hasattr(route, 'path') and any(k in route.path for k in ['attendance', 'report', 'student', 'class', 'analytics']):
        methods = list(getattr(route, 'methods', []))
        print(f"{route.path} {methods}")

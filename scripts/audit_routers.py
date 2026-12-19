import os
import re

router_files = [
    'app/api/admin.py',
    'app/api/admin_export.py',
    'app/api/admin_sessions.py',
    'app/api/admin_enrollment.py',
    'app/api/admin_settings.py',
    'app/api/admin_app_updates.py',
    'app/api/admin_hod_integration.py',
    'app/api/admin_faculty_accountability.py',
    'app/api/admin_web.py',
    'app/api/notifications.py',
    'app/api/app_updates.py',
    'app/api/holidays.py'
]

for rf in router_files:
    if os.path.exists(rf):
        with open(rf, 'r', encoding='utf-8') as f:
            content = f.read()
        routers = re.findall(r'(\w+)\s*=\s*APIRouter\((.*?)\)', content, re.DOTALL)
        print(f"=== {rf} ===")
        for name, args in routers:
            cleaned_args = " ".join(args.split())
            print(f"  {name} = APIRouter({cleaned_args})")

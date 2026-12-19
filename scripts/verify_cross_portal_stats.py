import os, sys, json
sys.path.insert(0, ".")
import httpx
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token
from app.engines.policy_engine import AttendancePolicyEngine

BASE_URL = "http://127.0.0.1:8000"

db = SessionLocal()
admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
hod = db.query(User).filter(User.role == UserRole.HOD).first()
admin_token = create_access_token(str(admin.id), admin.role.value)
hod_token = create_access_token(str(hod.id), hod.role.value)

# 1. Start support mode session to inspect ABISHEK A (id=2)
admin_inspect_resp = httpx.post(
    f"{BASE_URL}/api/v1/admin/support/start",
    json={"admin_password": "AdminPass123!", "target_student_id": 2, "reason": "Cross-portal policy audit"},
    headers={"Authorization": f"Bearer {admin_token}"}
)
assert admin_inspect_resp.status_code == 200, f"Support mode start failed: {admin_inspect_resp.text}"
sess_id = admin_inspect_resp.json()["session_id"]

inspect_data = httpx.get(
    f"{BASE_URL}/api/v1/admin/support/{sess_id}/inspect",
    headers={"Authorization": f"Bearer {admin_token}"}
).json()

# End support mode session
httpx.post(
    f"{BASE_URL}/api/v1/admin/support/{sess_id}/end",
    headers={"Authorization": f"Bearer {admin_token}"}
)

admin_pct = inspect_data["attendance"]["percentage"]
admin_total = inspect_data["attendance"]["total"]
admin_pres = inspect_data["attendance"]["present"]
print(f"Super Admin Support Mode Inspection: {admin_pct}% ({admin_pres}/{admin_total})")

# 2. Check HOD Portal Student Detail
hod_stu_resp = httpx.get(
    f"{BASE_URL}/api/v1/hod/students/2",
    headers={"Authorization": f"Bearer {hod_token}"}
)
assert hod_stu_resp.status_code == 200, f"HOD student detail failed: {hod_stu_resp.text}"
hod_data = hod_stu_resp.json()
hod_pct = hod_data.get("overall_percentage") or hod_data.get("attendance_percentage") or hod_data.get("percentage")
print(f"HOD Portal Student Detail: {hod_pct}% ({hod_data.get('attended_classes')}/{hod_data.get('total_classes')})")

assert admin_pct == hod_pct, f"Discrepancy: Admin {admin_pct}% != HOD {hod_pct}%"

# 3. Check Policy Engine Direct Calculation
engine = AttendancePolicyEngine(db)
direct = engine.calculate_student_attendance(2)
db.close()

direct_pct = direct["percentage"]
direct_total = direct["total"]
direct_pres = direct["present"]
print(f"Authoritative Policy Engine Direct: {direct_pct}% ({direct_pres}/{direct_total})")
assert admin_pct == direct_pct, f"Discrepancy: Admin {admin_pct}% != Engine {direct_pct}%"

print("SUCCESS: 100% Cross-portal attendance consistency confirmed across Super Admin, HOD, and Policy Engine!")

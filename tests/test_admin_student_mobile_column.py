import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.user import User, UserRole

client = TestClient(app)

def test_admin_student_mobile_integration():
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
    db.close()

    admin_token = create_access_token(subject=str(admin_user.id), role="admin")
    student_token = create_access_token(subject=str(student_user.id), role="student")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    student_headers = {"Authorization": f"Bearer {student_token}"}

    # 1. Unauthenticated request rejected with 401
    res_unauth = client.get("/api/v1/admin/students")
    assert res_unauth.status_code == 401

    # 2. Student role request rejected with 403 (Privacy protection)
    res_stu = client.get("/api/v1/admin/students", headers=student_headers)
    assert res_stu.status_code == 403

    # 3. Admin list includes phone field and correct mapping
    res_list = client.get("/api/v1/admin/students", headers=admin_headers)
    assert res_list.status_code == 200
    students = res_list.json()
    assert len(students) > 0

    student_map = {s["roll_number"]: s for s in students}

    # Student 721025149001: no phone stored -> phone is None (rendered as "—" in UI)
    assert "721025149001" in student_map
    assert student_map["721025149001"]["phone"] is None

    # Student 721025149002: phone stored -> exact phone returned
    assert "721025149002" in student_map
    assert student_map["721025149002"]["phone"] == "+91 96596 06660"

    # Student 721025149046: phone stored -> exact phone returned
    assert "721025149046" in student_map
    assert student_map["721025149046"]["phone"] == "+91 9442883003"

    # 4. Search by phone number
    res_search = client.get("/api/v1/admin/students?search=96596", headers=admin_headers)
    assert res_search.status_code == 200
    search_items = res_search.json()
    assert any(s["roll_number"] == "721025149002" for s in search_items)

    # 5. Create student with phone number and verify persistence
    test_roll = "TEST_PHONE_E2E"
    db = SessionLocal()
    existing = db.query(Student).filter(Student.roll_number == test_roll).first()
    if existing:
        db.delete(existing)
        db.commit()
    db.close()

    create_payload = {
        "roll_number": test_roll,
        "full_name": "Test Mobile Student",
        "email": "testmobilee2e@college.edu",
        "phone": "+91 98888 77777",
        "is_active": True,
        "generate_temporary": True
    }
    res_create = client.post("/api/v1/admin/students", json=create_payload, headers=admin_headers)
    assert res_create.status_code == 201
    created_id = res_create.json()["id"]
    assert res_create.json()["phone"] == "+91 98888 77777"

    # 6. Update student phone number
    res_up = client.put(f"/api/v1/admin/students/{created_id}", json={"phone": "+91 91111 22222"}, headers=admin_headers)
    assert res_up.status_code == 200
    assert res_up.json()["phone"] == "+91 91111 22222"

    # 7. Clear student phone number (empty string -> None)
    res_clr = client.put(f"/api/v1/admin/students/{created_id}", json={"phone": ""}, headers=admin_headers)
    assert res_clr.status_code == 200
    assert res_clr.json()["phone"] is None

    # Cleanup
    client.delete(f"/api/v1/admin/students/{created_id}", headers=admin_headers)

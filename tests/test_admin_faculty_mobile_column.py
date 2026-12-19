import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty

client = TestClient(app)

def test_admin_faculty_mobile_integration():
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
    db.close()

    admin_token = create_access_token(subject=str(admin_user.id), role="admin")
    student_token = create_access_token(subject=str(student_user.id), role="student")
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    student_headers = {"Authorization": f"Bearer {student_token}"}

    # 1. Unauthenticated request rejected with 401
    res_unauth = client.get("/api/v1/admin/faculty")
    assert res_unauth.status_code == 401

    # 2. Student role request rejected with 403 (Privacy protection)
    res_stu = client.get("/api/v1/admin/faculty", headers=student_headers)
    assert res_stu.status_code == 403

    # 3. Admin list includes phone field and correct mapping
    res_list = client.get("/api/v1/admin/faculty", headers=admin_headers)
    assert res_list.status_code == 200
    faculty_list = res_list.json()
    assert len(faculty_list) > 0

    faculty_map = {f["employee_id"]: f for f in faculty_list}

    # HOD_MATHU: phone stored -> exact phone returned
    assert "HOD_MATHU" in faculty_map
    assert faculty_map["HOD_MATHU"]["phone"] == "+91 9600008480"

    # FAC03: no phone stored -> phone is None (rendered as "—" in UI)
    assert "FAC03" in faculty_map
    assert faculty_map["FAC03"]["phone"] is None

    # 4. Search by phone number
    res_search = client.get("/api/v1/admin/faculty?search=96000", headers=admin_headers)
    assert res_search.status_code == 200
    search_items = res_search.json()
    assert any(f["employee_id"] == "HOD_MATHU" for f in search_items)

    # 5. Create faculty with phone number and verify persistence
    test_emp = "EMP_PHONE_TEST"
    db = SessionLocal()
    existing_fac = db.query(Faculty).filter(Faculty.employee_id == test_emp).first()
    if existing_fac:
        user_to_del = db.query(User).filter(User.id == existing_fac.user_id).first()
        db.delete(existing_fac)
        if user_to_del:
            db.delete(user_to_del)
        db.commit()
    db.close()

    create_payload = {
        "employee_id": test_emp,
        "full_name": "Dr. Test Mobile Faculty",
        "username": "test_fac_mobile",
        "email": "testfacmobile@college.edu",
        "department": "Computer Science",
        "phone": "+91 98888 55555",
        "is_active": True,
        "generate_temporary": True
    }
    res_create = client.post("/api/v1/admin/faculty", json=create_payload, headers=admin_headers)
    assert res_create.status_code == 201
    created_id = res_create.json()["id"]
    assert res_create.json()["phone"] == "+91 98888 55555"

    # 6. Update faculty phone number
    res_up = client.put(f"/api/v1/admin/faculty/{created_id}", json={"phone": "+91 91111 33333"}, headers=admin_headers)
    assert res_up.status_code == 200
    assert res_up.json()["phone"] == "+91 91111 33333"

    # 7. Search matches updated phone number
    res_search2 = client.get("/api/v1/admin/faculty?search=91111", headers=admin_headers)
    assert res_search2.status_code == 200
    assert any(f["id"] == created_id for f in res_search2.json())

    # 8. Clear faculty phone number (empty string -> None)
    res_clr = client.put(f"/api/v1/admin/faculty/{created_id}", json={"phone": ""}, headers=admin_headers)
    assert res_clr.status_code == 200
    assert res_clr.json()["phone"] is None

    # Cleanup test faculty
    client.delete(f"/api/v1/admin/faculty/{created_id}", headers=admin_headers)

import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.academic import ClassSection
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture
def admin_headers():
    db = SessionLocal()
    admin = db.query(User).filter_by(role=UserRole.ADMIN).first()
    token = create_access_token(str(admin.id), admin.role.value if hasattr(admin.role, 'value') else str(admin.role))
    db.close()
    return {"Authorization": f"Bearer {token}"}

def test_get_class_details_assigned_and_unassigned(admin_headers):
    # 1. Fetch Class 4 (II Year CSE Cyber Security - Class 1)
    res = client.get("/api/v1/admin/classes/4", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 4
    assert data["name"] == "II Year CSE Cyber Security - Class 1"
    assert data["class_advisor_id"] is not None
    assert data["class_advisor_name"] == "Santhiya"
    assert data["class_advisor_employee_id"] == "FAC05"

    # 2. Create temporary unassigned class section
    create_res = client.post("/api/v1/admin/classes", headers=admin_headers, json={
        "name": "Automated Test Unassigned Section",
        "grade_level": "I Year",
        "academic_year": "2026-2027"
    })
    assert create_res.status_code == 201
    unassigned_class_id = create_res.json()["id"]

    try:
        # Fetch the newly created class
        res_un = client.get(f"/api/v1/admin/classes/{unassigned_class_id}", headers=admin_headers)
        assert res_un.status_code == 200
        un_data = res_un.json()
        assert un_data["id"] == unassigned_class_id
        assert un_data["class_advisor_id"] is None
        assert un_data["class_advisor_name"] is None
        assert un_data["class_advisor_employee_id"] is None

        # Assign advisor (Faculty 7 - Santhiya)
        assign_res = client.post(f"/api/v1/admin/classes/{unassigned_class_id}/advisor", headers=admin_headers, json={
            "faculty_id": 7
        })
        assert assign_res.status_code == 200
        assigned_data = assign_res.json()
        assert assigned_data["class_advisor_id"] == 7
        assert assigned_data["class_advisor_name"] == "Santhiya"
        assert assigned_data["class_advisor_employee_id"] == "FAC05"

        # Re-fetch class to confirm persistence
        refetch_res = client.get(f"/api/v1/admin/classes/{unassigned_class_id}", headers=admin_headers)
        assert refetch_res.status_code == 200
        refetch_data = refetch_res.json()
        assert refetch_data["class_advisor_id"] == 7
        assert refetch_data["class_advisor_name"] == "Santhiya"
        assert refetch_data["class_advisor_employee_id"] == "FAC05"

        # Remove advisor
        remove_res = client.delete(f"/api/v1/admin/classes/{unassigned_class_id}/advisor", headers=admin_headers)
        assert remove_res.status_code == 200

        # Confirm unassigned status
        final_res = client.get(f"/api/v1/admin/classes/{unassigned_class_id}", headers=admin_headers)
        assert final_res.status_code == 200
        assert final_res.json()["class_advisor_id"] is None

    finally:
        # Clean up test class
        del_res = client.delete(f"/api/v1/admin/classes/{unassigned_class_id}", headers=admin_headers)
        assert del_res.status_code in [200, 204]

def test_get_nonexistent_class_404(admin_headers):
    res = client.get("/api/v1/admin/classes/999999", headers=admin_headers)
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()

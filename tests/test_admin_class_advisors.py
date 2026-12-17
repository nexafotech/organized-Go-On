import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, UserRole, Faculty
from app.models.academic import ClassSection
from app.models.audit import AuditLog
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def tokens():
    db = SessionLocal()
    try:
        admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()
        student_user = db.query(User).filter(User.role == UserRole.STUDENT).first()
        faculty_user = db.query(User).filter(User.role == UserRole.FACULTY).first()
        assert admin_user is not None
        assert student_user is not None
        assert faculty_user is not None
        return {
            "admin": {"Authorization": f"Bearer {create_access_token(subject=str(admin_user.id), role='admin')}"},
            "student": {"Authorization": f"Bearer {create_access_token(subject=str(student_user.id), role='student')}"},
            "faculty": {"Authorization": f"Bearer {create_access_token(subject=str(faculty_user.id), role='faculty')}"},
        }
    finally:
        db.close()


def test_class_advisors_overview_unauthorized():
    """Unauthenticated access must return 401."""
    resp = client.get("/api/v1/admin/class-advisors")
    assert resp.status_code == 401


def test_class_advisors_overview_forbidden(tokens):
    """Non-admin roles (student, faculty) must receive 403 Forbidden."""
    resp_student = client.get("/api/v1/admin/class-advisors", headers=tokens["student"])
    assert resp_student.status_code == 403

    resp_faculty = client.get("/api/v1/admin/class-advisors", headers=tokens["faculty"])
    assert resp_faculty.status_code == 403


def test_class_advisors_overview_metrics(tokens):
    """Admin receives valid overview payload with accurate institutional metrics."""
    resp = client.get("/api/v1/admin/class-advisors", headers=tokens["admin"])
    assert resp.status_code == 200
    data = resp.json()

    assert "total_classes" in data
    assert "assigned_count" in data
    assert "unassigned_count" in data
    assert "eligible_faculty_count" in data
    assert "classes" in data
    assert "academic_years" in data
    assert "grade_levels" in data

    assert data["total_classes"] == data["assigned_count"] + data["unassigned_count"]
    assert data["total_classes"] >= 1
    assert data["eligible_faculty_count"] >= 1
    assert isinstance(data["classes"], list)

    for item in data["classes"]:
        assert "id" in item
        assert "name" in item
        assert "status" in item
        assert item["status"] in ["ASSIGNED", "UNASSIGNED"]
        if item["status"] == "ASSIGNED":
            assert item["class_advisor_id"] is not None
            assert item["class_advisor_name"] is not None
        else:
            assert item["class_advisor_id"] is None


def test_class_advisors_status_filtering(tokens):
    """Test filtering by status ASSIGNED and UNASSIGNED."""
    resp_assigned = client.get("/api/v1/admin/class-advisors?status=ASSIGNED", headers=tokens["admin"])
    assert resp_assigned.status_code == 200
    data_assigned = resp_assigned.json()
    for item in data_assigned["classes"]:
        assert item["status"] == "ASSIGNED"
        assert item["class_advisor_id"] is not None

    resp_unassigned = client.get("/api/v1/admin/class-advisors?status=UNASSIGNED", headers=tokens["admin"])
    assert resp_unassigned.status_code == 200
    data_unassigned = resp_unassigned.json()
    for item in data_unassigned["classes"]:
        assert item["status"] == "UNASSIGNED"
        assert item["class_advisor_id"] is None


def test_class_advisors_search_filtering(tokens):
    """Test search parameter against class names and faculty details."""
    resp_all = client.get("/api/v1/admin/class-advisors", headers=tokens["admin"])
    all_classes = resp_all.json()["classes"]
    target_class = all_classes[0]

    resp_search = client.get(f"/api/v1/admin/class-advisors?search={target_class['name']}", headers=tokens["admin"])
    assert resp_search.status_code == 200
    search_data = resp_search.json()
    assert any(c["id"] == target_class["id"] for c in search_data["classes"])


def test_assign_reassign_and_remove_advisor_workflow(tokens):
    """
    Test full advisor management lifecycle:
    1. Create a dedicated test class.
    2. Assign active faculty as advisor.
    3. Verify audit log.
    4. Reassign to another active faculty.
    5. Remove advisor.
    6. Verify unassigned status and audit log.
    7. Clean up test class.
    """
    db = SessionLocal()
    try:
        active_faculties = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(
            User.is_active == True
        ).limit(2).all()
        assert len(active_faculties) >= 2, "Need at least 2 active faculty for reassignment test"
        faculty_1 = active_faculties[0]
        faculty_2 = active_faculties[1]

        # 1. Create a dedicated test class
        create_resp = client.post(
            "/api/v1/admin/classes",
            json={
                "name": "CSE-Advisor-Integration-Test",
                "grade_level": "IV Year",
                "academic_year": "2026-2027"
            },
            headers=tokens["admin"]
        )
        assert create_resp.status_code == 201
        test_class_id = create_resp.json()["id"]

        try:
            # 2. Assign faculty_1 as advisor
            assign_resp = client.post(
                f"/api/v1/admin/classes/{test_class_id}/advisor",
                json={"faculty_id": faculty_1.id},
                headers=tokens["admin"]
            )
            assert assign_resp.status_code == 200
            data = assign_resp.json()
            assert data["class_advisor_id"] == faculty_1.id
            assert data["class_advisor_name"] == faculty_1.full_name
            assert data["class_advisor_employee_id"] == faculty_1.employee_id
            assert data["class_advisor_department"] == faculty_1.department

            # 3. Verify in class-advisors endpoint
            overview_resp = client.get(f"/api/v1/admin/class-advisors?search=CSE-Advisor-Integration-Test", headers=tokens["admin"])
            assert overview_resp.status_code == 200
            found = [c for c in overview_resp.json()["classes"] if c["id"] == test_class_id]
            assert len(found) == 1
            assert found[0]["status"] == "ASSIGNED"
            assert found[0]["class_advisor_id"] == faculty_1.id

            # Verify audit log for assignment
            assign_audit = db.query(AuditLog).filter(
                AuditLog.action == "ASSIGN_CLASS_ADVISOR",
                AuditLog.target == "CSE-Advisor-Integration-Test"
            ).order_by(AuditLog.id.desc()).first()
            assert assign_audit is not None
            assert faculty_1.full_name in assign_audit.details

            # 4. Reassign to faculty_2
            reassign_resp = client.post(
                f"/api/v1/admin/classes/{test_class_id}/advisor",
                json={"faculty_id": faculty_2.id},
                headers=tokens["admin"]
            )
            assert reassign_resp.status_code == 200
            reassign_data = reassign_resp.json()
            assert reassign_data["class_advisor_id"] == faculty_2.id
            assert reassign_data["class_advisor_name"] == faculty_2.full_name

            # 5. Remove advisor
            remove_resp = client.delete(
                f"/api/v1/admin/classes/{test_class_id}/advisor",
                headers=tokens["admin"]
            )
            assert remove_resp.status_code == 200
            assert "removed" in remove_resp.json()["message"].lower()

            # 6. Verify now unassigned
            overview_after_remove = client.get(f"/api/v1/admin/class-advisors?search=CSE-Advisor-Integration-Test", headers=tokens["admin"])
            found_after = [c for c in overview_after_remove.json()["classes"] if c["id"] == test_class_id]
            assert len(found_after) == 1
            assert found_after[0]["status"] == "UNASSIGNED"
            assert found_after[0]["class_advisor_id"] is None

            # Verify audit log for removal
            remove_audit = db.query(AuditLog).filter(
                AuditLog.action == "REMOVE_CLASS_ADVISOR",
                AuditLog.target == "CSE-Advisor-Integration-Test"
            ).order_by(AuditLog.id.desc()).first()
            assert remove_audit is not None

        finally:
            # 7. Clean up test class
            client.delete(f"/api/v1/admin/classes/{test_class_id}", headers=tokens["admin"])
    finally:
        db.close()


def test_assign_inactive_faculty_rejected(tokens):
    """Inactive faculty cannot be assigned as Class Advisor (HTTP 400)."""
    db = SessionLocal()
    try:
        # Check or create inactive faculty
        inactive_user = db.query(User).filter(User.role == UserRole.FACULTY, User.is_active == False).first()
        if not inactive_user:
            # Create a test inactive faculty member
            inactive_user = User(
                username="test_inactive_fac",
                email="inactive_fac@test.edu",
                hashed_password="hashed_placeholder",
                role=UserRole.FACULTY,
                is_active=False
            )
            db.add(inactive_user)
            db.commit()
            db.refresh(inactive_user)

            inactive_fac = Faculty(
                user_id=inactive_user.id,
                employee_id="FAC_INACTIVE_99",
                full_name="Dr. Inactive Tester",
                department="CSE"
            )
            db.add(inactive_fac)
            db.commit()
            db.refresh(inactive_fac)
        else:
            inactive_fac = inactive_user.faculty_profile

        target_class = db.query(ClassSection).first()
        assert target_class is not None

        resp = client.post(
            f"/api/v1/admin/classes/{target_class.id}/advisor",
            json={"faculty_id": inactive_fac.id},
            headers=tokens["admin"]
        )
        assert resp.status_code == 400
        assert "inactive" in resp.json()["detail"].lower()
    finally:
        db.close()


def test_assign_nonexistent_ids(tokens):
    """Nonexistent class or faculty returns 404."""
    resp_bad_class = client.post(
        "/api/v1/admin/classes/999999/advisor",
        json={"faculty_id": 1},
        headers=tokens["admin"]
    )
    assert resp_bad_class.status_code == 404

    db = SessionLocal()
    try:
        real_class = db.query(ClassSection).first()
        resp_bad_faculty = client.post(
            f"/api/v1/admin/classes/{real_class.id}/advisor",
            json={"faculty_id": 999999},
            headers=tokens["admin"]
        )
        assert resp_bad_faculty.status_code == 404
    finally:
        db.close()

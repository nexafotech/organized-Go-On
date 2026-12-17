import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection
from app.models.audit import AuditLog

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def advisor_fixture(db_session):
    # 1. Super Admin
    admin_user = User(
        username="super_admin",
        email="superadmin@college.edu",
        hashed_password=get_password_hash("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    db_session.add(admin_user)
    db_session.flush()

    # 2. Eligible Active Faculty 1
    fac1_user = User(
        username="fac_santhiya",
        email="santhiya@college.edu",
        hashed_password=get_password_hash("FacPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    db_session.add(fac1_user)
    db_session.flush()

    faculty1 = Faculty(
        user_id=fac1_user.id,
        employee_id="FAC05",
        full_name="Santhiya K",
        department="CSE Cyber Security",
    )
    db_session.add(faculty1)

    # 3. Eligible Active Faculty 2
    fac2_user = User(
        username="fac_showmiya",
        email="showmiya@college.edu",
        hashed_password=get_password_hash("FacPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    db_session.add(fac2_user)
    db_session.flush()

    faculty2 = Faculty(
        user_id=fac2_user.id,
        employee_id="FAC02",
        full_name="Showmiya R",
        department="CSE Cyber Security",
    )
    db_session.add(faculty2)

    # 4. Inactive Faculty
    fac_inactive_user = User(
        username="fac_inactive",
        email="inactive@college.edu",
        hashed_password=get_password_hash("FacPass123!"),
        role=UserRole.FACULTY,
        is_active=False,
    )
    db_session.add(fac_inactive_user)
    db_session.flush()

    faculty_inactive = Faculty(
        user_id=fac_inactive_user.id,
        employee_id="FAC_INACTIVE",
        full_name="Inactive Faculty",
        department="Information Tech",
    )
    db_session.add(faculty_inactive)

    # 5. Non-admin Student user
    student_user = User(
        username="student_user",
        email="student@college.edu",
        hashed_password=get_password_hash("StudentPass123!"),
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(student_user)

    # 6. Class Sections
    cs1 = ClassSection(name="CSE-3A", grade_level="Year 3", academic_year="2025-2026")
    cs2 = ClassSection(name="CSE-3B", grade_level="Year 3", academic_year="2025-2026")
    db_session.add_all([cs1, cs2])
    db_session.commit()

    admin_token = create_access_token(subject=str(admin_user.id), role="ADMIN")
    student_token = create_access_token(subject=str(student_user.id), role="STUDENT")

    return {
        "admin_token": admin_token,
        "student_token": student_token,
        "admin_headers": {"Authorization": f"Bearer {admin_token}"},
        "student_headers": {"Authorization": f"Bearer {student_token}"},
        "class1_id": cs1.id,
        "class2_id": cs2.id,
        "fac1_id": faculty1.id,
        "fac2_id": faculty2.id,
        "fac_inactive_id": faculty_inactive.id,
    }


def test_list_classes_returns_advisor_fields(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    resp = client.get("/api/v1/admin/classes", headers=headers)
    assert resp.status_code == 200
    classes = resp.json()
    assert len(classes) >= 2
    for c in classes:
        assert "class_advisor_id" in c
        assert "class_advisor_name" in c
        assert "class_advisor_employee_id" in c
        assert "class_advisor_department" in c


def test_assign_class_advisor_success(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    class1_id = advisor_fixture["class1_id"]
    fac1_id = advisor_fixture["fac1_id"]

    resp = client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": fac1_id},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == class1_id
    assert data["class_advisor_id"] == fac1_id
    assert data["class_advisor_name"] == "Santhiya K"
    assert data["class_advisor_employee_id"] == "FAC05"
    assert data["class_advisor_department"] == "CSE Cyber Security"

    # Verify persisted in list endpoint
    list_resp = client.get("/api/v1/admin/classes", headers=headers)
    c1 = next(c for c in list_resp.json() if c["id"] == class1_id)
    assert c1["class_advisor_id"] == fac1_id
    assert c1["class_advisor_name"] == "Santhiya K"


def test_reassign_class_advisor_updates_correctly(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    class1_id = advisor_fixture["class1_id"]
    fac1_id = advisor_fixture["fac1_id"]
    fac2_id = advisor_fixture["fac2_id"]

    # First assign fac1
    client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": fac1_id},
    )

    # Now reassign to fac2
    resp = client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": fac2_id},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["class_advisor_id"] == fac2_id
    assert data["class_advisor_name"] == "Showmiya R"
    assert data["class_advisor_employee_id"] == "FAC02"


def test_remove_class_advisor_success(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    class1_id = advisor_fixture["class1_id"]
    fac1_id = advisor_fixture["fac1_id"]

    # Assign
    client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": fac1_id},
    )

    # Remove
    del_resp = client.delete(f"/api/v1/admin/classes/{class1_id}/advisor", headers=headers)
    assert del_resp.status_code == 200

    # Verify cleared
    list_resp = client.get("/api/v1/admin/classes", headers=headers)
    c1 = next(c for c in list_resp.json() if c["id"] == class1_id)
    assert c1["class_advisor_id"] is None
    assert c1["class_advisor_name"] is None


def test_assign_inactive_faculty_rejected(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    class1_id = advisor_fixture["class1_id"]
    fac_inactive_id = advisor_fixture["fac_inactive_id"]

    resp = client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": fac_inactive_id},
    )
    assert resp.status_code == 400
    assert "inactive" in resp.json()["detail"].lower()


def test_assign_nonexistent_class_rejected(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    fac1_id = advisor_fixture["fac1_id"]

    resp = client.post(
        "/api/v1/admin/classes/99999/advisor",
        headers=headers,
        json={"faculty_id": fac1_id},
    )
    assert resp.status_code == 404


def test_assign_nonexistent_faculty_rejected(client, advisor_fixture):
    headers = advisor_fixture["admin_headers"]
    class1_id = advisor_fixture["class1_id"]

    resp = client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=headers,
        json={"faculty_id": 99999},
    )
    assert resp.status_code == 404


def test_unauthorized_user_cannot_assign_or_remove(client, advisor_fixture):
    student_headers = advisor_fixture["student_headers"]
    class1_id = advisor_fixture["class1_id"]
    fac1_id = advisor_fixture["fac1_id"]

    # Post assignment by student
    resp = client.post(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=student_headers,
        json={"faculty_id": fac1_id},
    )
    assert resp.status_code in [401, 403]

    # Delete assignment by student
    del_resp = client.delete(
        f"/api/v1/admin/classes/{class1_id}/advisor",
        headers=student_headers,
    )
    assert del_resp.status_code in [401, 403]

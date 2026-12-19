import json
import os
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User, Faculty, UserRole
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.student import Student

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture(scope="function")
def admin_headers(db):
    admin = User(
        username="superadmin",
        email="superadmin@college.edu",
        hashed_password=get_password_hash("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
        login_identifier="ADMIN001"
    )
    db.add(admin)
    db.commit()
    token = create_access_token(admin.id, role="admin")
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="function")
def standard_periods(db):
    periods_data = [
        (1, "Period 1", "09:10", "10:00"),
        (2, "Period 2", "10:00", "10:50"),
        (3, "Period 3", "11:10", "12:00"),
        (4, "Period 4", "12:00", "12:50"),
        (5, "Period 5", "13:40", "14:30"),
        (6, "Period 6", "14:30", "15:20"),
        (7, "Period 7", "15:20", "16:10"),
    ]
    periods = []
    for num, name, start, end in periods_data:
        p = Period(period_number=num, name=name, start_time=start, end_time=end)
        db.add(p)
        periods.append(p)
    db.commit()
    return periods


@pytest.mark.skipif(
    not os.path.exists(os.path.join("jeson demo", "go_on_subjects.json")),
    reason="Missing fixture: jeson demo/go_on_subjects.json",
)
def test_jeson_demo_subjects_preview_and_import(client, admin_headers, db):
    """Test preview and live import of jeson demo/go_on_subjects.json."""
    filepath = os.path.join("jeson demo", "go_on_subjects.json")
    with open(filepath, "r", encoding="utf-8") as f:
        payload = json.load(f)

    # 1. Preview
    resp_prev = client.post("/api/v1/admin/import/subjects?dry_run=true", json=payload, headers=admin_headers)
    assert resp_prev.status_code == 200
    prev_data = resp_prev.json()
    assert prev_data["dry_run"] is True
    assert prev_data["total_records"] == 12
    assert prev_data["valid_count"] == 12
    assert prev_data["can_import"] is True
    assert len(prev_data["records"]) == 12

    # 2. Live import
    resp_live = client.post("/api/v1/admin/import/subjects?dry_run=false", json=payload, headers=admin_headers)
    assert resp_live.status_code == 200
    live_data = resp_live.json()
    assert live_data["imported"] == 12
    assert db.query(Subject).count() == 12

    # Verify CET (C.M) exists
    cet = db.query(Subject).filter(Subject.code == "CET (C.M)").first()
    assert cet is not None
    assert cet.name == "Career Enhancement Training"


@pytest.mark.skipif(
    not os.path.exists(os.path.join("jeson demo", "go_on_faculty_details.json")),
    reason="Missing fixture: jeson demo/go_on_faculty_details.json",
)
def test_jeson_demo_faculty_preview_safety_gate(client, admin_headers, db):
    """Test safety gating for unprovisioned photographic faculty transcription in jeson demo/go_on_faculty_details.json."""
    filepath = os.path.join("jeson demo", "go_on_faculty_details.json")
    with open(filepath, "r", encoding="utf-8") as f:
        payload = json.load(f)

    # 1. Preview should return 200 with clear diagnostics and can_import: False
    resp_prev = client.post("/api/v1/admin/import/faculty?dry_run=true", json=payload, headers=admin_headers)
    assert resp_prev.status_code == 200
    prev_data = resp_prev.json()
    assert prev_data["dry_run"] is True
    assert prev_data["can_import"] is False
    assert prev_data["total_records"] == 8
    assert prev_data["error_count"] == 8
    assert "Missing Required Metadata" in prev_data["categories"]
    assert len(prev_data["records"]) == 8
    for r in prev_data["records"]:
        assert r["status"] == "VERIFICATION_REQUIRED"
        assert r["blocking"] is True
        assert "action_needed" in r

    # 2. Live import without provisioned fields must be rejected (no silent password generation)
    resp_live = client.post("/api/v1/admin/import/faculty?dry_run=false", json=payload, headers=admin_headers)
    assert resp_live.status_code == 400
    err_data = resp_live.json()["detail"]
    assert err_data["can_import"] is False
    assert db.query(Faculty).count() == 0


@pytest.mark.skipif(
    not os.path.exists(os.path.join("jeson demo", "go_on_timetable.json")),
    reason="Missing fixture: jeson demo/go_on_timetable.json",
)
def test_jeson_demo_timetable_hierarchical_preview(client, admin_headers, standard_periods, db):
    """Test preview of hierarchical days-grid timetable in jeson demo/go_on_timetable.json."""
    filepath = os.path.join("jeson demo", "go_on_timetable.json")
    with open(filepath, "r", encoding="utf-8") as f:
        payload = json.load(f)

    # 1. Preview without class section registered should report class section missing
    resp_prev = client.post("/api/v1/admin/import/timetable?dry_run=true", json=payload, headers=admin_headers)
    assert resp_prev.status_code == 200
    prev_data = resp_prev.json()
    assert prev_data["dry_run"] is True
    assert prev_data["can_import"] is False
    # Total periods across 6 days * 7 periods = 42
    assert prev_data["total_records"] == 42
    assert len(prev_data["records"]) == 42
    assert "Unknown Department or Class" in prev_data["categories"]

    # 2. Register class section and subjects
    cs = ClassSection(name="II Year CSE (Cyber Security)", academic_year="2024-2025")
    db.add(cs)
    db.commit()

    # Also subjects
    with open(os.path.join("jeson demo", "go_on_subjects.json"), "r", encoding="utf-8") as f:
        sub_payload = json.load(f)
    client.post("/api/v1/admin/import/subjects?dry_run=false", json=sub_payload, headers=admin_headers)

    # 3. Re-run preview with class section registered
    resp_prev2 = client.post("/api/v1/admin/import/timetable?dry_run=true", json=payload, headers=admin_headers)
    assert resp_prev2.status_code == 200
    prev_data2 = resp_prev2.json()
    assert prev_data2["total_records"] == 42
    # Check that subjects are recognized and lab periods are parsed
    records = prev_data2["records"]
    assert any(r["day_of_week"] == "Monday" and r["period_number"] == 1 for r in records)
    assert any(r["day_of_week"] == "Monday" and r["period_number"] == 3 for r in records)
    assert any(r["day_of_week"] == "Monday" and r["period_number"] == 4 for r in records)


@pytest.mark.skipif(
    not os.path.exists("go_on_timetable_adapted_test.json"),
    reason="Missing fixture: go_on_timetable_adapted_test.json",
)
def test_cross_portal_timetable_visibility(client, admin_headers, standard_periods, db):
    """
    Test F: Cross-Portal Verification
    Verifies that after timetable is imported, it is visible across:
    - Super Admin: /api/v1/admin/timetable
    - Faculty: /api/v1/faculty/timetable
    - Student: /api/v1/student/timetable
    """
    with open("go_on_timetable_adapted_test.json", "r", encoding="utf-8") as f:
        adapted_fixture = json.load(f)

    # 1. Provision prerequisites
    prereqs = adapted_fixture["prerequisites"]
    client.post("/api/v1/admin/import/classes", json=[prereqs["class_section"]], headers=admin_headers)
    client.post("/api/v1/admin/import/subjects", json=prereqs["subjects"], headers=admin_headers)
    client.post("/api/v1/admin/import/faculty", json=prereqs["faculty"], headers=admin_headers)

    # 2. Import timetable
    resp_import = client.post(
        "/api/v1/admin/import/timetable?dry_run=false",
        json={"items": adapted_fixture["items"]},
        headers=admin_headers
    )
    assert resp_import.status_code == 200
    assert resp_import.json()["imported"] == 42

    # 3. Super Admin verification
    resp_admin = client.get("/api/v1/admin/timetable", headers=admin_headers)
    assert resp_admin.status_code == 200
    admin_entries = resp_admin.json()
    assert len(admin_entries) == 42

    # 4. Faculty portal verification: Dr. Samali Theresa (FAC_FT01) teaches CFE
    fac_user = db.query(Faculty).filter(Faculty.employee_id == "FAC_FT01").first()
    assert fac_user is not None
    fac_token = create_access_token(fac_user.user.id, role="faculty")
    resp_fac = client.get("/api/v1/faculty/timetable", headers={"Authorization": f"Bearer {fac_token}"})
    assert resp_fac.status_code == 200
    fac_data = resp_fac.json()
    assert fac_data["faculty_id"] == fac_user.id
    assert len(fac_data["timetable"]) > 0
    assert any(slot["subject_code"] == "CFE" for slot in fac_data["timetable"])

    # 5. Student portal verification: create a student enrolled in the class
    cs = db.query(ClassSection).filter(ClassSection.name == "II Year Food Technology - Class 1").first()
    assert cs is not None
    stu_user = User(
        username="stu_food_01",
        email="stu_food_01@college.edu",
        hashed_password=get_password_hash("StudentPass123!"),
        role=UserRole.STUDENT,
        is_active=True,
        login_identifier="FT001"
    )
    db.add(stu_user)
    db.commit()
    student = Student(
        user_id=stu_user.id,
        roll_number="FT001",
        full_name="Food Tech Student 01",
        class_id=cs.id,
        semester="1"
    )
    db.add(student)
    db.commit()

    stu_token = create_access_token(stu_user.id, role="student")
    resp_stu = client.get("/api/v1/student/timetable", headers={"Authorization": f"Bearer {stu_token}"})
    assert resp_stu.status_code == 200
    stu_data = resp_stu.json()
    assert len(stu_data["timetable"]) == 42
    assert any(slot["subject_code"] == "CFE" for slot in stu_data["timetable"])


import os
import json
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
from app.services.college_importer import (
    generate_next_faculty_id,
    generate_next_student_registration
)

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
def faculty_headers(db):
    fac = User(
        username="regular_fac",
        email="fac@college.edu",
        hashed_password=get_password_hash("FacultyPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
        login_identifier="FAC01"
    )
    db.add(fac)
    db.commit()
    token = create_access_token(fac.id, role="faculty")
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


# ============================================================================
# 1. AUTOMATIC ID GENERATION UNIT & CONCURRENCY TESTS
# ============================================================================

def test_faculty_auto_id_sequential_and_gap_handling(db):
    """Verifies that faculty ID generation increments sequentially and handles empty DB."""
    # 1. Empty DB defaults to FAC001
    id1 = generate_next_faculty_id(db)
    assert id1 == "FAC001"

    # Seed FAC01..FAC08 to simulate production 2-digit format
    for i in range(1, 9):
        u = User(username=f"fac{i:02d}", email=f"fac{i:02d}@col.edu", hashed_password="pw", role=UserRole.FACULTY, login_identifier=f"FAC{i:02d}")
        db.add(u)
        db.flush()
        db.add(Faculty(user_id=u.id, employee_id=f"FAC{i:02d}", full_name=f"Faculty {i}"))
    db.commit()

    # Next ID must be FAC09 (preserving 2-digit convention)
    id_next1 = generate_next_faculty_id(db)
    assert id_next1 == "FAC09"

    # Exclude set simulation for in-batch concurrency
    id_next2 = generate_next_faculty_id(db, exclude_set={"FAC09"})
    assert id_next2 == "FAC10"


def test_student_auto_registration_12_digit_and_class_prefix(db):
    """Verifies 12-digit student registration number generation and class prefix derivation."""
    # 1. Empty DB defaults to 721000000001
    reg1 = generate_next_student_registration(db)
    assert reg1 == "721000000001"
    assert len(reg1) == 12

    # 2. Class Section with grade level 'II Year' derives prefix '721025149'
    cs = ClassSection(name="II Year Food Technology - Class 1", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    reg_cs1 = generate_next_student_registration(db, class_id=cs.id)
    assert reg_cs1 == "721025149001"
    assert len(reg_cs1) == 12

    # Seed one student
    st = Student(roll_number=reg_cs1, full_name="Student 1", class_id=cs.id)
    db.add(st)
    db.commit()

    # Next student in class gets 721025149002
    reg_cs2 = generate_next_student_registration(db, class_id=cs.id)
    assert reg_cs2 == "721025149002"

    # In-batch exclusion simulation
    reg_cs3 = generate_next_student_registration(db, class_id=cs.id, exclude_set={"721025149002"})
    assert reg_cs3 == "721025149003"


# ============================================================================
# 2. SCHEMA VALIDATION OF THE 5 CREATED JSON FIXTURES
# ============================================================================

def test_validate_go_on_subjects_classes_fixture(client, admin_headers):
    """Validates docs/bulk_import_validation/go_on_subjects_classes_import_valid.json."""
    path = os.path.join("docs", "bulk_import_validation", "go_on_subjects_classes_import_valid.json")
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    res = client.post("/api/v1/admin/import/subjects?dry_run=true", json=payload, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == len(payload["classes"]) + len(payload["subjects"])
    assert data["can_import"] is True


def test_validate_go_on_faculty_fixture(client, admin_headers):
    """Validates docs/bulk_import_validation/go_on_faculty_import_valid.json."""
    path = os.path.join("docs", "bulk_import_validation", "go_on_faculty_import_valid.json")
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    res = client.post("/api/v1/admin/import/faculty?dry_run=true", json=payload, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == len(payload)
    assert data["can_import"] is True


def test_validate_go_on_faculty_fixture_with_auto_ids(client, admin_headers):
    """Verifies that faculty records without employee_id or username are automatically provisioned with valid IDs."""
    faculty_no_ids = [
        {"full_name": "Dr. Unnamed One", "department": "Food Technology"},
        {"full_name": "Dr. Unnamed Two", "department": "Food Technology"}
    ]
    res = client.post("/api/v1/admin/import/faculty?dry_run=true", json=faculty_no_ids, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == 2
    assert data["can_import"] is True
    # Verify auto-assigned IDs in records
    assert data["records"][0]["identifier"] == "FAC001"
    assert data["records"][1]["identifier"] == "FAC002"


def test_validate_go_on_student_fixture(client, admin_headers, db):
    """Validates docs/bulk_import_validation/go_on_student_import_valid.json."""
    # Seed class first
    cs = ClassSection(name="II Year Food Technology - Class 1", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    path = os.path.join("docs", "bulk_import_validation", "go_on_student_import_valid.json")
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    res = client.post("/api/v1/admin/import/students?dry_run=true", json=payload, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == len(payload)
    assert data["can_import"] is True


def test_validate_go_on_student_fixture_with_auto_registration(client, admin_headers, db):
    """Verifies that student records without roll_number receive auto-generated 12-digit registration numbers."""
    cs = ClassSection(name="II Year Food Technology - Class 1", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    students_no_roll = [
        {"full_name": "Auto Student One", "class_name": "II Year Food Technology - Class 1"},
        {"full_name": "Auto Student Two", "class_name": "II Year Food Technology - Class 1"}
    ]
    res = client.post("/api/v1/admin/import/students?dry_run=true", json=students_no_roll, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == 2
    assert data["can_import"] is True
    assert data["records"][0]["identifier"] == "721025149001"
    assert data["records"][1]["identifier"] == "721025149002"


def test_validate_go_on_timetable_fixture(client, admin_headers, standard_periods, db):
    """Validates docs/bulk_import_validation/go_on_timetable_import_valid.json."""
    # 1. Provision prerequisites
    sub_path = os.path.join("docs", "bulk_import_validation", "go_on_subjects_classes_import_valid.json")
    with open(sub_path, "r", encoding="utf-8") as f:
        sub_payload = json.load(f)
    client.post("/api/v1/admin/import/subjects?dry_run=false", json=sub_payload, headers=admin_headers)

    fac_path = os.path.join("docs", "bulk_import_validation", "go_on_faculty_import_valid.json")
    with open(fac_path, "r", encoding="utf-8") as f:
        fac_payload = json.load(f)
    client.post("/api/v1/admin/import/faculty?dry_run=false", json=fac_payload, headers=admin_headers)

    # 2. Preview timetable fixture
    tt_path = os.path.join("docs", "bulk_import_validation", "go_on_timetable_import_valid.json")
    with open(tt_path, "r", encoding="utf-8") as f:
        tt_payload = json.load(f)

    res = client.post("/api/v1/admin/import/timetable?dry_run=true", json=tt_payload, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["valid_count"] == 42
    assert data["can_import"] is True


def test_validate_go_on_college_seed_bundle_fixture(client, admin_headers, db):
    """Validates docs/bulk_import_validation/go_on_college_seed_bundle_valid.json."""
    bundle_path = os.path.join("docs", "bulk_import_validation", "go_on_college_seed_bundle_valid.json")
    with open(bundle_path, "r", encoding="utf-8") as f:
        bundle_payload = json.load(f)

    res = client.post("/api/v1/admin/import/college-seed?dry_run=true", json=bundle_payload, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["dry_run"] is True
    assert data["error_count"] == 0
    assert data["can_import"] is True
    assert "class_sections" in data["results"]
    assert "periods" in data["results"]
    assert "subjects" in data["results"]
    assert "faculty" in data["results"]
    assert "timetable" in data["results"]


# ============================================================================
# 3. END-TO-END PERSISTENCE & READ-BACK AUDIT
# ============================================================================

def test_full_fixture_import_and_database_readback(client, admin_headers, standard_periods, db):
    """Imports subjects, faculty, students, and timetable in order and reads back from database."""
    # 1. Subjects & Classes
    sub_path = os.path.join("docs", "bulk_import_validation", "go_on_subjects_classes_import_valid.json")
    with open(sub_path, "r", encoding="utf-8") as f:
        sub_payload = json.load(f)
    res_sub = client.post("/api/v1/admin/import/subjects?dry_run=false", json=sub_payload, headers=admin_headers)
    assert res_sub.status_code == 200
    assert db.query(ClassSection).filter(ClassSection.name == "II Year Food Technology - Class 1").count() == 1
    assert db.query(Subject).filter(Subject.code == "CFE").count() == 1

    # 2. Faculty
    fac_path = os.path.join("docs", "bulk_import_validation", "go_on_faculty_import_valid.json")
    with open(fac_path, "r", encoding="utf-8") as f:
        fac_payload = json.load(f)
    res_fac = client.post("/api/v1/admin/import/faculty?dry_run=false", json=fac_payload, headers=admin_headers)
    assert res_fac.status_code == 200
    f1 = db.query(Faculty).filter(Faculty.employee_id == "FAC_FT_101").first()
    assert f1 is not None
    assert f1.full_name == "Dr. Alice Henderson"

    # 3. Students
    stu_path = os.path.join("docs", "bulk_import_validation", "go_on_student_import_valid.json")
    with open(stu_path, "r", encoding="utf-8") as f:
        stu_payload = json.load(f)
    res_stu = client.post("/api/v1/admin/import/students?dry_run=false", json=stu_payload, headers=admin_headers)
    assert res_stu.status_code == 200
    st1 = db.query(Student).filter(Student.roll_number == "721025149801").first()
    assert st1 is not None
    assert st1.full_name == "Kavitha Raman"

    # 4. Timetable
    tt_path = os.path.join("docs", "bulk_import_validation", "go_on_timetable_import_valid.json")
    with open(tt_path, "r", encoding="utf-8") as f:
        tt_payload = json.load(f)
    res_tt = client.post("/api/v1/admin/import/timetable?dry_run=false", json=tt_payload, headers=admin_headers)
    assert res_tt.status_code == 200
    assert res_tt.json()["imported"] == 42
    assert db.query(TimetableEntry).count() == 42


# ============================================================================
# 4. MANUAL CREATION WITH AUTO-GENERATED IDS
# ============================================================================

def test_manual_faculty_and_student_creation_auto_id(client, admin_headers, db):
    """Verifies that manual creation endpoints auto-generate identifiers when omitted."""
    cs = ClassSection(name="CSE-Test", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    # Manual Faculty without employee_id
    res_fac = client.post("/api/v1/admin/faculty", json={
        "full_name": "Dr. Auto Created",
        "department": "Computer Science",
        "generate_temporary": True
    }, headers=admin_headers)
    assert res_fac.status_code == 201
    fac_data = res_fac.json()
    assert fac_data["employee_id"] == "FAC001"
    assert fac_data["full_name"] == "Dr. Auto Created"

    # Manual Student without roll_number
    res_stu = client.post("/api/v1/admin/students", json={
        "full_name": "Auto Student Manual",
        "class_id": cs.id,
        "department": "Computer Science",
        "generate_temporary": True
    }, headers=admin_headers)
    assert res_stu.status_code == 201
    stu_data = res_stu.json()
    assert stu_data["roll_number"] == "721025149001"
    assert stu_data["full_name"] == "Auto Student Manual"

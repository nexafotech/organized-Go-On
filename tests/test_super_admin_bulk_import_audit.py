import os
import json
import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone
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
from app.models.audit import AuditLog

# In-memory SQLite for test isolation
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
    fac_user = User(
        username="fac_regular",
        email="regular@college.edu",
        hashed_password=get_password_hash("FacultyPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
        login_identifier="FAC_REG_01"
    )
    db.add(fac_user)
    db.commit()
    token = create_access_token(fac_user.id, role="faculty")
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
# 1. TIMETABLE IMPORT AUDIT & RAW FIXTURE DIAGNOSTICS
# ============================================================================

@pytest.mark.skipif(
    not os.path.exists("go_on_timetable_import_test.json"),
    reason="Missing fixture: go_on_timetable_import_test.json",
)
def test_raw_timetable_fixture_preview_diagnostics(client, admin_headers, standard_periods):
    """
    Verifies that the unadapted raw fixture (go_on_timetable_import_test.json)
    is diagnosed cleanly without crashing or guessing unverified fields.
    """
    with open("go_on_timetable_import_test.json", "r", encoding="utf-8") as f:
        raw_fixture = json.load(f)

    # 1. Preview mode (dry_run=true)
    resp = client.post("/api/v1/admin/import/timetable?dry_run=true", json=raw_fixture, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()

    assert data["dry_run"] is True
    assert data["success"] is False
    assert "Raw timetable test fixture validated" in data["message"]
    assert "fixture_diagnostics" in data
    diag = data["fixture_diagnostics"]
    assert diag["is_raw_fixture"] is True
    assert diag["can_import"] is False

    # Check that diagnostics report unverified fields
    errors = diag["errors"]
    assert any("Safety Constraint" in e for e in errors)
    assert any("Incomplete Class Metadata" in e for e in errors)
    assert any("Unresolved Department" in e for e in errors)
    assert any("Unverified Periods" in e for e in errors)
    assert any("Unresolved Subjects" in e for e in errors)
    assert any("Unresolved Faculty" in e for e in errors)
    assert any("Incomplete Day Schedules" in e for e in errors)

    # 2. Live import mode (dry_run=false) must be REJECTED with 400
    resp_live = client.post("/api/v1/admin/import/timetable?dry_run=false", json=raw_fixture, headers=admin_headers)
    assert resp_live.status_code == 400
    err_data = resp_live.json()["detail"]
    assert err_data["success"] is False
    assert "cannot be imported directly" in err_data["message"]


@pytest.mark.skipif(
    not os.path.exists("go_on_timetable_adapted_test.json"),
    reason="Missing fixture: go_on_timetable_adapted_test.json",
)
def test_adapted_timetable_fixture_preview_and_import(client, admin_headers, standard_periods, db):
    """
    Tests end-to-end preview, prerequisite creation, import, and database read-back
    using the adapted fixture go_on_timetable_adapted_test.json.
    """
    with open("go_on_timetable_adapted_test.json", "r", encoding="utf-8") as f:
        adapted_fixture = json.load(f)

    # 1. Attempting preview before prerequisites exist should report missing class and subjects
    resp_prev_missing = client.post(
        "/api/v1/admin/import/timetable?dry_run=true",
        json={"items": adapted_fixture["items"]},
        headers=admin_headers
    )
    assert resp_prev_missing.status_code == 200
    data_missing = resp_prev_missing.json()
    assert data_missing["dry_run"] is True
    assert data_missing["error_count"] > 0
    assert any("Class section" in e and "not found" in e for e in data_missing["errors"])

    # 2. Provision prerequisites (class, subjects, faculty) via bulk import
    prereqs = adapted_fixture["prerequisites"]
    res_cs = client.post("/api/v1/admin/import/classes", json=[prereqs["class_section"]], headers=admin_headers)
    assert res_cs.status_code == 200
    assert res_cs.json()["imported"] == 1

    res_sub = client.post("/api/v1/admin/import/subjects", json=prereqs["subjects"], headers=admin_headers)
    assert res_sub.status_code == 200
    assert res_sub.json()["imported"] == len(prereqs["subjects"])

    res_fac = client.post("/api/v1/admin/import/faculty", json=prereqs["faculty"], headers=admin_headers)
    assert res_fac.status_code == 200
    assert res_fac.json()["imported"] == len(prereqs["faculty"])

    # 3. Preview adapted timetable slots after prerequisites are in place -> 100% valid
    resp_prev = client.post(
        "/api/v1/admin/import/timetable?dry_run=true",
        json={"items": adapted_fixture["items"]},
        headers=admin_headers
    )
    assert resp_prev.status_code == 200
    preview_data = resp_prev.json()
    assert preview_data["dry_run"] is True
    assert preview_data["error_count"] == 0
    assert preview_data["valid_count"] == 42
    assert len(preview_data["records"]) == 42

    # Verify no records were written during preview
    assert db.query(TimetableEntry).count() == 0

    # 4. Confirm live import
    resp_import = client.post(
        "/api/v1/admin/import/timetable?dry_run=false",
        json={"items": adapted_fixture["items"]},
        headers=admin_headers
    )
    assert resp_import.status_code == 200
    import_data = resp_import.json()
    assert import_data["imported"] == 42
    assert import_data["error_count"] == 0

    # 5. Read back from database and verify persistence
    db_entries = db.query(TimetableEntry).all()
    assert len(db_entries) == 42

    # Verify via Admin Timetable API
    resp_tt = client.get("/api/v1/admin/timetable", headers=admin_headers)
    assert resp_tt.status_code == 200
    tt_list = resp_tt.json()
    assert len(tt_list) == 42

    # Verify specific merged blocks: Tuesday Period 1 & 2 are both EG
    tue_p1 = next(e for e in tt_list if e["day_of_week"] == "Tuesday" and e["period_number"] == 1)
    tue_p2 = next(e for e in tt_list if e["day_of_week"] == "Tuesday" and e["period_number"] == 2)
    assert tue_p1["subject_code"] == "EG"
    assert tue_p2["subject_code"] == "EG"

    # 6. Idempotent Retry: re-importing the same schedule must skip existing slots
    resp_retry = client.post(
        "/api/v1/admin/import/timetable?dry_run=false",
        json={"items": adapted_fixture["items"]},
        headers=admin_headers
    )
    assert resp_retry.status_code == 200
    assert resp_retry.json()["imported"] == 0
    assert resp_retry.json()["skipped_existing"] == 42


# ============================================================================
# 2. FACULTY BULK IMPORT & AUTHENTICATION AUDIT
# ============================================================================

def test_faculty_bulk_import_full_workflow_and_login(client, admin_headers, db):
    """
    Verifies faculty bulk import preview, creation, credential setup status,
    and subsequent successful authentication via /api/v1/auth/login.
    """
    faculty_batch = [
        {
            "username": "dr_alice",
            "email": "alice@foodtech.edu",
            "employee_id": "EMP_FT_101",
            "full_name": "Dr. Alice Henderson",
            "department": "Food Technology",
            "password": "FacultySecret123!"
        },
        {
            "username": "prof_bob",
            "email": "bob@foodtech.edu",
            "employee_id": "EMP_FT_102",
            "full_name": "Prof. Bob Jenkins",
            "department": "Food Technology",
            "password": "FacultySecret123!"
        }
    ]

    # 1. Dry run / Preview
    res_prev = client.post("/api/v1/admin/import/faculty?dry_run=true", json=faculty_batch, headers=admin_headers)
    assert res_prev.status_code == 200
    prev_data = res_prev.json()
    assert prev_data["dry_run"] is True
    assert prev_data["valid_count"] == 2
    assert prev_data["error_count"] == 0
    assert len(prev_data["records"]) == 2
    assert prev_data["records"][0]["status"] == "VALID"
    assert prev_data["records"][0]["credential_status"] == "TEMPORARY_PASSWORD_ACTIVE"

    # Verify no records created
    assert db.query(Faculty).count() == 0

    # 2. Live Import
    res_live = client.post("/api/v1/admin/import/faculty?dry_run=false", json=faculty_batch, headers=admin_headers)
    assert res_live.status_code == 200
    live_data = res_live.json()
    assert live_data["imported"] == 2
    assert live_data["records"][0]["status"] == "CREATED"
    assert live_data["records"][0]["login_identifier"] == "EMP_FT_101"

    # 3. Read back from database
    f1 = db.query(Faculty).filter(Faculty.employee_id == "EMP_FT_101").first()
    assert f1 is not None
    assert f1.full_name == "Dr. Alice Henderson"
    assert f1.user.role == UserRole.FACULTY
    assert f1.user.force_password_change is True
    assert f1.user.login_identifier == "EMP_FT_101"

    # 4. Subsequent Login using Employee ID (supported authentication workflow)
    login_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "EMP_FT_101",
        "password": "FacultySecret123!"
    })
    assert login_resp.status_code == 200
    token_data = login_resp.json()
    assert "access_token" in token_data
    assert token_data["role"].lower() == "faculty"

    # 5. Subsequent Login using Username
    login_user_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "dr_alice",
        "password": "FacultySecret123!"
    })
    assert login_user_resp.status_code == 200


def test_faculty_bulk_import_duplicate_and_conflict_handling(client, admin_headers, db):
    """Verifies duplicate employee IDs and email addresses within file and against DB."""
    # Seed an existing faculty
    existing_user = User(
        username="existing_fac",
        email="existing@college.edu",
        hashed_password=get_password_hash("pass"),
        role=UserRole.FACULTY,
        login_identifier="EMP_EX_01"
    )
    db.add(existing_user)
    db.flush()
    db.add(Faculty(user_id=existing_user.id, employee_id="EMP_EX_01", full_name="Existing Prof", department="CS"))
    db.commit()

    batch_with_duplicates = [
        # In-file duplicates
        {"username": "new_fac1", "email": "new1@college.edu", "employee_id": "EMP_NEW_1", "full_name": "New 1"},
        {"username": "new_fac1", "email": "dup@college.edu", "employee_id": "EMP_NEW_2", "full_name": "Dup User"},
        # Conflict with existing DB
        {"username": "other", "email": "existing@college.edu", "employee_id": "EMP_EX_01", "full_name": "Conflict"}
    ]

    res = client.post("/api/v1/admin/import/faculty?dry_run=true", json=batch_with_duplicates, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["error_count"] >= 2
    assert any("Duplicate username" in e for e in data["errors"])
    assert any("already exists with conflicting details" in e for e in data["errors"])


# ============================================================================
# 3. STUDENT BULK IMPORT & AUTHENTICATION AUDIT
# ============================================================================

def test_student_bulk_import_full_workflow_and_login(client, admin_headers, db):
    """
    Verifies student bulk import preview, creation, linked account provisioning,
    and subsequent student login via /api/v1/auth/login.
    """
    # Create class section
    cs = ClassSection(name="II Year Food Technology - Class 1", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    student_batch = [
        {
            "roll_number": "FT26001",
            "full_name": "Kavitha Raman",
            "class_name": "II Year Food Technology - Class 1",
            "email": "kavitha@foodtech.college.edu",
            "department": "Food Technology",
            "semester": "3",
            "password": "StudentPass123!"
        },
        {
            "roll_number": "FT26002",
            "full_name": "Suresh Kumar",
            "class_name": "II Year Food Technology - Class 1",
            "email": "suresh@foodtech.college.edu",
            "department": "Food Technology",
            "semester": "3",
            "password": "StudentPass123!"
        }
    ]

    # 1. Dry run / Preview
    res_prev = client.post("/api/v1/admin/import/students?dry_run=true", json=student_batch, headers=admin_headers)
    assert res_prev.status_code == 200
    data_prev = res_prev.json()
    assert data_prev["dry_run"] is True
    assert data_prev["valid_count"] == 2
    assert data_prev["error_count"] == 0

    assert db.query(Student).count() == 0

    # 2. Live import
    res_live = client.post("/api/v1/admin/import/students?dry_run=false", json=student_batch, headers=admin_headers)
    assert res_live.status_code == 200
    data_live = res_live.json()
    assert data_live["imported"] == 2
    assert data_live["records"][0]["status"] == "CREATED"
    assert data_live["records"][0]["login_identifier"] == "FT26001"

    # 3. Read back from database
    st = db.query(Student).filter(Student.roll_number == "FT26001").first()
    assert st is not None
    assert st.full_name == "Kavitha Raman"
    assert st.class_id == cs.id
    assert st.user.role == UserRole.STUDENT
    assert st.user.force_password_change is True
    assert st.user.login_identifier == "FT26001"

    # 4. Subsequent Student Login
    login_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": "FT26001",
        "password": "StudentPass123!"
    })
    assert login_resp.status_code == 200
    token_data = login_resp.json()
    assert token_data["role"].lower() == "student"


def test_student_import_nonexistent_class_rejection(client, admin_headers):
    """Verifies that referencing a non-existent class rejects the row and never silently guesses."""
    batch = [
        {
            "roll_number": "FT999",
            "full_name": "Orphan Student",
            "class_name": "Nonexistent Class Section"
        }
    ]
    res = client.post("/api/v1/admin/import/students?dry_run=true", json=batch, headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["error_count"] == 1
    assert any("does not exist in database" in e for e in data["errors"])


# ============================================================================
# 4. MANUAL ACCOUNT CREATION & SETUP VISIBILITY
# ============================================================================

def test_manual_faculty_and_student_creation(client, admin_headers, db):
    """
    Tests manual creation of Faculty and Student accounts and verifies
    that temporary credentials, login identifiers, and setup statuses are returned.
    """
    # 1. Create Class
    cs = ClassSection(name="CSE-Test-Class", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    db.commit()

    # 2. Manual Faculty Creation with Temporary Password Generation
    fac_payload = {
        "username": "dr_manual_fac",
        "employee_id": "MAN_FAC_001",
        "full_name": "Dr. Manual Faculty",
        "email": "manual_fac@college.edu",
        "department": "Computer Science",
        "generate_temporary": True,
        "force_password_change": True,
        "is_active": True
    }
    res_fac = client.post("/api/v1/admin/faculty", json=fac_payload, headers=admin_headers)
    assert res_fac.status_code == 201
    fac_out = res_fac.json()
    assert fac_out["employee_id"] == "MAN_FAC_001"
    assert fac_out["username"] == "dr_manual_fac"
    assert fac_out["force_password_change"] is True
    assert fac_out["temporary_password"] is not None
    temp_fac_pw = fac_out["temporary_password"]

    # Verify manual faculty can log in with temporary password
    fac_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "MAN_FAC_001",
        "password": temp_fac_pw
    })
    assert fac_login.status_code == 200

    # 3. Manual Student Creation with Temporary Password Generation
    stu_payload = {
        "roll_number": "MAN_STU_001",
        "full_name": "Manual Student 001",
        "email": "manual_stu@college.edu",
        "class_id": cs.id,
        "department": "Computer Science",
        "semester": "3",
        "generate_temporary": True,
        "force_password_change": True,
        "is_active": True
    }
    res_stu = client.post("/api/v1/admin/students", json=stu_payload, headers=admin_headers)
    assert res_stu.status_code == 201
    stu_out = res_stu.json()
    assert stu_out["roll_number"] == "MAN_STU_001"
    assert stu_out["class_name"] == "CSE-Test-Class"
    assert stu_out["force_password_change"] is True
    assert stu_out["temporary_password"] is not None
    temp_stu_pw = stu_out["temporary_password"]

    # Verify manual student can log in with temporary password
    stu_login = client.post("/api/v1/auth/login", json={
        "username_or_email": "MAN_STU_001",
        "password": temp_stu_pw
    })
    assert stu_login.status_code == 200


# ============================================================================
# 5. SECURITY & ROLE RESTRICTIONS
# ============================================================================

def test_non_admin_cannot_import(client, faculty_headers):
    """Ensures regular faculty or unauthorized users cannot access bulk import endpoints."""
    endpoints = [
        "/api/v1/admin/import/students",
        "/api/v1/admin/import/faculty",
        "/api/v1/admin/import/timetable",
        "/api/v1/admin/import/subjects",
        "/api/v1/admin/import/classes"
    ]
    for ep in endpoints:
        res = client.post(ep, json=[], headers=faculty_headers)
        assert res.status_code == 403


# ============================================================================
# 6. RELIABILITY, PARTIAL FAILURES & AUDIT LOGGING
# ============================================================================

def test_timetable_slot_collision_conflict(client, admin_headers, standard_periods, db):
    """Verifies that scheduling two different subjects to the same class/day/period is flagged as a conflict."""
    cs = ClassSection(name="Collision-Test-Class", grade_level="II Year", academic_year="2026-2027")
    db.add(cs)
    sub1 = Subject(code="SUB1", name="Subject One")
    sub2 = Subject(code="SUB2", name="Subject Two")
    db.add(sub1)
    db.add(sub2)
    db.commit()

    # Slot 1: Monday Period 1 with SUB1
    res1 = client.post("/api/v1/admin/import/timetable", json=[
        {"class_name": "Collision-Test-Class", "day_of_week": "Monday", "period_number": 1, "subject_code": "SUB1"}
    ], headers=admin_headers)
    assert res1.status_code == 200
    assert res1.json()["imported"] == 1

    # Attempt to schedule SUB2 on the same slot -> Conflict error
    res2 = client.post("/api/v1/admin/import/timetable?dry_run=true", json=[
        {"class_name": "Collision-Test-Class", "day_of_week": "Monday", "period_number": 1, "subject_code": "SUB2"}
    ], headers=admin_headers)
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["conflicts"] == 1
    assert data2["error_count"] == 1
    assert any("Slot collision" in e and "SUB1" in e for e in data2["errors"])


def test_import_audit_logging_recorded(client, admin_headers, db):
    """Verifies that successful imports record proper audit logs."""
    client.post("/api/v1/admin/import/classes", json=[
        {"name": "Audit-Test-Class", "grade_level": "I Year", "academic_year": "2026-2027"}
    ], headers=admin_headers)

    audit = db.query(AuditLog).filter(AuditLog.action == "IMPORT_CLASSES").first()
    assert audit is not None
    assert "Imported 1 class sections" in audit.details


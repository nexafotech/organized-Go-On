import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole, Faculty
from app.models.student import Student

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_unified_login_for_faculty_and_student(db_session: Session):
    timestamp = int(datetime.now(timezone.utc).timestamp())
    pw = "UnifiedPass123!"
    hashed_pw = get_password_hash(pw)

    # 1. Create Faculty User & Profile
    fac_username = f"fac_uni_{timestamp}"
    fac_user = User(
        username=fac_username,
        email=f"{fac_username}@college.edu",
        hashed_password=hashed_pw,
        role=UserRole.FACULTY,
        is_active=True,
    )
    db_session.add(fac_user)
    db_session.commit()
    db_session.refresh(fac_user)

    fac_profile = Faculty(
        user_id=fac_user.id,
        employee_id=f"EMP{timestamp}",
        full_name="Dr. Unified Faculty",
        department="Computer Science",
    )
    db_session.add(fac_profile)
    db_session.commit()

    # 2. Create Student User & Profile
    stu_reg = f"REG{timestamp}"
    stu_user = User(
        username=f"stu_uni_{timestamp}",
        login_identifier=stu_reg,
        email=f"stu_{timestamp}@college.edu",
        hashed_password=hashed_pw,
        role=UserRole.STUDENT,
        is_active=True,
    )
    db_session.add(stu_user)
    db_session.commit()
    db_session.refresh(stu_user)

    stu_profile = Student(
        user_id=stu_user.id,
        roll_number=stu_reg,
        full_name="Unified Student Test",
        is_active=True,
    )
    db_session.add(stu_profile)
    db_session.commit()

    # Test A: Faculty signs in at /api/v1/auth/login using username
    fac_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": fac_username,
        "password": pw,
    })
    assert fac_resp.status_code == 200, fac_resp.text
    fac_data = fac_resp.json()
    assert fac_data["role"] == "FACULTY"
    fac_token = fac_data["access_token"]

    # Verify /auth/me for Faculty
    fac_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {fac_token}"})
    assert fac_me.status_code == 200
    assert fac_me.json()["role"] == "FACULTY"
    assert fac_me.json()["full_name"] == "Dr. Unified Faculty"

    # Test B: Student signs in at THE SAME /api/v1/auth/login using register number
    stu_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": stu_reg,
        "password": pw,
    })
    assert stu_resp.status_code == 200, stu_resp.text
    stu_data = stu_resp.json()
    assert stu_data["role"] == "STUDENT"
    stu_token = stu_data["access_token"]

    # Verify /auth/me for Student
    stu_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {stu_token}"})
    assert stu_me.status_code == 200
    assert stu_me.json()["role"] == "STUDENT"
    assert stu_me.json()["full_name"] == "Unified Student Test"

    # Test C: Also supports {"identifier": ...} field
    stu_resp2 = client.post("/api/v1/auth/login", json={
        "identifier": stu_reg,
        "password": pw,
    })
    assert stu_resp2.status_code == 200
    assert stu_resp2.json()["role"] == "STUDENT"

    # Test D: Incorrect credentials returns 401
    bad_resp = client.post("/api/v1/auth/login", json={
        "username_or_email": stu_reg,
        "password": "WrongPassword999!",
    })
    assert bad_resp.status_code == 401
    assert "Incorrect credentials" in bad_resp.json()["detail"]

    # Test E: Backward compatibility: /api/v1/auth/student/login still works
    legacy_stu = client.post("/api/v1/auth/student/login", json={
        "identifier": stu_reg,
        "password": pw,
    })
    assert legacy_stu.status_code == 200
    assert legacy_stu.json()["register_number"] == stu_reg


def test_numeric_overflow_identifier_returns_401():
    """12+ digit nonexistent register numbers must return 401, not PostgreSQL INT4 500."""
    for bad_id in ("721024149999", "99999999999999999999"):
        unified_res = client.post("/api/v1/auth/login", json={
            "identifier": bad_id,
            "password": "AnyPassword123!",
        })
        assert unified_res.status_code == 401
        assert "Incorrect credentials" in unified_res.json()["detail"]

        stu_res = client.post("/api/v1/auth/student/login", json={
            "identifier": bad_id,
            "password": "AnyPassword123!",
        })
        assert stu_res.status_code == 401
        assert "Incorrect credentials" in stu_res.json()["detail"]

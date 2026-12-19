import pytest
pytestmark = pytest.mark.institutional
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.user import User, UserRole

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_token(username: str, role: UserRole, db: Session) -> str:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        pw = "TestPass123!"
        user = User(
            username=username,
            email=f"{username}@college.edu",
            hashed_password=get_password_hash(pw),
            role=role,
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # Generate token safely without modifying existing user credentials
    from app.core.security import create_access_token
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value if hasattr(user.role, 'value') else str(user.role)
    )
    user.is_active = True
    user.session_token = access_token
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
    return access_token

@pytest.fixture(autouse=True)
def mock_ist_time(monkeypatch):
    # Mock to Saturday 10:15 IST (during Period 2)
    ist_tz = timezone(timedelta(hours=5, minutes=30))
    mock_now = datetime(2026, 10, 24, 10, 15, tzinfo=ist_tz)
    monkeypatch.setattr("app.api.hod.get_ist_now", lambda: mock_now)
    monkeypatch.setattr("app.engines.timetable_engine.get_ist_now", lambda: mock_now)

def test_hod_department_timetable_and_conflicts(db_session: Session):
    # Login as mathu (HOD of CSE Cyber Security)
    token = get_token("mathu", UserRole.HOD, db_session)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Fetch Saturday department timetable (all classes)
    res_sat = client.get("/api/v1/hod/timetable?day_of_week=SATURDAY", headers=headers)
    assert res_sat.status_code == 200
    sat_entries = res_sat.json()
    assert len(sat_entries) == 14  # 7 periods x 2 classes

    # Verify conflict detection on Saturday:
    # Santhiya is assigned to both Class 1 and Class 2 in Periods 1, 5, 6, 7 (Period 9)
    conflicts_sat = [e for e in sat_entries if e.get("has_conflict")]
    assert len(conflicts_sat) >= 2, "Expected conflicts detected on Saturday"
    for c in conflicts_sat:
        assert "Santhiya" in c["conflict_detail"]
        assert c["has_conflict"] is True

    # 2. Fetch Thursday department timetable
    res_thu = client.get("/api/v1/hod/timetable?day_of_week=THURSDAY", headers=headers)
    assert res_thu.status_code == 200
    thu_entries = res_thu.json()
    assert len(thu_entries) == 14
    conflicts_thu = [e for e in thu_entries if e.get("has_conflict")]
    assert len(conflicts_thu) >= 2, "Expected Showmiya conflict in Period 3 on Thursday"
    for c in conflicts_thu:
        assert "Showmiya" in c["conflict_detail"]

    # 3. Individual class timetable filtering
    # Class 4 (Class 1)
    res_c4 = client.get("/api/v1/hod/timetable?day_of_week=SATURDAY&class_id=4", headers=headers)
    assert res_c4.status_code == 200
    c4_entries = res_c4.json()
    assert len(c4_entries) == 7
    for e in c4_entries:
        assert e["class_id"] == 4

    # Class 5 (Class 2)
    res_c5 = client.get("/api/v1/hod/timetable?day_of_week=SATURDAY&class_id=5", headers=headers)
    assert res_c5.status_code == 200
    c5_entries = res_c5.json()
    assert len(c5_entries) == 7
    for e in c5_entries:
        assert e["class_id"] == 5

def test_hod_dashboard_today_classes(db_session: Session):
    token = get_token("mathu", UserRole.HOD, db_session)
    headers = {"Authorization": f"Bearer {token}"}

    dash_res = client.get("/api/v1/hod/dashboard", headers=headers)
    assert dash_res.status_code == 200
    data = dash_res.json()

    assert "today_classes" in data
    assert "today_classes_count" in data
    assert data["today_classes_count"] == len(data["today_classes"])
    assert data["metrics"]["total_classes"] == 2
    assert data["metrics"]["today_classes_count"] == len(data["today_classes"])
    assert len(data["today_classes"]) == 14  # 14 classes scheduled on Saturday

    # Verify chronological order
    times = [c["start_time"] for c in data["today_classes"]]
    assert times == sorted(times)

    # Check status assignment
    for tc in data["today_classes"]:
        assert tc["status"] in ("COMPLETED", "IN_PROGRESS", "UPCOMING", "CANCELLED")
        assert tc["subject_name"] != ""
        assert tc["class_name"] != ""


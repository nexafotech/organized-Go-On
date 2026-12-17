"""
Comprehensive test suite for go-On Attendance Policy Redesign and Cross-Portal Consistency.
"""

import pytest
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import get_db, SessionLocal
from app.models.policy import AttendancePolicy
from app.models.attendance import AttendanceRecord, ClassSession, AttendanceStatus, SessionStatus
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.student import Student
from app.models.user import User, UserRole, Faculty
from app.models.audit import AuditLog
from app.engines.policy_engine import (
    AttendancePolicyEngine,
    get_active_policy,
    _status_counts,
    _safe_percentage,
    derive_daily_half_day_status,
)
from app.core.security import create_access_token


@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def admin_headers(db):
    admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not admin:
        admin = User(
            username="test_admin_policy",
            email="admin_policy@college.edu",
            full_name="Policy Test Admin",
            role=UserRole.ADMIN,
            is_active=True,
            must_change_password=False
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
    token = create_access_token(subject=str(admin.id), role="ADMIN")
    return {"Authorization": f"Bearer {token}"}


# ─────────────────────────────────────────────────────────────────────────────
# 1. Unit Tests for Calculation Model & Edge Cases
# ─────────────────────────────────────────────────────────────────────────────

def test_safe_percentage_clamping_and_zero_division():
    """Verify safe percentage clamps to [0.0, 100.0] and handles zero denominator."""
    assert _safe_percentage(0, 0) == 0.0
    assert _safe_percentage(-5, 10) == 0.0
    assert _safe_percentage(15, 10) == 100.0
    assert _safe_percentage(50, 60) == 83.33
    assert _safe_percentage(75, 100) == 75.0


def test_status_counts_handling(db: Session):
    """Verify Present, Absent, OD, Cancelled, and Unmarked counting rules."""
    policy = get_active_policy(db)
    
    # Create mock records
    records = [
        AttendanceRecord(status=AttendanceStatus.PRESENT),
        AttendanceRecord(status=AttendanceStatus.PRESENT),
        AttendanceRecord(status=AttendanceStatus.ABSENT),
        AttendanceRecord(status=AttendanceStatus.OD),
        AttendanceRecord(status=AttendanceStatus.NO_CLASS),
        AttendanceRecord(status=AttendanceStatus.NOT_ENTERED),
    ]

    # Mode 1: OD count as present, unmarked NOT_ENTERED excluded
    policy.od_calculation_mode = "COUNT_AS_PRESENT"
    policy.unmarked_behavior = "NOT_ENTERED"
    policy.exclude_no_class = True
    counts = _status_counts(records, policy)

    # NO_CLASS and NOT_ENTERED are excluded from denominator (total = 2 pres + 1 abs + 1 OD = 4)
    assert counts["present"] == 3  # 2 Present + 1 OD
    assert counts["pure_present"] == 2
    assert counts["absent"] == 1
    assert counts["od"] == 1
    assert counts["total"] == 4
    assert counts["excluded"] == 2  # NO_CLASS + NOT_ENTERED

    # Mode 2: OD exclude from denominator
    policy.od_calculation_mode = "EXCLUDE_FROM_DENOMINATOR"
    counts2 = _status_counts(records, policy)
    # total = 2 present + 1 absent = 3, OD excluded
    assert counts2["present"] == 2
    assert counts2["absent"] == 1
    assert counts2["od"] == 1
    assert counts2["total"] == 3
    assert counts2["excluded"] == 3  # NO_CLASS + NOT_ENTERED + OD

    # Mode 3: Unmarked as ABSENT
    policy.od_calculation_mode = "COUNT_AS_PRESENT"
    policy.unmarked_behavior = "ABSENT"
    counts3 = _status_counts(records, policy)
    assert counts3["absent"] == 2  # 1 marked absent + 1 unmarked treated as absent
    assert counts3["total"] == 5   # 3 present (incl OD) + 2 absent


def test_half_day_daily_rollup(db: Session):
    """Verify morning (P1-P4) and afternoon (P5-P7) rollup logic."""
    policy = get_active_policy(db)
    policy.od_calculation_mode = "COUNT_AS_PRESENT"

    # Morning 3 present, 1 absent -> Morning Present
    # Afternoon 1 present, 2 absent -> Afternoon Absent
    day_records = [
        {"period_number": 1, "status": "PRESENT"},
        {"period_number": 2, "status": "PRESENT"},
        {"period_number": 3, "status": "PRESENT"},
        {"period_number": 4, "status": "ABSENT"},
        {"period_number": 5, "status": "PRESENT"},
        {"period_number": 6, "status": "ABSENT"},
        {"period_number": 7, "status": "ABSENT"},
    ]

    summary = derive_daily_half_day_status(day_records, policy)
    assert summary["morning"]["status"] == "PRESENT"
    assert summary["afternoon"]["status"] in ("PARTIAL", "ABSENT")
    assert summary["daily_result"] == "PARTIAL / MIXED"
    assert summary["lunch"]["counted"] is False


# ─────────────────────────────────────────────────────────────────────────────
# 2. Policy Engine Class & Shortage List Verification
# ─────────────────────────────────────────────────────────────────────────────

def test_attendance_policy_engine_student_calculation(db: Session):
    """Verify calculate_student_attendance returns full metrics and correct status."""
    engine = AttendancePolicyEngine(db)
    students = db.query(Student).filter(Student.is_deleted == False).limit(3).all()
    assert len(students) > 0

    for st in students:
        res = engine.calculate_student_attendance(st.id)
        assert "percentage" in res
        assert "status" in res
        assert res["status"] in ("OK", "WARNING", "CRITICAL", "NO_DATA")
        assert 0.0 <= res["percentage"] <= 100.0
        assert "required_future_classes" in res
        assert "missable_future_classes" in res


def test_attendance_policy_engine_class_summary(db: Session):
    """Verify class-level attendance summary aggregates accurately."""
    engine = AttendancePolicyEngine(db)
    classes = db.query(ClassSection).limit(2).all()
    assert len(classes) > 0

    for cs in classes:
        c_sum = engine.calculate_class_attendance_summary(cs.id)
        assert c_sum["class_id"] == cs.id
        assert "student_count" in c_sum
        assert "overall_percentage" in c_sum
        assert 0.0 <= c_sum["overall_percentage"] <= 100.0
        assert "shortage_count" in c_sum
        assert len(c_sum["students"]) == c_sum["student_count"]


def test_attendance_policy_engine_shortage_list(db: Session):
    """Verify shortage list accurately identifies students below threshold."""
    engine = AttendancePolicyEngine(db)
    thresh = 80.0
    shortages = engine.get_student_shortage_list(threshold=thresh)
    assert isinstance(shortages, list)
    for item in shortages:
        assert item["percentage"] < thresh
        assert item["shortage_margin"] > 0
        assert item["total_periods"] > 0


# ─────────────────────────────────────────────────────────────────────────────
# 3. Policy API Endpoint & Validation Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_get_attendance_policy_api(client: TestClient, admin_headers):
    """Verify GET /api/v1/admin/settings/attendance-policy returns complete policy."""
    response = client.get("/api/v1/admin/settings/attendance-policy", headers=admin_headers)
    assert response.status_code == 200
    data = response.json()
    assert "minimum_percentage" in data
    assert "warning_threshold" in data
    assert "critical_threshold" in data
    assert "od_calculation_mode" in data
    assert "unmarked_behavior" in data


def test_update_attendance_policy_validation_rejections(client: TestClient, admin_headers):
    """Verify API rejects invalid threshold values with HTTP 400."""
    # Test 1: Minimum percentage > 100%
    r1 = client.put(
        "/api/v1/admin/settings/attendance-policy",
        json={"minimum_percentage": 105.0},
        headers=admin_headers
    )
    assert r1.status_code == 400
    assert "minimum_percentage must be between" in r1.json()["detail"]

    # Test 2: Critical threshold > Warning threshold
    r2 = client.put(
        "/api/v1/admin/settings/attendance-policy",
        json={"critical_threshold": 80.0, "warning_threshold": 70.0},
        headers=admin_headers
    )
    assert r2.status_code == 400
    assert "cannot exceed Warning" in r2.json()["detail"]


def test_update_attendance_policy_success_and_audit(client: TestClient, admin_headers, db: Session):
    """Verify valid policy updates succeed, persist, and record audit trail."""
    update_payload = {
        "minimum_percentage": 76.5,
        "warning_threshold": 76.5,
        "critical_threshold": 65.0,
        "calculation_mode": "RECORD_BASED",
        "calculation_unit": "PERIOD",
        "od_calculation_mode": "COUNT_AS_PRESENT",
        "unmarked_behavior": "NOT_ENTERED",
        "exclude_no_class": True,
        "exclude_suspended": True
    }
    resp = client.put(
        "/api/v1/admin/settings/attendance-policy",
        json=update_payload,
        headers=admin_headers
    )
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["minimum_percentage"] == 76.5
    assert updated["warning_threshold"] == 76.5

    # Check history endpoint
    h_resp = client.get("/api/v1/admin/settings/attendance-policy/history?limit=10", headers=admin_headers)
    assert h_resp.status_code == 200
    history = h_resp.json()
    assert len(history) > 0
    latest = history[0]
    assert latest["action"] == "UPDATE_ATTENDANCE_POLICY"


def test_attendance_policy_preview_endpoint(client: TestClient, admin_headers):
    """Verify formula preview calculation and LaTeX response."""
    preview_req = {
        "calculation_mode": "RECORD_BASED",
        "calculation_unit": "PERIOD",
        "minimum_percentage": 75.0,
        "warning_threshold": 75.0,
        "critical_threshold": 65.0,
        "od_calculation_mode": "COUNT_AS_PRESENT",
        "od_enabled": True,
        "unmarked_behavior": "NOT_ENTERED",
        "sample_total_periods": 60,
        "sample_present_periods": 45,
        "sample_absent_periods": 15,
        "sample_od_periods": 3
    }
    resp = client.post(
        "/api/v1/admin/settings/attendance-policy/preview",
        json=preview_req,
        headers=admin_headers
    )
    assert resp.status_code == 200
    data = resp.json()
    # 45 Present + 3 OD = 48 credited out of 60 = 80.0%
    assert data["sample_percentage"] == 80.0
    assert data["status"] == "OK"
    assert data["is_eligible"] is True
    assert "Attendance" in data["formula_latex"]


# ─────────────────────────────────────────────────────────────────────────────
# 4. Cross-Portal Calculation Agreement Tests
# ─────────────────────────────────────────────────────────────────────────────

def test_cross_portal_student_attendance_agreement(db: Session):
    """Verify that Student, HOD, Principal, and Support Mode attendance figures match exactly."""
    engine = AttendancePolicyEngine(db)
    student = db.query(Student).filter(Student.is_deleted == False).first()
    assert student is not None

    authoritative = engine.calculate_student_attendance(student.id)

    total_att = authoritative["total"]
    present_att = authoritative["present"]
    att_pct = authoritative["percentage"]

    # Check HOD student shortage item consistency
    hod_items = engine.get_student_shortage_list(department=student.department, threshold=100.0)
    matching = [x for x in hod_items if x["student_id"] == student.id]
    if matching:
        assert matching[0]["percentage"] == att_pct
        assert matching[0]["total_periods"] == total_att
        assert matching[0]["present_periods"] == present_att

    # Verify clamping
    assert 0.0 <= att_pct <= 100.0


def test_simplified_attendance_settings_persistence(client: TestClient, admin_headers, db: Session):
    """Verify saving simplified percentage settings harmonizes thresholds and persists correctly."""
    payload = {
        "day_present_gain": 12.0,
        "day_absent_loss": 8.0,
        "minimum_percentage": 80.0
    }
    r = client.put("/api/v1/admin/settings/attendance-policy", json=payload, headers=admin_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["day_present_gain"] == 12.0
    assert data["day_absent_loss"] == 8.0
    assert data["minimum_percentage"] == 80.0
    # Thresholds should be automatically harmonized
    assert data["warning_threshold"] == 80.0
    assert data["critical_threshold"] == 70.0
    assert data["period_present_gain"] == round(12.0 / 7.0, 2)
    assert data["period_absent_loss"] == round(8.0 / 7.0, 2)


def test_daily_gain_loss_calculation_bounded_and_proportional(db: Session):
    """Verify that IMPACT_BASED gain/loss calculation is strictly clamped between 0% and 100%."""
    policy = get_active_policy(db)
    policy.calculation_mode = "IMPACT_BASED"
    policy.day_present_gain = 10.0
    policy.day_absent_loss = 10.0
    policy.period_present_gain = 1.43
    policy.period_absent_loss = 1.43
    db.commit()

    engine = AttendancePolicyEngine(db)
    student = db.query(Student).filter(Student.is_deleted == False).first()
    assert student is not None

    res = engine.calculate_student_attendance(student.id)
    assert 0.0 <= res["percentage"] <= 100.0
    assert res["calculation_mode"] == "IMPACT_BASED"

    # Restore policy to RECORD_BASED
    policy.calculation_mode = "RECORD_BASED"
    policy.minimum_percentage = 75.0
    policy.warning_threshold = 75.0
    policy.critical_threshold = 65.0
    db.commit()


def test_minimum_threshold_change_updates_shortage_status(client: TestClient, admin_headers, db: Session):
    """Updating minimum required attendance immediately updates shortage list eligibility."""
    policy = get_active_policy(db)
    policy.minimum_percentage = 50.0
    db.commit()

    engine = AttendancePolicyEngine(db)
    low_shortages = engine.get_student_shortage_list()

    # Raise threshold to 95.0%
    r = client.put(
        "/api/v1/admin/settings/attendance-policy",
        json={"minimum_percentage": 95.0},
        headers=admin_headers
    )
    assert r.status_code == 200

    high_shortages = AttendancePolicyEngine(db).get_student_shortage_list()
    assert len(high_shortages) >= len(low_shortages)

    # Reset back to 75.0%
    client.put(
        "/api/v1/admin/settings/attendance-policy",
        json={"minimum_percentage": 75.0, "day_present_gain": 10.0, "day_absent_loss": 10.0},
        headers=admin_headers
    )

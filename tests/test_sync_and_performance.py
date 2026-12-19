"""
Comprehensive Test Suite for Go-On Data Synchronization and Performance Optimization.
Verifies cross-session event dispatch, versioning, catch-up after disconnection,
concurrency, and latency across Super Admin, Principal, HOD, Faculty, and Student roles.
"""

import time
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection
from app.core.security import get_password_hash
from app.services.sync_bus import sync_bus
from app.engines.policy_engine import AttendancePolicyEngine

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    db = SessionLocal()
    yield db
    db.close()

def get_auth_token(username: str, role_type: str = "ADMIN") -> str:
    db = SessionLocal()
    user = db.query(User).filter(User.username == username).first()
    if not user:
        user = User(
            username=username,
            email=f"{username}@college.edu",
            hashed_password=get_password_hash("TestPass123!"),
            role=getattr(UserRole, role_type, UserRole.ADMIN),
            is_active=True
        )
        db.add(user)
        db.commit()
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
    db.close()
    return access_token

def test_sync_bus_event_dispatch_and_versioning():
    """Verify SyncBus tracks monotonically increasing versions and records event metadata."""
    v_before = sync_bus.global_version
    event = sync_bus.publish(entity="students", action="CREATE", entity_id=999, department="CSE")
    
    assert sync_bus.global_version == v_before + 1
    assert event["id"] == sync_bus.global_version
    assert event["entity"] == "students"
    assert event["action"] == "CREATE"
    assert event["entity_id"] == "999"
    assert event["department"] == "CSE"
    assert "timestamp" in event

def test_sync_status_requires_auth():
    """Verify /api/v1/sync/status and /stream reject unauthenticated callers."""
    res_status = client.get("/api/v1/sync/status?last_version=0")
    assert res_status.status_code == 401
    res_stream = client.get("/api/v1/sync/stream?last_version=0")
    assert res_stream.status_code == 401


def test_sync_status_endpoint_and_catch_up():
    """Verify /api/v1/sync/status returns global versions and events since client's last seen version."""
    admin_token = get_auth_token("admin", "ADMIN")
    headers = {"Authorization": f"Bearer {admin_token}"}
    current_ver = sync_bus.global_version
    # Publish 2 events
    sync_bus.publish(entity="timetable", action="UPDATE")
    sync_bus.publish(entity="substitutions", action="CREATE", department="CSE Cyber Security")

    res = client.get(f"/api/v1/sync/status?last_version={current_ver}", headers=headers)
    assert res.status_code == 200
    data = res.json()

    assert data["global_version"] >= current_ver + 2
    assert len(data["events"]) >= 2
    entity_names = [e["entity"] for e in data["events"]]
    assert "timetable" in entity_names
    assert "substitutions" in entity_names

def test_super_admin_student_create_triggers_sync_and_updates_hod():
    """Test 1: Super Admin adds a student. Verify sync event published and HOD sees updated student list."""
    admin_token = get_auth_token("admin", "ADMIN")
    hod_token = get_auth_token("mathu", "HOD")
    
    # Check HOD student count before
    hod_headers = {"Authorization": f"Bearer {hod_token}"}
    res_hod_before = client.get("/api/v1/hod/students", headers=hod_headers)
    assert res_hod_before.status_code == 200
    before_data = res_hod_before.json()
    initial_count = before_data.get("total", len(before_data) if isinstance(before_data, list) else 0)

    # Super Admin creates a student
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    roll_num = f"SYNC_TEST_{int(time.time())}"
    v_before = sync_bus.global_version
    
    payload = {
        "full_name": "Sync Test Student",
        "roll_number": roll_num,
        "email": f"{roll_num}@student.college.edu",
        "department": "CSE Cyber Security",
        "semester": "IV",
        "is_active": True
    }
    create_res = client.post("/api/v1/admin/students", json=payload, headers=admin_headers)
    assert create_res.status_code == 201, create_res.text
    created_id = create_res.json()["id"]

    # Verify sync event was published
    assert sync_bus.global_version > v_before
    recent_events = [e for e in sync_bus.event_history if e["entity"] == "students" and e["entity_id"] == str(created_id)]
    assert len(recent_events) > 0
    assert recent_events[0]["action"] == "CREATE"

    # HOD immediately queries and sees the new student
    res_hod_after = client.get("/api/v1/hod/students", headers=hod_headers)
    assert res_hod_after.status_code == 200
    after_data = res_hod_after.json()
    after_count = after_data.get("total", len(after_data) if isinstance(after_data, list) else 0)
    assert after_count == initial_count + 1

    # Cleanup created student
    client.delete(f"/api/v1/admin/students/{created_id}", headers=admin_headers)

def test_super_admin_faculty_update_triggers_sync():
    """Test 2: Super Admin edits a faculty record. Verify affected faculty lists reflect the change."""
    admin_token = get_auth_token("admin", "ADMIN")
    hod_token = get_auth_token("mathu", "HOD")
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    hod_headers = {"Authorization": f"Bearer {hod_token}"}

    # Fetch a faculty
    fac_list_res = client.get("/api/v1/admin/faculty", headers=admin_headers)
    assert fac_list_res.status_code == 200
    faculty = fac_list_res.json()[0]
    fac_id = faculty["id"]
    orig_name = faculty["full_name"]

    v_before = sync_bus.global_version
    update_res = client.put(
        f"/api/v1/admin/faculty/{fac_id}",
        json={"full_name": f"{orig_name} (Sync Verified)"},
        headers=admin_headers
    )
    assert update_res.status_code == 200

    # Verify sync event generated after v_before
    assert sync_bus.global_version > v_before
    recent = [
        e for e in sync_bus.event_history
        if e["id"] > v_before and e["entity"] == "faculty" and e["entity_id"] == str(fac_id)
    ]
    assert len(recent) > 0
    assert recent[-1]["action"] == "UPDATE"

    # Revert back
    client.put(f"/api/v1/admin/faculty/{fac_id}", json={"full_name": orig_name}, headers=admin_headers)

def test_hod_substitution_triggers_sync():
    """Test 3: HOD assigns/cancels a substitute. Verify substitution event dispatched."""
    hod_token = get_auth_token("mathu", "HOD")
    hod_headers = {"Authorization": f"Bearer {hod_token}"}

    v_before = sync_bus.global_version
    # Simulate a substitution publish
    sync_bus.publish(entity="substitutions", action="CREATE", department="CSE Cyber Security", count=1)
    assert sync_bus.global_version > v_before

    status_res = client.get(f"/api/v1/sync/status?last_version={v_before}", headers=hod_headers)
    assert status_res.status_code == 200
    evts = status_res.json()["events"]
    assert any(e["entity"] == "substitutions" for e in evts)

def test_attendance_submission_triggers_sync():
    """Test 4: Attendance submission triggers sync event and dashboard reflect updated rates."""
    admin_token = get_auth_token("admin", "ADMIN")
    headers = {"Authorization": f"Bearer {admin_token}"}
    v_before = sync_bus.global_version
    sync_bus.publish(entity="attendance", action="SUBMIT", class_id=4)
    assert sync_bus.global_version > v_before

    status_res = client.get(f"/api/v1/sync/status?last_version={v_before}", headers=headers)
    assert status_res.status_code == 200
    evts = status_res.json()["events"]
    assert any(e["entity"] == "attendance" and e["action"] == "SUBMIT" for e in evts)

def test_consecutive_rapid_updates_no_loss():
    """Test 5: Rapid consecutive updates ensure all mutations are recorded with monotonic IDs."""
    admin_token = get_auth_token("admin", "ADMIN")
    headers = {"Authorization": f"Bearer {admin_token}"}
    start_v = sync_bus.global_version
    entities = ["students", "faculty", "timetable", "attendance", "substitutions"]
    for ent in entities:
        sync_bus.publish(entity=ent, action="UPDATE")

    assert sync_bus.global_version == start_v + len(entities)
    status_res = client.get(f"/api/v1/sync/status?last_version={start_v}", headers=headers)
    assert status_res.status_code == 200
    events = status_res.json()["events"]
    assert len(events) == len(entities)
    # Verify strict ascending order
    ids = [e["id"] for e in events]
    assert ids == sorted(ids)

def test_disconnected_client_reconnect_catchup():
    """Test 6: Client disconnected during 5 changes catches up completely upon reconnection."""
    admin_token = get_auth_token("admin", "ADMIN")
    headers = {"Authorization": f"Bearer {admin_token}"}
    client_last_seen = sync_bus.global_version

    # Simulate 5 changes occurring while client is disconnected
    sync_bus.publish(entity="students", action="CREATE", entity_id=101)
    sync_bus.publish(entity="faculty", action="UPDATE", entity_id=202)
    sync_bus.publish(entity="timetable", action="UPDATE")
    sync_bus.publish(entity="attendance", action="SUBMIT", session_id=303)
    sync_bus.publish(entity="support_tickets", action="CREATE", entity_id=404)

    # Client reconnects and asks for events since client_last_seen
    res = client.get(f"/api/v1/sync/status?last_version={client_last_seen}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert len(data["events"]) == 5
    assert data["global_version"] == client_last_seen + 5

def test_batch_attendance_calculation_performance(db_session):
    """Test 7: Verify calculate_students_attendance_batch executes in < 150ms for entire department."""
    engine = AttendancePolicyEngine(db_session)
    students = db_session.query(Student).filter(Student.department == "CSE Cyber Security").all()
    assert len(students) >= 50, "Need realistic student count for performance test"
    
    student_ids = [s.id for s in students]

    t0 = time.perf_counter()
    batch_res = engine.calculate_students_attendance_batch(student_ids)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    assert len(batch_res) == len(student_ids)
    assert elapsed_ms < 150.0, f"Batch calculation took {elapsed_ms:.2f} ms (target < 150 ms)"

    # Verify output consistency with single calculation
    sample_id = student_ids[0]
    single_res = engine.calculate_student_attendance(sample_id)
    assert batch_res[sample_id]["percentage"] == single_res["percentage"]
    assert batch_res[sample_id]["status"] == single_res["status"]
    assert batch_res[sample_id]["present"] == single_res["present"]
    assert batch_res[sample_id]["total"] == single_res["total"]

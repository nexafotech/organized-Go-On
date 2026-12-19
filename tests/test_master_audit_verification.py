"""
GO-ON Master Audit Verification Suite (Phases 4.F, 9, 10, 12).
Tests security hardening, manual attendance correctness, holiday & cross-class guards,
co-faculty authorization, CV accuracy/rejection separation on non-student demo fixtures,
headless 503 reporting, RecognitionIndex invalidation, and E2E Workflows 1-7.
"""

import io
import json
import os
import shutil
import time
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import cv2
import numpy as np
import pytest
pytestmark = pytest.mark.institutional
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token, get_password_hash
from app.engines.attendance_engine import get_ist_now, start_class_session
from app.engines.policy_engine import AttendancePolicyEngine
from app.engines.recognition.base import RecognitionConfig
from app.engines.recognition.factory import HeadlessArcFaceRecognitionEngine, RecognitionEngineFactory
from app.engines.recognition.scrfd_arcface import ScrfdArcFaceRecognitionEngine
from app.main import app
from app.models.academic import ClassSection, FacultyAssignment, Period, Subject, TimetableEntry
from app.models.attendance import (
    AttendanceAuditHistory,
    AttendanceRecord,
    AttendanceStatus,
    ClassSession,
    FaceEmbedding,
    SessionStatus,
)
from app.models.holiday import Holiday, HolidayScope, HolidayStatus, HolidayType
from app.models.student import Student
from app.models.user import Faculty, User, UserRole
from app.services.recognition_index import recognition_index

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

DEMO_PHOTO_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "demo",
    "demo_class_group_photo.jpg",
)


def _crop_face_jpeg(img_bgr: np.ndarray, bbox: tuple, pad_ratio: float = 0.45) -> bytes:
    """Crop a single padded face region from a non-student demo photo for synthetic tests."""
    h, w = img_bgr.shape[:2]
    top, right, bottom, left = bbox
    fw = max(1, right - left)
    fh = max(1, bottom - top)
    px = int(fw * pad_ratio)
    py = int(fh * pad_ratio)
    y1 = max(0, top - py)
    y2 = min(h, bottom + py)
    x1 = max(0, left - px)
    x2 = min(w, right + px)
    crop = img_bgr[y1:y2, x1:x2]
    ok, buf = cv2.imencode(".jpg", crop, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    assert ok
    return buf.tobytes()


@pytest.fixture
def audit_env(tmp_path):
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    recognition_index.invalidate()
    orig_dataset_dir = settings.STUDENT_FACE_DATASET_DIR
    settings.STUDENT_FACE_DATASET_DIR = str(tmp_path / "student_faces")
    os.makedirs(settings.STUDENT_FACE_DATASET_DIR, exist_ok=True)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Core identities
    admin_u = User(
        id=1,
        username="audit_admin",
        email="audit_admin@college.edu",
        hashed_password=get_password_hash("AdminPass123!"),
        role=UserRole.ADMIN,
        is_active=True,
    )
    fac_u = User(
        id=2,
        username="audit_fac1",
        email="fac1@college.edu",
        hashed_password=get_password_hash("FacultyPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    cofac_u = User(
        id=3,
        username="audit_fac2",
        email="fac2@college.edu",
        hashed_password=get_password_hash("FacultyPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    other_fac_u = User(
        id=4,
        username="audit_other_fac",
        email="other@college.edu",
        hashed_password=get_password_hash("FacultyPass123!"),
        role=UserRole.FACULTY,
        is_active=True,
    )
    stu_u1 = User(
        id=5,
        username="audit_stu1",
        email="stu1@college.edu",
        hashed_password=get_password_hash("StudentPass123!"),
        role=UserRole.STUDENT,
        login_identifier="AUDIT001",
        is_active=True,
    )
    stu_u2 = User(
        id=6,
        username="audit_stu2",
        email="stu2@college.edu",
        hashed_password=get_password_hash("StudentPass123!"),
        role=UserRole.STUDENT,
        login_identifier="AUDIT002",
        is_active=True,
    )
    other_stu_u = User(
        id=7,
        username="audit_other_stu",
        email="otherstu@college.edu",
        hashed_password=get_password_hash("StudentPass123!"),
        role=UserRole.STUDENT,
        login_identifier="OTHER001",
        is_active=True,
    )
    db.add_all([admin_u, fac_u, cofac_u, other_fac_u, stu_u1, stu_u2, other_stu_u])
    db.flush()

    fac1 = Faculty(id=1, user_id=2, employee_id="EMP01", full_name="Primary Faculty", department="CSE Cyber Security")
    fac2 = Faculty(id=2, user_id=3, employee_id="EMP02", full_name="Co Faculty", department="CSE Cyber Security")
    other_fac = Faculty(id=3, user_id=4, employee_id="EMP03", full_name="Outsider Faculty", department="Mechanical")
    db.add_all([fac1, fac2, other_fac])

    c1 = ClassSection(id=1, name="II Year Cyber", grade_level="2", academic_year="2026-2027", class_advisor_id=1)
    c2 = ClassSection(id=2, name="II Year Mech", grade_level="2", academic_year="2026-2027", class_advisor_id=3)
    db.add_all([c1, c2])

    s1 = Student(id=1, user_id=5, roll_number="AUDIT001", full_name="Synthetic One", department="CSE Cyber Security", class_id=1, is_active=True)
    s2 = Student(id=2, user_id=6, roll_number="AUDIT002", full_name="Synthetic Two", department="CSE Cyber Security", class_id=1, is_active=True)
    s_other = Student(id=3, user_id=7, roll_number="OTHER001", full_name="Synthetic Mech", department="Mechanical", class_id=2, is_active=True)
    db.add_all([s1, s2, s_other])

    subj1 = Subject(id=1, code="CY101", name="Applied Crypto")
    subj2 = Subject(id=2, code="CY102", name="Network Defense")
    db.add_all([subj1, subj2])

    p1 = Period(id=1, period_number=1, name="Period 1", start_time="08:00", end_time="09:00")
    p2 = Period(id=2, period_number=2, name="Period 2", start_time="09:00", end_time="10:00")
    db.add_all([p1, p2])
    db.flush()

    asgn1 = FacultyAssignment(id=1, faculty_id=1, subject_id=1, class_id=1)
    asgn1.authorized_faculty.append(fac2)  # Co-faculty
    asgn2 = FacultyAssignment(id=2, faculty_id=1, subject_id=2, class_id=1)
    db.add_all([asgn1, asgn2])

    ist_now = get_ist_now()
    today_str = ist_now.strftime("%Y-%m-%d")
    today_dow = ist_now.strftime("%A")

    tt1 = TimetableEntry(id=1, day_of_week=today_dow, period_id=1, assignment_id=1)
    tt2 = TimetableEntry(id=2, day_of_week=today_dow, period_id=2, assignment_id=2)
    db.add_all([tt1, tt2])
    db.commit()

    def make_headers(user: User):
        tok = create_access_token(subject=user.id, role=user.role.value)
        return {"Authorization": f"Bearer {tok}"}

    client = TestClient(app)
    try:
        yield {
            "client": client,
            "db": db,
            "today": today_str,
            "dow": today_dow,
            "admin_h": make_headers(admin_u),
            "fac_h": make_headers(fac_u),
            "cofac_h": make_headers(cofac_u),
            "other_fac_h": make_headers(other_fac_u),
            "stu1_h": make_headers(stu_u1),
            "stu2_h": make_headers(stu_u2),
        }
    finally:
        app.dependency_overrides.clear()
        recognition_index.invalidate()
        settings.STUDENT_FACE_DATASET_DIR = orig_dataset_dir
        shutil.rmtree(str(tmp_path / "student_faces"), ignore_errors=True)
        db.close()
        Base.metadata.drop_all(bind=test_engine)


def test_security_sync_requires_auth_and_stage_local_post_only(audit_env):
    client = audit_env["client"]
    assert client.get("/api/v1/sync/status?last_version=0").status_code == 401
    assert client.get("/api/v1/sync/stream?last_version=0").status_code == 401
    assert client.get("/api/v1/sync/status?last_version=0", headers=audit_env["admin_h"]).status_code == 200
    assert client.get("/api/v1/admin/app-updates/stage-local", headers=audit_env["admin_h"]).status_code in (404, 405)
    assert client.get("/api/v1/admin/app-updates/stage-local-dist", headers=audit_env["admin_h"]).status_code in (404, 405)


def test_manual_attendance_guards_and_audit_trail(audit_env):
    client = audit_env["client"]
    db = audit_env["db"]
    today = audit_env["today"]

    # 1. Start session for tt1 explicitly, then start session for tt2 explicitly -> must NOT return tt1's session
    past_dt = datetime.strptime(today, "%Y-%m-%d").replace(hour=11, minute=0)
    s1 = start_class_session(db, faculty_id=1, dt=past_dt, timetable_entry_id=1)
    s2 = start_class_session(db, faculty_id=1, dt=past_dt, timetable_entry_id=2)
    assert s1.id != s2.id
    assert s1.timetable_entry_id == 1
    assert s2.timetable_entry_id == 2

    # 2. Invalid status MUST be rejected cleanly (never coerced to OD)
    bad_status_resp = client.post(
        f"/api/v1/faculty/sessions/{s1.id}/attendance",
        headers=audit_env["fac_h"],
        json={"student_id": 1, "status": "NO_CLASS"},
    )
    assert bad_status_resp.status_code == 400

    # 3. Cross-class student MUST be rejected in manual mark, confirm-recognition, and admin/attendance/manual
    cross_manual = client.post(
        f"/api/v1/faculty/sessions/{s1.id}/attendance",
        headers=audit_env["fac_h"],
        json={"student_id": 3, "status": "PRESENT"},
    )
    assert cross_manual.status_code in (400, 403)

    cross_confirm = client.post(
        f"/api/v1/faculty/sessions/{s1.id}/confirm-recognition",
        headers=audit_env["fac_h"],
        json={"confirmed_candidates": [{"student_id": 3, "status": "PRESENT"}]},
    )
    assert cross_confirm.status_code == 400

    cross_admin = client.post(
        "/api/v1/admin/attendance/manual",
        headers=audit_env["admin_h"],
        json={"session_id": s1.id, "student_id": 3, "status": "PRESENT"},
    )
    assert cross_admin.status_code == 400
    assert db.query(AttendanceRecord).filter(AttendanceRecord.student_id == 3).count() == 0

    # 4. Co-faculty MUST be allowed to view class attendance summary
    cofac_sum = client.get(
        "/api/v1/faculty/reports/class-summary?class_id=1&subject_id=1",
        headers=audit_env["cofac_h"],
    )
    assert cofac_sum.status_code == 200


def test_holiday_exemption_blocks_faculty_and_advisor_submission(audit_env):
    db = audit_env["db"]
    client = audit_env["client"]
    today = audit_env["today"]

    # Department holiday with different casing/trailing spaces
    h = Holiday(
        title="Audit Founder Day",
        holiday_type=HolidayType.FULL_DAY,
        start_date=today,
        end_date=today,
        scope=HolidayScope.DEPARTMENT,
        department="  cse cyber security ",
        created_by_user_id=1,
        creator_role="ADMIN",
        status=HolidayStatus.ACTIVE,
    )
    db.add(h)
    db.commit()

    fac_res = client.post(
        "/api/v1/faculty/attendance/submit",
        headers=audit_env["fac_h"],
        json={
            "timetable_entry_id": 1,
            "date": today,
            "records": [{"student_id": 1, "status": "PRESENT"}],
        },
    )
    assert fac_res.status_code == 400
    assert "holiday" in fac_res.json()["detail"].lower()

    adv_res = client.post(
        "/api/v1/faculty/class-advisor/submit",
        headers=audit_env["fac_h"],
        json={
            "timetable_entry_id": 1,
            "date": today,
            "records": [{"student_id": 1, "status": "PRESENT"}],
        },
    )
    assert adv_res.status_code == 400
    assert "holiday" in adv_res.json()["detail"].lower()


def test_headless_engine_returns_503_across_biometric_endpoints(audit_env):
    client = audit_env["client"]
    headless = HeadlessArcFaceRecognitionEngine()
    img_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x01\x00\x01\x00\x01\x00\x00\xff\xd9"

    with patch("app.engines.recognition.factory.RecognitionEngineFactory.get_engine", return_value=headless):
        r1 = client.post(
            "/api/v1/admin/students/1/enroll-face",
            headers=audit_env["admin_h"],
            files={"file": ("t.jpg", img_bytes, "image/jpeg")},
        )
        assert r1.status_code == 503

        r2 = client.post(
            "/api/v1/student/enroll-face/validate-pose",
            headers=audit_env["stu1_h"],
            data={"step": "FRONTAL"},
            files={"file": ("t.jpg", img_bytes, "image/jpeg")},
        )
        assert r2.status_code == 503


def test_cv_accuracy_unknown_rejection_and_e2e_workflows_1_to_7(audit_env):
    """
    Executes Phase 4.F quantitative synthetic benchmark + Phase 10 E2E Workflows 1-7
    using ONLY non-student demo/synthetic imagery.
    """
    if not os.path.exists(DEMO_PHOTO_PATH):
        pytest.skip("Demo photo not present")

    client = audit_env["client"]
    db = audit_env["db"]
    today = audit_env["today"]

    # --- WORKFLOW 1: Admin creates student -> DB persists -> Student logs in ---
    stu_create = client.post(
        "/api/v1/admin/students",
        headers=audit_env["admin_h"],
        json={
            "roll_number": "E2E_STU_01",
            "full_name": "E2E Student",
            "email": "e2estu@college.edu",
            "class_id": 1,
            "department": "CSE Cyber Security",
            "password": "E2eStudentPass123!",
        },
    )
    assert stu_create.status_code in (200, 201), stu_create.text
    e2e_stu_id = stu_create.json()["id"]
    stu_login = client.post(
        "/api/v1/auth/student/login",
        json={"identifier": "E2E_STU_01", "password": "E2eStudentPass123!"},
    )
    assert stu_login.status_code == 200, stu_login.text
    e2e_stu_h = {"Authorization": f"Bearer {stu_login.json()['access_token']}"}
    if stu_login.json().get("force_password_change"):
        cp_res = client.post(
            "/api/v1/auth/change-password",
            headers=e2e_stu_h,
            json={
                "current_password": "E2eStudentPass123!",
                "new_password": "E2eStudentPass123!Updated",
                "confirm_password": "E2eStudentPass123!Updated",
            },
        )
        assert cp_res.status_code == 200, cp_res.text
        stu_unified_login = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "E2E_STU_01", "password": "E2eStudentPass123!Updated"},
        )
    else:
        stu_unified_login = client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "E2E_STU_01", "password": "E2eStudentPass123!"},
        )
    assert stu_unified_login.status_code == 200, stu_unified_login.text
    e2e_stu_h = {"Authorization": f"Bearer {stu_unified_login.json()['access_token']}"}

    # --- WORKFLOW 2: Admin creates faculty -> DB persists -> Faculty logs in ---
    fac_create = client.post(
        "/api/v1/admin/faculty",
        headers=audit_env["admin_h"],
        json={
            "username": "e2efac01",
            "employee_id": "E2EEMP01",
            "full_name": "E2E Faculty",
            "email": "e2efac@college.edu",
            "department": "CSE Cyber Security",
            "password": "E2eFacultyPass123!",
        },
    )
    assert fac_create.status_code in (200, 201), fac_create.text
    fac_login = client.post(
        "/api/v1/auth/login",
        json={"username_or_email": "e2efac01", "password": "E2eFacultyPass123!"},
    )
    assert fac_login.status_code == 200, fac_login.text

    # --- WORKFLOW 3: Faculty manual attendance -> DB confirms -> Student sees update ---
    past_dt = datetime.strptime(today, "%Y-%m-%d").replace(hour=10, minute=5)
    sess = start_class_session(db, faculty_id=1, dt=past_dt, timetable_entry_id=1)
    mark_res = client.post(
        f"/api/v1/faculty/sessions/{sess.id}/attendance",
        headers=audit_env["fac_h"],
        json={"student_id": e2e_stu_id, "status": "PRESENT"},
    )
    assert mark_res.status_code == 200
    assert (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.session_id == sess.id, AttendanceRecord.student_id == e2e_stu_id)
        .first()
        .status
        == AttendanceStatus.PRESENT
    )
    stu_att = client.get("/api/v1/student/attendance", headers=e2e_stu_h)
    assert stu_att.status_code == 200
    assert stu_att.json()["present"] == 1
    assert stu_att.json()["total"] == 1

    # --- WORKFLOWS 4, 5, 6, 7 + CV Synthetic Benchmark ---
    engine = ScrfdArcFaceRecognitionEngine()
    img_bgr = cv2.imread(DEMO_PHOTO_PATH)
    assert img_bgr is not None

    t_det0 = time.perf_counter()
    faces = engine.detect_faces_with_landmarks(img_bgr)
    detect_ms = (time.perf_counter() - t_det0) * 1000
    assert len(faces) == 3, f"Expected 3 faces in demo photo, got {len(faces)}"

    # Align twice -> verify deterministic Umeyama output
    aligned_a = engine.align_face(img_bgr, faces[0]["landmarks"])
    aligned_b = engine.align_face(img_bgr, faces[0]["landmarks"])
    assert np.array_equal(aligned_a, aligned_b)

    # Enroll face 0 -> E2E_STU_01 (e2e_stu_id), keep faces 1 & 2 UNENROLLED as unknown controls
    face0_jpg = _crop_face_jpeg(img_bgr, faces[0]["bbox"])
    face1_jpg = _crop_face_jpeg(img_bgr, faces[1]["bbox"])

    enroll_res = client.post(
        f"/api/v1/admin/students/{e2e_stu_id}/enroll-face?replace=true",
        headers=audit_env["admin_h"],
        files={"file": ("demo0.jpg", face0_jpg, "image/jpeg")},
    )
    assert enroll_res.status_code == 200, enroll_res.text

    # Single-face enrollment rejects multi-face group photo
    multi_reject = client.post(
        "/api/v1/admin/students/2/enroll-face",
        headers=audit_env["admin_h"],
        files={"file": ("group.jpg", open(DEMO_PHOTO_PATH, "rb").read(), "image/jpeg")},
    )
    assert multi_reject.status_code == 400

    # Recognize full demo group photo via active session (Workflow 4 & 5)
    t_rec0 = time.perf_counter()
    rec_resp = client.post(
        f"/api/v1/faculty/sessions/{sess.id}/recognize-image",
        headers=audit_env["fac_h"],
        files={"file": ("demo_group.jpg", open(DEMO_PHOTO_PATH, "rb").read(), "image/jpeg")},
    )
    rec_ms = (time.perf_counter() - t_rec0) * 1000
    assert rec_resp.status_code == 200, rec_resp.text
    rec_data = rec_resp.json()
    assert rec_data["faces_detected"] == 3
    high_ids = [m["student_id"] for m in rec_data["high_confidence_matches"]]
    assert e2e_stu_id in high_ids
    assert len(rec_data["unknown_faces"]) == 2  # Unenrolled demo faces rejected as UNKNOWN

    # Standalone unknown-person recognition must return 0 high confidence matches (Workflow 5)
    class_idx = recognition_index.get_class_index(db, 1, engine)
    unk_res = engine.recognize_image(face1_jpg, class_idx.enrolled_students_list, RecognitionConfig())
    assert unk_res["faces_detected"] >= 1
    assert unk_res["high_confidence_matches"] == 0

    # Corrupt & blank image safety
    corrupt_res = engine.recognize_image(b"invalid-bytes", class_idx.enrolled_students_list)
    assert corrupt_res["success"] is False
    blank_res = engine.recognize_image(np.zeros((200, 200, 3), dtype=np.uint8), class_idx.enrolled_students_list)
    assert blank_res["success"] is True and blank_res["faces_detected"] == 0

    # Workflow 6: duplicate confirm-recognition updates in-place (1 row, not 2)
    conf_body = {"confirmed_candidates": [{"student_id": e2e_stu_id, "status": "PRESENT", "recognized_via": "GROUP_PHOTO"}]}
    c1 = client.post(f"/api/v1/faculty/sessions/{sess.id}/confirm-recognition", headers=audit_env["fac_h"], json=conf_body)
    c2 = client.post(f"/api/v1/faculty/sessions/{sess.id}/confirm-recognition", headers=audit_env["fac_h"], json=conf_body)
    assert c1.status_code == 200 and c2.status_code == 200
    assert (
        db.query(AttendanceRecord)
        .filter(AttendanceRecord.session_id == sess.id, AttendanceRecord.student_id == e2e_stu_id)
        .count()
        == 1
    )

    # Workflow 7: Unauthorized user rejected (other faculty & student)
    assert client.post(f"/api/v1/faculty/sessions/{sess.id}/attendance", headers=audit_env["other_fac_h"], json={"student_id": 1, "status": "PRESENT"}).status_code == 403
    assert client.post(f"/api/v1/faculty/sessions/{sess.id}/attendance", headers=e2e_stu_h, json={"student_id": 1, "status": "PRESENT"}).status_code == 403

    # Index invalidation on disable student -> disabled student disappears from recognition index
    dis_res = client.post(f"/api/v1/admin/students/{e2e_stu_id}/disable", headers=audit_env["admin_h"])
    assert dis_res.status_code == 200
    refreshed_idx = recognition_index.get_class_index(db, 1, engine)
    assert all(s["student_id"] != e2e_stu_id for s in refreshed_idx.enrolled_students_list)

    # Sanity bound on latency printed for benchmark log
    print(f"[CV_BENCH] detect_ms={detect_ms:.1f}, api_recognize_ms={rec_ms:.1f}")

import json
import pytest
pytestmark = pytest.mark.institutional
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User, UserRole
from app.models.notification import NotificationLog
from app.models.academic import ClassSection
from app.models.student import Student
from app.models.attendance import FaceEmbedding
from app.models.audit import AuditLog

TEST_DB_URL = "sqlite:///:memory:"
test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_test_db(monkeypatch):
    monkeypatch.setenv("FACE_RECOGNITION_ENGINE", "scrfd_arcface")
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    app.dependency_overrides.clear()


def test_admin_biometric_reset_updates_student_profile_and_notifies():
    db = TestingSessionLocal()
    try:
        # Create Super Admin
        admin = User(
            username="superadmin_test",
            hashed_password=get_password_hash("AdminPass123!"),
            role=UserRole.ADMIN,
            is_active=True
        )
        db.add(admin)

        # Create Class Section
        cs = ClassSection(
            id=10,
            name="III CSE A",
            academic_year="2026-2027",
            grade_level="Year 3"
        )
        db.add(cs)

        # Create Student User & Record
        stu_user = User(
            id=101,
            username="721025149999",
            hashed_password=get_password_hash("StudentPass123!"),
            role=UserRole.STUDENT,
            is_active=True
        )
        db.add(stu_user)

        student = Student(
            id=50,
            user_id=101,
            roll_number="721025149999",
            full_name="TEST STUDENT",
            class_id=10,
            is_active=True,
            semester="5",
            department="CSE"
        )
        db.add(student)

        # Seed 3 active FaceEmbeddings
        for i, step in enumerate(["FRONTAL", "LEFT_15", "RIGHT_15"]):
            emb = FaceEmbedding(
                student_id=50,
                embedding_json=json.dumps([0.1 * i] * 512),
                dimension=512,
                model_name="w600k_r50",
                detector_name="scrfd_500m"
            )
            db.add(emb)

        db.commit()

        admin_token = create_access_token(admin.id, role="ADMIN")
        student_token = create_access_token(stu_user.id, role="STUDENT")

        # 1. Verify initially Enrolled
        res_me_before = client.get(
            "/api/v1/student/me",
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert res_me_before.status_code == 200
        data_before = res_me_before.json()
        assert data_before["is_face_enrolled"] is True
        assert data_before["face_templates_count"] == 3
        assert data_before["biometric_status"] == "ENROLLED"

        # Verify Cache-Control headers
        assert "no-cache" in res_me_before.headers.get("cache-control", "").lower()

        # 2. Admin performs Biometric Reset
        with patch("app.api.admin_enrollment.clear_student_photos_dir", return_value=3):
            reset_res = client.post(
                f"/api/v1/admin/biometrics/{student.id}/reset",
                headers={"Authorization": f"Bearer {admin_token}"}
            )
        assert reset_res.status_code == 200
        reset_data = reset_res.json()
        assert "reset successfully" in reset_data["message"]
        assert reset_data["student_id"] == 50
        assert reset_data["deleted_templates"] == 3

        # 3. Verify in DB: FaceEmbeddings deleted
        db.expire_all()
        remaining_embs = db.query(FaceEmbedding).filter(FaceEmbedding.student_id == 50).count()
        assert remaining_embs == 0

        # 4. Verify in DB: AuditLog logged
        audit = db.query(AuditLog).filter(
            AuditLog.user_id == admin.id,
            AuditLog.action == "BIOMETRIC_RESET"
        ).first()
        assert audit is not None
        assert "TEST STUDENT" in audit.details

        # 5. Verify in DB: Student received in-app NotificationLog
        notif = db.query(NotificationLog).filter(
            NotificationLog.user_id == stu_user.id,
            NotificationLog.notification_type == "ACCOUNT"
        ).first()
        assert notif is not None
        assert notif.title == "Biometric Face Profile Reset"
        assert "revoked/reset" in notif.body
        payload = json.loads(notif.data_payload)
        assert payload.get("action") == "BIOMETRIC_RESET"

        # 6. Verify Student /me profile immediately reflects un-enrolled state
        res_me_after = client.get(
            "/api/v1/student/me",
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert res_me_after.status_code == 200
        data_after = res_me_after.json()
        assert data_after["is_face_enrolled"] is False
        assert data_after["face_templates_count"] == 0
        assert data_after["biometric_status"] == "ENROLLMENT_INCOMPLETE"

        # 7. Verify Student /enrollment-status reflects incomplete state
        res_status_after = client.get(
            "/api/v1/student/enrollment-status",
            headers={"Authorization": f"Bearer {student_token}"}
        )
        assert res_status_after.status_code == 200
        status_after = res_status_after.json()
        assert status_after["status"] == "ENROLLMENT_INCOMPLETE"
        assert status_after["templates_count"] == 0
        assert status_after["is_face_enrolled"] is False
        assert status_after["next_step"] == "FRONTAL"

    finally:
        db.close()

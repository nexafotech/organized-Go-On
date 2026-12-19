import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.avatars import (
    AVATAR_CATALOG,
    FACULTY_AVATAR_CATALOG,
    resolve_avatar,
    resolve_faculty_avatar,
    is_valid_avatar,
    is_valid_faculty_avatar,
    VALID_AVATAR_IDS,
    VALID_FACULTY_AVATAR_IDS,
)
from app.core.database import SessionLocal
from app.models.student import Student
from app.models.user import User, UserRole
from app.core.security import create_access_token
import os

client = TestClient(app)

def test_avatar_catalog_integrity():
    assert len(AVATAR_CATALOG) == 16
    masculine = [a for a in AVATAR_CATALOG if a["category"] == "masculine"]
    feminine = [a for a in AVATAR_CATALOG if a["category"] == "feminine"]
    neutral = [a for a in AVATAR_CATALOG if a.get("is_neutral", False)]

    assert len(masculine) == 8
    assert len(feminine) == 8
    assert len(neutral) == 6

    for a in AVATAR_CATALOG:
        assert a["id"] in VALID_AVATAR_IDS
        assert a["asset"].endswith(".png")
        assert a["url"].startswith("/static/avatars/")
        assert len(a["tags"]) >= 2

def test_deterministic_avatar_assignment():
    # Same identifier always resolves to the exact same avatar
    av1 = resolve_avatar(None, "721025149001")
    av2 = resolve_avatar(None, "721025149001")
    assert av1 == av2

    # Different identifiers resolve to distinct avatars
    av_a = resolve_avatar(None, "721025149001")
    av_b = resolve_avatar(None, "721025149002")
    assert av_a != av_b

    # Explicit avatar overrides deterministic calculation
    assert resolve_avatar("avatar_f4", "721025149001") == "avatar_f4"

    # Invalid avatar falls back deterministically
    assert resolve_avatar("fake_avatar_id", "721025149001") == av_a

def test_student_avatar_api_endpoints():
    db = SessionLocal()
    try:
        student = db.query(Student).filter(Student.roll_number == "721025149001").first()
        if not student:
            pytest.skip("Student 721025149001 not found in test db")

        token = create_access_token(subject=student.user_id, role="student")
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Fetch avatar catalog
        res = client.get("/api/v1/student/avatars", headers=headers)
        assert res.status_code == 200
        avatars = res.json()
        assert len(avatars) == 16

        # 2. Filter by category
        res_m = client.get("/api/v1/student/avatars?category=masculine", headers=headers)
        assert res_m.status_code == 200
        assert len(res_m.json()) == 8

        res_f = client.get("/api/v1/student/avatars?category=feminine", headers=headers)
        assert res_f.status_code == 200
        assert len(res_f.json()) == 8

        res_n = client.get("/api/v1/student/avatars?category=neutral", headers=headers)
        assert res_n.status_code == 200
        assert len(res_n.json()) == 6

        # 3. Check /student/me returns resolved avatar
        res_me = client.get("/api/v1/student/me", headers=headers)
        assert res_me.status_code == 200
        assert "avatar_id" in res_me.json()
        assert res_me.json()["avatar_id"] is not None

        # 4. Reject invalid avatar update
        res_bad = client.put("/api/v1/student/avatar", json={"avatar_id": "invalid_avatar_xyz"}, headers=headers)
        assert res_bad.status_code == 400

        # 5. Successfully update avatar
        res_update = client.put("/api/v1/student/avatar", json={"avatar_id": "avatar_f3"}, headers=headers)
        assert res_update.status_code == 200
        assert res_update.json()["success"] is True
        assert res_update.json()["avatar_id"] == "avatar_f3"

        # 6. Verify persistence in /student/me and /student/profile
        res_me2 = client.get("/api/v1/student/me", headers=headers)
        assert res_me2.json()["avatar_id"] == "avatar_f3"

        res_prof = client.get("/api/v1/student/profile", headers=headers)
        assert res_prof.json()["avatar_id"] == "avatar_f3"

        # 7. Update via /student/profile
        res_patch = client.patch("/api/v1/student/profile", json={"avatar_id": "avatar_m1"}, headers=headers)
        assert res_patch.status_code == 200
        assert res_patch.json()["avatar_id"] == "avatar_m1"

        # 8. Unchanged avatar fast-path test
        res_unchanged = client.put("/api/v1/student/avatar", json={"avatar_id": "avatar_m1"}, headers=headers)
        assert res_unchanged.status_code == 200
        assert res_unchanged.json()["success"] is True
        assert res_unchanged.json()["message"] == "Avatar unchanged"

        # Restore original or deterministic state
        client.put("/api/v1/student/avatar", json={"avatar_id": "avatar_m1"}, headers=headers)

    finally:
        db.close()


def test_faculty_avatar_catalog_integrity():
    assert len(FACULTY_AVATAR_CATALOG) == 15
    masculine = [a for a in FACULTY_AVATAR_CATALOG if a["category"] == "masculine"]
    feminine = [a for a in FACULTY_AVATAR_CATALOG if a["category"] == "feminine"]

    assert len(masculine) == 7
    assert len(feminine) == 8

    static_dir = os.path.join(os.path.dirname(__file__), "..", "app", "static", "avatars", "faculty")

    for a in FACULTY_AVATAR_CATALOG:
        assert a["id"] in VALID_FACULTY_AVATAR_IDS
        assert a["id"] in VALID_AVATAR_IDS
        assert is_valid_faculty_avatar(a["id"]) is True
        assert a["asset"].endswith(".png")
        assert a["url"].startswith("/static/avatars/faculty/")
        assert len(a["tags"]) >= 2

        # Check physical file existence on disk
        file_path = os.path.join(static_dir, a["asset"])
        assert os.path.isfile(file_path), f"Missing faculty avatar file: {file_path}"


def test_faculty_avatar_endpoints():
    db = SessionLocal()
    try:
        user = (
            db.query(User)
            .filter(User.role == UserRole.FACULTY, User.is_active == True, User.is_deleted == False)
            .first()
        )
        if not user:
            pytest.skip("Active faculty user not found in test db")

        token = create_access_token(subject=user.id, role="faculty")
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Fetch faculty profile
        res = client.get("/api/v1/faculty/profile", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["success"] is True
        assert "avatar_id" in data
        assert data["avatar_id"].startswith("faculty_")

        # 2. Reject invalid avatar
        res_bad = client.patch("/api/v1/faculty/avatar", json={"avatar_id": "completely_invalid_avatar"}, headers=headers)
        assert res_bad.status_code == 400

        # 3. Update to faculty_female_08
        res_up = client.patch("/api/v1/faculty/avatar", json={"avatar_id": "faculty_female_08"}, headers=headers)
        assert res_up.status_code == 200
        assert res_up.json()["avatar_id"] == "faculty_female_08"

        # 4. Verify persistence in profile
        res_p2 = client.get("/api/v1/faculty/profile", headers=headers)
        assert res_p2.status_code == 200
        assert res_p2.json()["avatar_id"] == "faculty_female_08"

        # 5. Fast-path unchanged avatar
        res_same = client.patch("/api/v1/faculty/avatar", json={"avatar_id": "faculty_female_08"}, headers=headers)
        assert res_same.status_code == 200
        assert res_same.json()["message"] == "Avatar unchanged"

        # 6. Update to faculty_male_01
        res_m1 = client.patch("/api/v1/faculty/avatar", json={"avatar_id": "faculty_male_01"}, headers=headers)
        assert res_m1.status_code == 200
        assert res_m1.json()["avatar_id"] == "faculty_male_01"

    finally:
        db.close()


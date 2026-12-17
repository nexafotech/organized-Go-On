import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.database import SessionLocal
from app.core.security import verify_password, get_password_hash, create_access_token
from app.models.user import User, UserRole, Faculty
from scripts.seed_official_admin_roles import seed_official

client = TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_seed_script_preserves_existing_credentials(db: Session):
    """
    Verify that running the official seed script NEVER overwrites or resets
    the password of existing accounts (Principal, HOD, Super Admin).
    """
    # 1. Inspect existing hashes
    prin = db.query(User).filter(User.username == "principal").first()
    assert prin is not None
    prin_hash_before = prin.hashed_password

    mathu = db.query(User).filter(User.username == "mathu").first()
    assert mathu is not None
    mathu_hash_before = mathu.hashed_password

    admin = db.query(User).filter(User.username == "admin").first()
    assert admin is not None
    admin_hash_before = admin.hashed_password

    # 2. Run seed script
    seed_official()

    # 3. Verify hashes are exactly preserved
    db.refresh(prin)
    db.refresh(mathu)
    db.refresh(admin)

    assert prin.hashed_password == prin_hash_before, "Principal password hash was modified by seed script!"
    assert mathu.hashed_password == mathu_hash_before, "HOD password hash was modified by seed script!"
    assert admin.hashed_password == admin_hash_before, "Admin password hash was modified by seed script!"

    # 4. Verify password authentication succeeds with existing passwords
    assert verify_password("12345678", prin.hashed_password)
    assert verify_password("12345678", mathu.hashed_password)
    assert verify_password("AdminPass123!", admin.hashed_password)


def test_principal_profile_update_preserves_password(db: Session):
    """
    Verify that updating Principal profile (full_name, email, phone, avatar)
    leaves the password hash completely untouched.
    """
    prin = db.query(User).filter(User.username == "principal").first()
    assert prin is not None
    old_hash = prin.hashed_password

    # Generate token safely
    token = create_access_token(subject=prin.id, role=prin.role.value)
    prin.session_token = token
    db.commit()

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "full_name": "Dr. K. S. Ramanathan",
        "email": "principal@college.edu",
        "phone": "+91 9876543201",
        "avatar_id": "faculty_male_01"
    }

    res = client.put("/api/v1/principal/profile", json=payload, headers=headers)
    assert res.status_code == 200, f"Update failed: {res.text}"

    db.refresh(prin)
    assert prin.hashed_password == old_hash, "Principal password hash changed during profile update!"
    assert verify_password("12345678", prin.hashed_password)


def test_hod_profile_update_preserves_password(db: Session):
    """
    Verify that updating HOD profile (full_name, email, phone, avatar)
    leaves the password hash completely untouched.
    """
    mathu = db.query(User).filter(User.username == "mathu").first()
    assert mathu is not None
    old_hash = mathu.hashed_password

    # Generate token safely
    token = create_access_token(subject=mathu.id, role=mathu.role.value)
    mathu.session_token = token
    db.commit()

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "full_name": "Dr. Mathu M",
        "email": mathu.email or "mathu@college.edu",
        "phone": "+91 9876543202",
        "avatar_id": "faculty_male_02"
    }

    res = client.put("/api/v1/hod/profile", json=payload, headers=headers)
    assert res.status_code == 200, f"Update failed: {res.text}"

    db.refresh(mathu)
    assert mathu.hashed_password == old_hash, "HOD password hash changed during profile update!"
    assert verify_password("12345678", mathu.hashed_password)


def test_admin_faculty_update_preserves_executive_passwords(db: Session):
    """
    Verify that Super Admin updating faculty records:
    1. Rejects silent password resets for HOD and Principal accounts.
    2. Completely ignores empty or blank password fields.
    """
    admin = db.query(User).filter(User.username == "admin").first()
    token = create_access_token(subject=admin.id, role=admin.role.value)
    admin.session_token = token
    db.commit()
    headers = {"Authorization": f"Bearer {token}"}

    # Find faculty record for Principal
    prin_user = db.query(User).filter(User.username == "principal").first()
    prin_fac = db.query(Faculty).filter(Faculty.user_id == prin_user.id).first()
    assert prin_fac is not None
    old_prin_hash = prin_user.hashed_password

    # Try updating faculty details with a new_password attempted
    payload = {
        "full_name": prin_fac.full_name,
        "department": prin_fac.department,
        "phone": prin_fac.phone,
        "new_password": "ShouldNotBeApplied123!"
    }
    res = client.put(f"/api/v1/admin/faculty/{prin_fac.id}", json=payload, headers=headers)
    assert res.status_code == 200

    db.refresh(prin_user)
    assert prin_user.hashed_password == old_prin_hash, "Principal password was modified via generic faculty update!"
    assert verify_password("12345678", prin_user.hashed_prin_hash if hasattr(prin_user, 'hashed_prin_hash') else prin_user.hashed_password)

    # Find faculty record for HOD mathu
    mathu_user = db.query(User).filter(User.username == "mathu").first()
    mathu_fac = db.query(Faculty).filter(Faculty.user_id == mathu_user.id).first()
    assert mathu_fac is not None
    old_mathu_hash = mathu_user.hashed_password

    payload_hod = {
        "full_name": mathu_fac.full_name,
        "department": mathu_fac.department,
        "phone": mathu_fac.phone,
        "new_password": "   "  # Blank password field
    }
    res2 = client.put(f"/api/v1/admin/faculty/{mathu_fac.id}", json=payload_hod, headers=headers)
    assert res2.status_code == 200

    db.refresh(mathu_user)
    assert mathu_user.hashed_password == old_mathu_hash, "HOD password was modified via blank faculty update!"
    assert verify_password("12345678", mathu_user.hashed_password)


def test_no_plaintext_passwords_in_database(db: Session):
    """
    Verify that HOD, Principal, and Admin user passwords in the database
    are securely hashed with bcrypt and not stored as plaintext.
    """
    official_users = db.query(User).filter(User.username.in_(["principal", "mathu", "admin", "hod_cse"])).all()
    assert len(official_users) >= 3
    for u in official_users:
        assert u.hashed_password.startswith(("$2a$", "$2b$", "$2y$")), \
            f"User {u.username} has non-bcrypt or plaintext password hash: {u.hashed_password[:10]}"
        # Ensure password is not stored plaintext
        assert u.hashed_password != "12345678"
        assert u.hashed_password != "AdminPass123!"
        assert u.hashed_password != "PrincipalPass123!"
        assert u.hashed_password != "HodPass123!"

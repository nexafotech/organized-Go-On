from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import verify_password, create_access_token, get_password_hash
from app.core.datetime_utils import normalize_utc_datetime
from app.core.config import settings
from app.core.rate_limiter import enforce_rate_limit, get_client_ip
from app.core.totp import (
    generate_totp_secret,
    get_totp_uri,
    verify_totp_code,
    generate_recovery_codes,
    serialize_hashed_recovery_codes,
    verify_and_consume_recovery_code,
)
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection
from app.models.policy import SystemSetting
from app.models.audit import AuditLog
from app.schemas.auth import (
    LoginRequest, Token, UserOut, ChangePasswordRequest,
    ValidateIdentifierRequest, ValidateIdentifierResponse,
    MfaStatusResponse, MfaSetupResponse, MfaVerifyRequest, MfaDisableRequest
)
from app.schemas.student_auth import StudentLoginRequest, StudentToken
from app.api.deps import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Helpers
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def _get_setting(db: Session, key: str, default: str) -> str:
    s = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    return s.value if s else default


def _handle_failed_login(user: User, db: Session, max_attempts: int, lock_minutes: int):
    """Increment failed attempts and lock if threshold reached."""
    user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
    if max_attempts > 0 and user.failed_login_attempts >= max_attempts:
        user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=lock_minutes)
    db.commit()


def _reset_failed_login(user: User, db: Session):
    """Reset failed attempts and lock on successful login."""
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()


def _log_security_audit(
    db: Session,
    user_id: Optional[int],
    action: str,
    target: Optional[str] = None,
    details: Optional[str] = None,
    ip_address: Optional[str] = None
):
    """Safely records security events into the audit trail."""
    try:
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            target=target,
            details=details,
            ip_address=ip_address,
            timestamp=datetime.now(timezone.utc)
        )
        db.add(log_entry)
        db.commit()
    except Exception:
        db.rollback()


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Faculty / Admin Login
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/login", response_model=Token)
def login(
    login_data: LoginRequest,
    response: Response,
    request: Request,
    db: Session = Depends(get_db)
):
    """Unified login for ADMIN, FACULTY, and STUDENT roles with rate limiting and hardened RBAC."""
    client_ip = get_client_ip(request)
    identifier = (login_data.username_or_email or login_data.identifier or "").strip()

    # Rate limiting: maximum 10 login requests per minute per IP to thwart automated brute-force attacks
    enforce_rate_limit(request, "auth_login", max_requests=10, window_seconds=60, identifier=identifier)

    max_attempts = int(_get_setting(db, "auth.max_failed_attempts", "5"))
    lock_minutes = int(_get_setting(db, "auth.lock_duration_minutes", "30"))
    faculty_login_method = _get_setting(db, "auth.faculty_login_method", "USERNAME")

    # Resolve user based on configured login method
    user = None

    if faculty_login_method == "EMAIL":
        user = db.query(User).filter(
            func.lower(User.email) == identifier.lower(),
            User.role.in_([UserRole.ADMIN, UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL])
        ).first()
    elif faculty_login_method == "FACULTY_ID":
        faculty = db.query(Faculty).filter(func.lower(Faculty.employee_id) == identifier.lower()).first()
        if faculty:
            user = db.query(User).filter(
                User.id == faculty.user_id,
                User.role.in_([UserRole.ADMIN, UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL])
            ).first()
    else:  # USERNAME (default)
        user = db.query(User).filter(
            (func.lower(User.username) == identifier.lower()) | (func.lower(User.email) == identifier.lower()),
            User.role.in_([UserRole.ADMIN, UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL])
        ).first()
        if not user:
            faculty = db.query(Faculty).filter(func.lower(Faculty.employee_id) == identifier.lower()).first()
            if faculty:
                user = db.query(User).filter(
                    User.id == faculty.user_id,
                    User.role.in_([UserRole.ADMIN, UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL])
                ).first()

    # If not found among Admin/Faculty, check Student accounts for unified login
    if not user:
        student_login_method = _get_setting(db, "auth.student_login_method", "REGISTER_NUMBER")
        if student_login_method == "EMAIL":
            user = db.query(User).filter(
                func.lower(User.email) == identifier.lower(),
                User.role == UserRole.STUDENT
            ).first()
        elif student_login_method == "USERNAME":
            user = db.query(User).filter(
                func.lower(User.username) == identifier.lower(),
                User.role == UserRole.STUDENT
            ).first()
        else:  # REGISTER_NUMBER (default)
            user = db.query(User).filter(
                func.lower(User.login_identifier) == identifier.lower(),
                User.role == UserRole.STUDENT
            ).first()

        # Resilient fallback across all student identifiers
        if not user:
            user = db.query(User).outerjoin(Student, Student.user_id == User.id).filter(
                User.role == UserRole.STUDENT,
                or_(
                    func.lower(User.login_identifier) == identifier.lower(),
                    func.lower(User.username) == identifier.lower(),
                    func.lower(User.email) == identifier.lower(),
                    func.lower(Student.roll_number) == identifier.lower()
                )
            ).first()

        # Numeric Student ID fallback
        if not user and identifier.isdigit():
            user = db.query(User).join(Student, Student.user_id == User.id).filter(
                User.role == UserRole.STUDENT,
                Student.id == int(identifier)
            ).first()

    if not user:
        _log_security_audit(db, None, "LOGIN_FAILED", identifier, "User not found", client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if getattr(user, 'is_deleted', False) or not user.is_active:
        _log_security_audit(db, user.id, "LOGIN_FAILED", user.username, "Account disabled or removed", client_ip)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled or has been removed. Contact system administrator.",
        )

    # 1. Enforce account lockout BEFORE verifying password
    locked_until = normalize_utc_datetime(user.locked_until)
    if locked_until and locked_until > datetime.now(timezone.utc):
        _log_security_audit(db, user.id, "LOGIN_BLOCKED_LOCKED", user.username, "Attempted login on locked account", client_ip)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is temporarily locked due to multiple failed login attempts. Please try again later.",
        )

    # 2. Securely verify password using bcrypt hash
    valid_password = verify_password(login_data.password, user.hashed_password)

    if not valid_password and user.role == UserRole.STUDENT:
        for variant in [login_data.password.lower(), login_data.password.capitalize()]:
            if variant != login_data.password and verify_password(variant, user.hashed_password):
                valid_password = True
                break

    if not valid_password:
        _handle_failed_login(user, db, max_attempts, lock_minutes)
        new_locked = normalize_utc_datetime(user.locked_until)
        if new_locked and new_locked > datetime.now(timezone.utc):
            _log_security_audit(db, user.id, "ACCOUNT_LOCKED", user.username, f"Account locked after {user.failed_login_attempts} failed attempts", client_ip)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is temporarily locked due to multiple failed login attempts. Please try again later.",
            )
        _log_security_audit(db, user.id, "LOGIN_FAILED", user.username, f"Incorrect password attempt ({user.failed_login_attempts}/{max_attempts})", client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # If student, verify profile is linked and active
    if user.role == UserRole.STUDENT:
        student = db.query(Student).filter(Student.user_id == user.id).first()
        if not student:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student profile not linked to this account.",
            )
        if not student.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled. Contact administrator.",
            )

    # Credentials valid: reset failed attempts
    _reset_failed_login(user, db)

    # 3. Check MFA (Multi-Factor Authentication) if enabled
    if getattr(user, 'mfa_enabled', False) and user.totp_secret:
        if not login_data.mfa_code:
            challenge_token = create_access_token(
                subject=f"mfa_challenge:{user.id}",
                role=user.role.value,
                expires_delta=timedelta(minutes=5)
            )
            return Token(
                access_token=challenge_token,
                token_type="bearer",
                force_password_change=False,
                role=user.role.value,
                mfa_required=True
            )
        # Validate MFA code
        totp_ok = verify_totp_code(user.totp_secret, login_data.mfa_code)
        if not totp_ok:
            rec_ok, updated_codes = verify_and_consume_recovery_code(user.mfa_recovery_codes, login_data.mfa_code)
            if rec_ok:
                user.mfa_recovery_codes = updated_codes
                db.commit()
                totp_ok = True
        if not totp_ok:
            _log_security_audit(db, user.id, "MFA_FAILED", user.username, "Invalid MFA 2FA code entered during login", client_ip)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid two-factor authentication code.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        _log_security_audit(db, user.id, "MFA_VERIFIED", user.username, "Successful 2FA verification", client_ip)

    session_days = int(_get_setting(db, "auth.session_days", "7"))
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        expires_delta=timedelta(days=session_days)
    )

    user.session_token = access_token
    db.commit()

    # Log successful authentication
    action_name = "ADMIN_LOGIN_SUCCESS" if user.role == UserRole.ADMIN else "LOGIN_SUCCESS"
    _log_security_audit(db, user.id, action_name, user.username, f"Authenticated as {user.role.value}", client_ip)

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=access_token,
        max_age=session_days * 86400,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/"
    )
    response.set_cookie(
        key="am_token",
        value=access_token,
        max_age=session_days * 86400,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/"
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        force_password_change=user.force_password_change or False,
        role=user.role.value,
        mfa_required=False,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Live Identifier Validation (pre-submit UX assistance)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/validate-identifier", response_model=ValidateIdentifierResponse)
def validate_identifier(
    data: ValidateIdentifierRequest,
    db: Session = Depends(get_db)
):
    """
    Live validation of login identifiers before submitting credentials.
    Returns whether the identifier belongs to a valid account of the specified role.
    Role-aware: Students/non-faculty accounts will NOT be accepted as FACULTY.
    No sensitive data, passwords, or tokens are exposed.
    """
    clean_id = data.identifier.strip()
    if not clean_id:
        return ValidateIdentifierResponse(
            valid=False,
            role=data.role,
            message="Identifier cannot be empty"
        )

    target_role = data.role.upper()
    if target_role == "FACULTY":
        user = db.query(User).outerjoin(Faculty, Faculty.user_id == User.id).filter(
            User.role.in_([UserRole.FACULTY, UserRole.ADMIN, UserRole.HOD, UserRole.PRINCIPAL]),
            User.is_active == True,
            or_(
                func.lower(User.username) == clean_id.lower(),
                func.lower(User.email) == clean_id.lower(),
                func.lower(Faculty.employee_id) == clean_id.lower()
            )
        ).first()

        if user:
            role_label = (
                "Administrator" if user.role == UserRole.ADMIN
                else ("Principal" if user.role == UserRole.PRINCIPAL
                else ("Head of Department (HOD)" if user.role == UserRole.HOD
                else "Faculty"))
            )
            return ValidateIdentifierResponse(
                valid=True,
                role=user.role.value,
                message=f"{role_label} account recognized"
            )
        else:
            return ValidateIdentifierResponse(
                valid=False,
                role="FACULTY",
                message="Invalid faculty or staff username"
            )
    elif target_role == "STUDENT":
        user = db.query(User).outerjoin(Student, Student.user_id == User.id).filter(
            User.role == UserRole.STUDENT,
            User.is_active == True,
            or_(
                func.lower(User.username) == clean_id.lower(),
                func.lower(User.email) == clean_id.lower(),
                func.lower(User.login_identifier) == clean_id.lower(),
                func.lower(Student.roll_number) == clean_id.lower()
            )
        ).first()

        if user:
            return ValidateIdentifierResponse(
                valid=True,
                role="STUDENT",
                message="Student account recognized"
            )
        else:
            return ValidateIdentifierResponse(
                valid=False,
                role="STUDENT",
                message="Invalid student identifier"
            )

    return ValidateIdentifierResponse(
        valid=False,
        role=data.role,
        message="Unsupported role for validation"
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Student Login
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/student/login", response_model=StudentToken)
def login_student(
    login_data: StudentLoginRequest,
    response: Response,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Dedicated Student Login Endpoint.
    Uses the configured student login identifier method (REGISTER_NUMBER, USERNAME, EMAIL).
    Enforces lockout order of operations, bcrypt verification, and audit logging.
    """
    client_ip = get_client_ip(request)
    clean_id = login_data.identifier.strip()
    
    # Rate limit: max 10 requests per minute per IP/identifier
    enforce_rate_limit(request, "auth_student_login", max_requests=10, window_seconds=60, identifier=clean_id)

    max_attempts = int(_get_setting(db, "auth.max_failed_attempts", "5"))
    lock_minutes = int(_get_setting(db, "auth.lock_duration_minutes", "30"))
    student_login_method = _get_setting(db, "auth.student_login_method", "REGISTER_NUMBER")

    user = None
    if student_login_method == "EMAIL":
        user = db.query(User).filter(
            func.lower(User.email) == clean_id.lower(),
            User.role == UserRole.STUDENT
        ).first()
    elif student_login_method == "USERNAME":
        user = db.query(User).filter(
            func.lower(User.username) == clean_id.lower(),
            User.role == UserRole.STUDENT
        ).first()
    else:  # REGISTER_NUMBER (default)
        user = db.query(User).filter(
            func.lower(User.login_identifier) == clean_id.lower(),
            User.role == UserRole.STUDENT
        ).first()

    # 2. Resilient fallback across all student identifiers (login_identifier, username, email, roll_number)
    if not user:
        user = db.query(User).outerjoin(Student, Student.user_id == User.id).filter(
            User.role == UserRole.STUDENT,
            or_(
                func.lower(User.login_identifier) == clean_id.lower(),
                func.lower(User.username) == clean_id.lower(),
                func.lower(User.email) == clean_id.lower(),
                func.lower(Student.roll_number) == clean_id.lower()
            )
        ).first()

    # 3. Numeric Student ID fallback
    if not user and clean_id.isdigit():
        user = db.query(User).join(Student, Student.user_id == User.id).filter(
            User.role == UserRole.STUDENT,
            Student.id == int(clean_id)
        ).first()

    if not user:
        _log_security_audit(db, None, "LOGIN_FAILED", clean_id, "Student user not found", client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active or getattr(user, 'is_deleted', False):
        _log_security_audit(db, user.id, "LOGIN_FAILED", user.username, "Student account disabled or deleted", client_ip)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Contact administrator.",
        )

    # 1. Enforce account lockout BEFORE verifying password
    locked_until = normalize_utc_datetime(user.locked_until)
    if locked_until and locked_until > datetime.now(timezone.utc):
        _log_security_audit(db, user.id, "LOGIN_BLOCKED_LOCKED", user.username, "Student login attempt on locked account", client_ip)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is temporarily locked due to multiple failed login attempts. Please try again later.",
        )

    # 2. Securely verify password
    valid_password = verify_password(login_data.password, user.hashed_password)
    if not valid_password and user.role == UserRole.STUDENT:
        for variant in [login_data.password.lower(), login_data.password.capitalize()]:
            if variant != login_data.password and verify_password(variant, user.hashed_password):
                valid_password = True
                break

    if not valid_password:
        _handle_failed_login(user, db, max_attempts, lock_minutes)
        new_locked = normalize_utc_datetime(user.locked_until)
        if new_locked and new_locked > datetime.now(timezone.utc):
            _log_security_audit(db, user.id, "ACCOUNT_LOCKED", user.username, f"Student account locked after {user.failed_login_attempts} failed attempts", client_ip)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is temporarily locked due to multiple failed login attempts. Please try again later.",
            )
        _log_security_audit(db, user.id, "LOGIN_FAILED", user.username, f"Student incorrect password attempt ({user.failed_login_attempts}/{max_attempts})", client_ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get student profile
    student = db.query(Student).filter(Student.user_id == user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not linked to this account.",
        )
    if not student.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Contact administrator.",
        )

    _reset_failed_login(user, db)

    session_days = int(_get_setting(db, "auth.session_days", "7"))
    access_token = create_access_token(
        subject=user.id,
        role=user.role.value,
        expires_delta=timedelta(days=session_days)
    )

    user.session_token = access_token
    db.commit()

    _log_security_audit(db, user.id, "STUDENT_LOGIN_SUCCESS", user.username, f"Student {student.roll_number} logged in", client_ip)

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=access_token,
        max_age=session_days * 86400,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/"
    )
    response.set_cookie(
        key="am_token",
        value=access_token,
        max_age=session_days * 86400,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/"
    )

    return StudentToken(
        access_token=access_token,
        token_type="bearer",
        student_id=student.id,
        full_name=student.full_name,
        register_number=student.roll_number,
        force_password_change=user.force_password_change or False,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Student Logout
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/student/logout")
def student_logout(
    response: Response,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user.session_token = "REVOKED"
    db.commit()
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    response.delete_cookie(key="am_token", path="/")
    _log_security_audit(db, current_user.id, "LOGOUT", current_user.username, "Student logged out", get_client_ip(request))
    return {"message": "Successfully logged out"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# /auth/me ─ works for all roles
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/me", response_model=UserOut)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    faculty_profile_id = None
    full_name = current_user.username
    is_class_advisor = False
    advised_class_id = None
    advised_class_name = None
    department = None
    employee_id = None
    avatar_id = current_user.avatar_id
    phone = None

    if current_user.role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL] and current_user.faculty_profile:
        faculty_profile_id = current_user.faculty_profile.id
        full_name = current_user.faculty_profile.full_name
        department = current_user.faculty_profile.department
        employee_id = current_user.faculty_profile.employee_id
        phone = current_user.faculty_profile.phone
        if current_user.faculty_profile.avatar_id:
            avatar_id = current_user.faculty_profile.avatar_id
        cs = db.query(ClassSection).filter(ClassSection.class_advisor_id == faculty_profile_id).first()
        if cs:
            is_class_advisor = True
            advised_class_id = cs.id
            advised_class_name = cs.name
    elif current_user.role == UserRole.ADMIN:
        full_name = "Administrator"
    elif current_user.role == UserRole.STUDENT and current_user.student_profile:
        full_name = current_user.student_profile.full_name
        phone = current_user.student_profile.phone
        if current_user.student_profile.avatar_id:
            avatar_id = current_user.student_profile.avatar_id

    institution = None
    if current_user.role == UserRole.PRINCIPAL:
        institution = current_user.faculty_profile.department if current_user.faculty_profile else "Main Campus"
    elif current_user.role in [UserRole.HOD, UserRole.FACULTY, UserRole.ADMIN, UserRole.STUDENT]:
        institution = "Main Campus"

    from app.core.avatars import resolve_faculty_avatar, resolve_avatar
    if current_user.role in [UserRole.FACULTY, UserRole.HOD, UserRole.PRINCIPAL]:
        avatar_id = resolve_faculty_avatar(avatar_id, current_user.username)
    elif current_user.role == UserRole.STUDENT:
        avatar_id = resolve_avatar(avatar_id, current_user.username)
    else:
        avatar_id = resolve_faculty_avatar(avatar_id, current_user.username)

    return UserOut(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email or "",
        role=current_user.role.value,
        is_active=current_user.is_active,
        faculty_profile_id=faculty_profile_id,
        full_name=full_name,
        department=department,
        institution=institution,
        employee_id=employee_id,
        avatar_id=avatar_id,
        phone=phone,
        is_class_advisor=is_class_advisor,
        advised_class_id=advised_class_id,
        advised_class_name=advised_class_name,
        force_password_change=current_user.force_password_change or False,
        mfa_enabled=getattr(current_user, 'mfa_enabled', False),
        created_at=current_user.created_at,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Logout (faculty/admin)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/logout")
def logout(
    response: Response,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user.session_token = "REVOKED"
    db.commit()
    response.delete_cookie(key=settings.COOKIE_NAME, path="/")
    response.delete_cookie(key="am_token", path="/")
    _log_security_audit(db, current_user.id, "LOGOUT", current_user.username, f"{current_user.role.value} logged out", get_client_ip(request))
    return {"message": "Successfully logged out"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Change Password (all authenticated roles)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    client_ip = get_client_ip(request)
    if not verify_password(data.current_password, current_user.hashed_password):
        _log_security_audit(db, current_user.id, "PASSWORD_CHANGE_FAILED", current_user.username, "Incorrect current password", client_ip)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )
    if len(data.new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 8 characters long."
        )
    if data.confirm_password is not None and data.confirm_password != data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password and confirmation do not match."
        )
    if data.current_password == data.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password cannot be the same as the current password."
        )

    now_utc = datetime.now(timezone.utc)
    current_user.hashed_password = get_password_hash(data.new_password)
    current_user.force_password_change = False
    # Revoke all pre-existing session tokens across devices, then rotate the caller's token seamlessly.
    current_user.password_changed_at = now_utc
    session_days = int(_get_setting(db, "auth.session_days", "7"))
    new_access_token = create_access_token(
        subject=current_user.id,
        role=current_user.role.value,
        expires_delta=timedelta(days=session_days),
        issued_at=now_utc + timedelta(microseconds=1),
    )
    current_user.session_token = new_access_token
    db.commit()

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=new_access_token,
        max_age=session_days * 86400,
        httponly=settings.COOKIE_HTTPONLY,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    response.set_cookie(
        key="am_token",
        value=new_access_token,
        max_age=session_days * 86400,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    _log_security_audit(db, current_user.id, "PASSWORD_CHANGE", current_user.username, "Password successfully updated; prior sessions revoked", client_ip)
    return {
        "message": "Password changed successfully.",
        "force_password_change": False,
        "access_token": new_access_token,
        "token_type": "bearer",
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Multi-Factor Authentication (MFA / TOTP) Endpoints
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

@router.get("/mfa/status", response_model=MfaStatusResponse)
def get_mfa_status(
    current_user: User = Depends(get_current_user)
):
    """Returns whether MFA is active on the current account."""
    return MfaStatusResponse(mfa_enabled=getattr(current_user, 'mfa_enabled', False))


@router.post("/mfa/setup", response_model=MfaSetupResponse)
def setup_mfa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Initiates TOTP MFA enrollment for the authenticated user.
    Generates a secure 160-bit secret, standard otpauth URL, and 8 single-use backup recovery codes.
    Does not activate MFA until verified via /mfa/enable.
    """
    secret = generate_totp_secret()
    otpauth_url = get_totp_uri(secret, current_user.username)
    recovery_codes = generate_recovery_codes(8)

    current_user.totp_secret = secret
    current_user.mfa_recovery_codes = serialize_hashed_recovery_codes(recovery_codes)
    db.commit()

    return MfaSetupResponse(
        totp_secret=secret,
        otpauth_url=otpauth_url,
        recovery_codes=recovery_codes
    )


@router.post("/mfa/enable")
def enable_mfa(
    payload: MfaVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Validates a 6-digit TOTP token generated by the authenticator app and activates MFA.
    """
    client_ip = get_client_ip(request)
    if not current_user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="MFA setup has not been initiated. Call /mfa/setup first."
        )

    if not verify_totp_code(current_user.totp_secret, payload.code):
        _log_security_audit(db, current_user.id, "MFA_ENABLE_FAILED", current_user.username, "Invalid verification code during MFA enablement", client_ip)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid authenticator code. Please check your authenticator app and try again."
        )

    current_user.mfa_enabled = True
    db.commit()
    _log_security_audit(db, current_user.id, "MFA_ENABLED", current_user.username, "MFA successfully activated for user", client_ip)
    return {"message": "Multi-factor authentication successfully enabled"}


@router.post("/mfa/disable")
def disable_mfa(
    payload: MfaDisableRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deactivates MFA for the current user. Requires re-verifying current password.
    """
    client_ip = get_client_ip(request)
    if not verify_password(payload.password, current_user.hashed_password):
        _log_security_audit(db, current_user.id, "MFA_DISABLE_FAILED", current_user.username, "Incorrect password when attempting to disable MFA", client_ip)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect."
        )

    current_user.mfa_enabled = False
    current_user.totp_secret = None
    current_user.mfa_recovery_codes = None
    db.commit()
    _log_security_audit(db, current_user.id, "MFA_DISABLED", current_user.username, "MFA deactivated by user", client_ip)
    return {"message": "Multi-factor authentication has been disabled"}

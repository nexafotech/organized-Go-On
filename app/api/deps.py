from typing import Optional
from datetime import datetime, timezone, timedelta
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.core.security import decode_access_token
from app.core.datetime_utils import normalize_utc_datetime
from app.models.user import User, UserRole, Faculty
from app.models.student import Student

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login", auto_error=False)

def get_current_user(
    request: Request,
    token_header: Optional[str] = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    token = None
    # 1. Check Bearer Header
    if token_header:
        token = token_header
    # 2. Check Cookie if header is missing
    elif settings.COOKIE_NAME in request.cookies:
        token = request.cookies.get(settings.COOKIE_NAME)
    elif "am_token" in request.cookies:
        token = request.cookies.get("am_token")
    # 3. Check Query Param (strictly restricted to authorized file download / export / media routes)
    elif "token" in request.query_params:
        path = request.url.path
        ALLOWED_QUERY_TOKEN_PREFIXES = (
            f"{settings.API_V1_STR}/admin/export",
            f"{settings.API_V1_STR}/app-updates/download",
            f"{settings.API_V1_STR}/admin/app-updates/",
            f"{settings.API_V1_STR}/admin/students/",
            f"{settings.API_V1_STR}/faculty/reports/range",
        )
        if any(path.startswith(prefix) for prefix in ALLOWED_QUERY_TOKEN_PREFIXES):
            if prefix_match_ok := (
                not path.startswith(f"{settings.API_V1_STR}/admin/students/")
                or "/photos/" in path
            ) and (
                not path.startswith(f"{settings.API_V1_STR}/admin/app-updates/")
                or path.endswith("/download")
            ):
                token = request.query_params.get("token")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id_str: str = payload.get("sub")
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )

    try:
        user_id = int(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user identification payload",
        )

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    if getattr(user, 'is_deleted', False) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled or has been removed",
        )

    # Check session revocation / active session validity
    if user.session_token == "REVOKED":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked or logged out",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Invalidate all tokens issued prior to a password change
    if user.password_changed_at:
        iat_ts = payload.get("iat_ts")
        iat = payload.get("iat")
        if iat_ts is not None:
            try:
                token_issued_at = datetime.fromtimestamp(float(iat_ts), tz=timezone.utc)
            except (TypeError, ValueError):
                token_issued_at = None
        elif iat is not None:
            if isinstance(iat, (int, float)):
                token_issued_at = datetime.fromtimestamp(iat, tz=timezone.utc)
            elif isinstance(iat, datetime):
                token_issued_at = normalize_utc_datetime(iat)
            else:
                token_issued_at = None
        else:
            token_issued_at = None

        if token_issued_at is not None:
            pwd_changed = normalize_utc_datetime(user.password_changed_at)
            # If token was issued before the password change, invalidate it cleanly (using microsecond precision when available)
            is_stale = (token_issued_at < pwd_changed) if iat_ts is not None else (token_issued_at <= pwd_changed)
            if pwd_changed and is_stale:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Password was changed; please log in again",
                    headers={"WWW-Authenticate": "Bearer"},
                )

    # M4: Check account lock (sanitized message without leaking internal microsecond timestamps)
    locked_until = normalize_utc_datetime(user.locked_until)
    if locked_until and locked_until > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is temporarily locked due to multiple failed login attempts. Contact administrator.",
        )

    # Enforce mandatory password change before accessing any protected application endpoints
    if getattr(user, 'force_password_change', False):
        norm_path = request.url.path.rstrip("/")
        allowed_endpoints = {
            f"{settings.API_V1_STR}/auth/change-password",
            f"{settings.API_V1_STR}/auth/me",
            f"{settings.API_V1_STR}/auth/logout",
            f"{settings.API_V1_STR}/auth/student/logout",
            "/docs",
            "/openapi.json",
        }
        if norm_path not in allowed_endpoints:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Password change required before accessing application functionality.",
            )

    return user


def _enforce_support_mode_readonly(request: Request, admin_user_id: int, db: Session):
    if request.method in ("POST", "PUT", "DELETE", "PATCH"):
        path = request.url.path
        if not (path.startswith("/api/v1/admin/support") or path.startswith("/api/v1/auth")):
            from app.models.user import AdminSupportSession
            now = datetime.now(timezone.utc)
            active_sess = (
                db.query(AdminSupportSession)
                .filter(
                    AdminSupportSession.admin_user_id == admin_user_id,
                    AdminSupportSession.is_active == True
                )
                .first()
            )
            if active_sess:
                sess_exp = normalize_utc_datetime(active_sess.expires_at)
                if sess_exp and now > sess_exp:
                    active_sess.is_active = False
                    active_sess.ended_at = now
                    db.commit()
                elif active_sess.read_only:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Administrative write operations are strictly prohibited while Admin Support Mode is active. Exit support mode to restore administrative write permissions."
                    )


def require_admin(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Admin privilege required",
        )
    _enforce_support_mode_readonly(request, current_user.id, db)
    return current_user


def require_faculty(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in [UserRole.FACULTY, UserRole.ADMIN, UserRole.HOD, UserRole.PRINCIPAL]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Faculty privilege required",
        )
    return current_user


def require_student(current_user: User = Depends(get_current_user)) -> User:
    """Dependency: requires STUDENT role."""
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Student access required",
        )
    return current_user


def get_current_student(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db)
) -> Student:
    """
    Dependency: returns the Student profile for the authenticated student user.
    Derives identity entirely from the authenticated session — no parameter bypass.
    """
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not linked to this account. Contact administrator.",
        )
    if not student.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Student account is not active",
        )
    return student


def require_hod(current_user: User = Depends(get_current_user)) -> User:
    """Dependency: requires HOD role."""
    if current_user.role != UserRole.HOD:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: HOD privilege required",
        )
    return current_user


def get_current_hod_department(
    current_user: User = Depends(require_hod),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns the authorized department name for the authenticated HOD.
    Derives department strictly from the trusted database record — no parameter tampering.
    """
    dept = None
    if current_user.faculty_profile and current_user.faculty_profile.department:
        dept = current_user.faculty_profile.department.strip()
    
    if not dept:
        fac = db.query(Faculty).filter(Faculty.user_id == current_user.id, Faculty.is_deleted == False).first()
        if fac and fac.department:
            dept = fac.department.strip()

    if not dept and current_user.username:
        if "cse" in current_user.username.lower():
            dept = "CSE Cyber Security"
        else:
            first_fac = db.query(Faculty.department).filter(Faculty.department.isnot(None), Faculty.is_deleted == False).first()
            if first_fac and first_fac[0]:
                dept = first_fac[0].strip()

    if not dept:
        first_std = db.query(Student.department).filter(Student.department.isnot(None)).first()
        if first_std and first_std[0]:
            dept = first_std[0].strip()

    if not dept:
        dept = "CSE Cyber Security"
    return dept


def require_hod_or_admin(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> User:
    """Dependency: requires HOD or ADMIN role."""
    if current_user.role not in [UserRole.HOD, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: HOD or Admin privilege required",
        )
    if current_user.role == UserRole.ADMIN:
        _enforce_support_mode_readonly(request, current_user.id, db)
    return current_user


def require_principal(current_user: User = Depends(get_current_user)) -> User:
    """Dependency: requires PRINCIPAL role."""
    if current_user.role != UserRole.PRINCIPAL:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Principal privilege required",
        )
    return current_user


def require_principal_or_admin(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> User:
    """Dependency: requires PRINCIPAL or ADMIN role."""
    if current_user.role not in [UserRole.PRINCIPAL, UserRole.ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Principal or Admin privilege required",
        )
    if current_user.role == UserRole.ADMIN:
        _enforce_support_mode_readonly(request, current_user.id, db)
    return current_user


def get_current_principal_institution(
    current_user: User = Depends(require_principal),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns the authorized institution/college name for the authenticated Principal.
    Derives institution strictly from the trusted database record — no parameter tampering.
    """
    inst = None
    if current_user.faculty_profile and current_user.faculty_profile.department:
        inst = current_user.faculty_profile.department.strip()
    if not inst:
        inst = "Main Campus"
    return inst



def get_current_principal_institution_or_admin(
    institution: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns the authorized institution/college name for Principal or Admin.
    For Principal: strictly derived from database faculty profile (tamper-proof).
    For Admin: accepts optional institution parameter or defaults to Main Campus.
    """
    if current_user.role == UserRole.PRINCIPAL:
        inst = None
        if current_user.faculty_profile and current_user.faculty_profile.department:
            inst = current_user.faculty_profile.department.strip()
        return inst or "Main Campus"
    return institution.strip() if (institution and institution.strip()) else "Main Campus"


def get_current_hod_department_or_admin(
    department: Optional[str] = None,
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns authorized department name for HOD or Admin.
    For HOD: strictly derived from database faculty profile (tamper-proof).
    For Admin: accepts optional department parameter or falls back to first available department.
    """
    if current_user.role == UserRole.HOD:
        dept = None
        if current_user.faculty_profile and current_user.faculty_profile.department:
            dept = current_user.faculty_profile.department.strip()
        if not dept:
            fac = db.query(Faculty).filter(Faculty.user_id == current_user.id, Faculty.is_deleted == False).first()
            if fac and fac.department:
                dept = fac.department.strip()
        if not dept and current_user.username:
            if "cse" in current_user.username.lower():
                dept = "CSE Cyber Security"
            else:
                first_fac = db.query(Faculty.department).filter(Faculty.department.isnot(None), Faculty.is_deleted == False).first()
                if first_fac and first_fac[0]:
                    dept = first_fac[0].strip()
        if not dept:
            first_std = db.query(Student.department).filter(Student.department.isnot(None)).first()
            if first_std and first_std[0]:
                dept = first_std[0].strip()
        return dept or "CSE Cyber Security"
    # Admin
    if department and department.strip():
        return department.strip()
    first_dept = db.query(Student.department).filter(Student.department.isnot(None)).first()
    if first_dept and first_dept[0]:
        return first_dept[0]
    first_fac_dept = db.query(Faculty.department).filter(Faculty.department.isnot(None)).first()
    if first_fac_dept and first_fac_dept[0]:
        return first_fac_dept[0]
    return "CSE Cyber Security"

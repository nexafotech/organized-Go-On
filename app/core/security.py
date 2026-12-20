import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional, Union, Any
from app.core.config import settings

_DUMMY_PASSWORD_HASHES: dict[int, str] = {}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode('utf-8'),
            hashed_password.encode('utf-8')
        )
    except Exception:
        return False


def verify_dummy_password(plain_password: str) -> bool:
    """Run dummy bcrypt verification using the active gensalt cost to equalize login timing."""
    try:
        salt = bcrypt.gensalt()
        rounds = int(salt.split(b"$")[2])
        dummy_hash = _DUMMY_PASSWORD_HASHES.get(rounds)
        if dummy_hash is None:
            dummy_hash = bcrypt.hashpw(b"__goon_dummy_timing_equalization__", salt).decode("utf-8")
            _DUMMY_PASSWORD_HASHES[rounds] = dummy_hash
        return verify_password(plain_password, dummy_hash)
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    # Hash password using bcrypt
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def create_access_token(
    subject: Union[str, Any],
    role: str,
    expires_delta: Optional[timedelta] = None,
    issued_at: Optional[datetime] = None,
) -> str:
    now_utc = issued_at or datetime.now(timezone.utc)
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "role": role,
        "iat": now_utc,
        "iat_ts": now_utc.timestamp(),
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

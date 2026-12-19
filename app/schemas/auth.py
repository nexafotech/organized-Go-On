from pydantic import BaseModel, EmailStr, model_validator
from typing import Optional
from datetime import datetime

class LoginRequest(BaseModel):
    username_or_email: Optional[str] = None
    identifier: Optional[str] = None
    password: str
    mfa_code: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def populate_identifier(cls, data):
        if isinstance(data, dict):
            id_val = (
                data.get("username_or_email")
                or data.get("identifier")
                or data.get("username")
                or data.get("roll_number")
                or data.get("register_number")
            )
            if id_val:
                clean_id = str(id_val).strip()
                data["username_or_email"] = clean_id
                data["identifier"] = clean_id
        return data

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    force_password_change: bool = False
    role: Optional[str] = None
    mfa_required: bool = False

class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    faculty_profile_id: Optional[int] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    institution: Optional[str] = None
    employee_id: Optional[str] = None
    avatar_id: Optional[str] = None
    phone: Optional[str] = None
    is_class_advisor: bool = False
    advised_class_id: Optional[int] = None
    advised_class_name: Optional[str] = None
    force_password_change: bool = False
    mfa_enabled: bool = False
    created_at: Optional[datetime] = None

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str
    confirm_password: Optional[str] = None

class ValidateIdentifierRequest(BaseModel):
    identifier: str
    role: str = "FACULTY"

class ValidateIdentifierResponse(BaseModel):
    valid: bool
    role: str
    message: Optional[str] = None

class MfaStatusResponse(BaseModel):
    mfa_enabled: bool

class MfaSetupResponse(BaseModel):
    totp_secret: str
    otpauth_url: str
    recovery_codes: list[str]

class MfaVerifyRequest(BaseModel):
    code: str

class MfaDisableRequest(BaseModel):
    password: str

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from typing import List

class Settings:
    PROJECT_NAME: str = "Go-On Attendance System"
    VERSION: str = "2.2.21"
    API_V1_STR: str = "/api/v1"

    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development").lower()
    _DEFAULT_DEV_SECRET: str = "dev-secret-key-change-in-production-class-attendance-2026"
    SECRET_KEY: str = os.getenv("SECRET_KEY", _DEFAULT_DEV_SECRET)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days session

    # CORS Allowed Origins and Regex Patterns (separated by environment)
    CORS_ALLOWED_ORIGINS: List[str] = (
        [
            "https://go-on.nexafotech.com",
            "http://go-on.nexafotech.com",
        ]
        if ENVIRONMENT in ("production", "prod")
        else [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost",
            "http://127.0.0.1",
            "https://go-on.nexafotech.com",
            "http://go-on.nexafotech.com",
        ]
    )
    CORS_ORIGIN_REGEX: str = (
        r"^https:\/\/([a-zA-Z0-9-]+\.)*(catalystserverless\.in|catalystappsail\.in|catalystserverless\.com|catalystappsail\.com|nexafotech\.com)(:\d+)?$"
        if ENVIRONMENT in ("production", "prod")
        else (
            r"^https?:\/\/(localhost|127\.0\.0\.1|"
            r"([a-zA-Z0-9-]+\.)*(catalystserverless\.in|catalystappsail\.in|catalystserverless\.com|catalystappsail\.com|nexafotech\.com))"
            r"(:\d+)?$"
        )
    )

    def validate_production_configuration(self):
        """Halts startup in production if SECRET_KEY or DATABASE_URL are missing, default, weak, or ephemeral."""
        if self.ENVIRONMENT in ("production", "prod"):
            env_secret = os.getenv("SECRET_KEY", "").strip()
            if (
                not env_secret
                or self.SECRET_KEY == self._DEFAULT_DEV_SECRET
                or len(self.SECRET_KEY) < 32
            ):
                raise RuntimeError(
                    "FATAL CONFIGURATION ERROR: Production requires a strong SECRET_KEY environment variable (>= 32 chars). "
                    "Default or hardcoded development keys are disallowed."
                )
            env_db = os.getenv("DATABASE_URL", "").strip()
            if not env_db or "/tmp/" in env_db:
                raise RuntimeError(
                    "FATAL CONFIGURATION ERROR: Production requires a persistent DATABASE_URL environment variable "
                    "(ephemeral /tmp SQLite paths are disallowed)."
                )

    # Database
    @staticmethod
    def _resolve_default_db_url() -> str:
        if os.getenv("DATABASE_URL"):
            return os.getenv("DATABASE_URL")
        # In Zoho Catalyst AppSail (or Linux container filesystem)
        if os.environ.get("X_ZOHO_CATALYST_LISTEN_PORT") or (os.name != "nt"):
            return "sqlite:////tmp/attendance_system.db"
        return "sqlite:///./attendance_system.db"

    DATABASE_URL: str = os.getenv("DATABASE_URL", _resolve_default_db_url())

    # System Capacity Limits (5,000 students, 250 faculty)
    MAX_STUDENTS: int = int(os.getenv("MAX_STUDENTS", "5000"))
    MAX_FACULTY: int = int(os.getenv("MAX_FACULTY", "250"))

    # Cookie Configuration
    COOKIE_NAME: str = "attendance_session"
    COOKIE_SECURE: bool = (os.getenv("ENVIRONMENT", "development").lower() in ("production", "prod")) or (os.getenv("COOKIE_SECURE", "false").lower() in ("true", "1"))
    COOKIE_HTTPONLY: bool = True
    COOKIE_SAMESITE: str = "lax"

    # Canonical Student Face Dataset Configuration (Phase 7.8)
    STUDENT_FACE_DATASET_DIR: str = os.getenv("STUDENT_FACE_DATASET_DIR", "data/student_faces")

    @property
    def student_face_dataset_path(self) -> str:
        """Returns normalized absolute path to canonical student face dataset directory."""
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if os.path.isabs(self.STUDENT_FACE_DATASET_DIR):
            return os.path.normpath(self.STUDENT_FACE_DATASET_DIR)
        return os.path.normpath(os.path.join(base_dir, self.STUDENT_FACE_DATASET_DIR))

settings = Settings()
settings.validate_production_configuration()


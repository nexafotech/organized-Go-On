import base64
import logging
import os
import tempfile
from typing import Dict, Any, Optional, Tuple
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
try:
    from py_vapid import Vapid
except ImportError:
    Vapid = None

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SECRETS_DIR = os.path.join(BASE_DIR, "secrets")
DEFAULT_PRIVATE_KEY_PATH = os.path.join(SECRETS_DIR, "vapid_private_key.pem")
DEFAULT_PUBLIC_KEY_PATH = os.path.join(SECRETS_DIR, "vapid_public_key.txt")

_cached_public_key: Optional[str] = None
_cached_private_key_path: Optional[str] = None


def _is_production_env() -> bool:
    env = (os.getenv("ENVIRONMENT") or os.getenv("ENV") or "development").strip().lower()
    return env in ("production", "prod")


def _materialize_env_vapid_keys() -> Optional[Tuple[str, str]]:
    """Supports supplying VAPID keys directly via environment variables without committing files."""
    raw_priv = (os.getenv("VAPID_PRIVATE_KEY_PEM") or os.getenv("VAPID_PRIVATE_KEY") or "").strip()
    raw_pub = (os.getenv("VAPID_PUBLIC_KEY") or "").strip()
    if not raw_priv or not raw_pub:
        return None
    normalized_priv = raw_priv.replace("\\n", "\n")
    out_dir = os.path.join(tempfile.gettempdir(), "go_on_secrets")
    os.makedirs(out_dir, exist_ok=True)
    priv_path = os.path.join(out_dir, "vapid_env_private_key.pem")
    with open(priv_path, "w", encoding="utf-8") as f:
        f.write(normalized_priv)
    return priv_path, raw_pub


def init_vapid_keys() -> Tuple[str, str]:
    """
    Initializes VAPID keys from environment variables or configured file paths.
    Never writes generated keys inside the Git repository tree.
    In development/testing, falls back to tempfile.gettempdir()/go_on_secrets.
    """
    global _cached_public_key, _cached_private_key_path

    env_keys = _materialize_env_vapid_keys()
    if env_keys:
        _cached_private_key_path, _cached_public_key = env_keys
        return _cached_private_key_path, _cached_public_key

    configured_priv = (os.getenv("VAPID_PRIVATE_KEY_PATH") or "").strip()
    configured_pub = (os.getenv("VAPID_PUBLIC_KEY_PATH") or "").strip()

    if (
        _cached_public_key
        and _cached_private_key_path
        and os.path.exists(_cached_private_key_path)
        and (not configured_priv or configured_priv == _cached_private_key_path)
    ):
        return _cached_private_key_path, _cached_public_key

    if configured_priv and configured_pub and os.path.exists(configured_priv) and os.path.exists(configured_pub):
        with open(configured_pub, "r", encoding="utf-8") as f:
            pub_key = f.read().strip()
        _cached_public_key = pub_key
        _cached_private_key_path = configured_priv
        logger.info("Loaded configured VAPID keys from %s", configured_priv)
        return configured_priv, pub_key

    # Legacy untracked local path fallback ONLY if already present on disk
    if os.path.exists(DEFAULT_PRIVATE_KEY_PATH) and os.path.exists(DEFAULT_PUBLIC_KEY_PATH):
        with open(DEFAULT_PUBLIC_KEY_PATH, "r", encoding="utf-8") as f:
            pub_key = f.read().strip()
        _cached_public_key = pub_key
        _cached_private_key_path = DEFAULT_PRIVATE_KEY_PATH
        logger.info("Loaded existing local VAPID keys from %s", DEFAULT_PRIVATE_KEY_PATH)
        return DEFAULT_PRIVATE_KEY_PATH, pub_key

    if _is_production_env():
        raise RuntimeError(
            "VAPID keys are not configured for production. Set VAPID_PRIVATE_KEY_PEM + VAPID_PUBLIC_KEY or VAPID_PRIVATE_KEY_PATH + VAPID_PUBLIC_KEY_PATH."
        )

    temp_secrets_dir = os.path.join(tempfile.gettempdir(), "go_on_secrets")
    os.makedirs(temp_secrets_dir, exist_ok=True)
    private_path = configured_priv or os.path.join(temp_secrets_dir, "vapid_private_key.pem")
    public_path = configured_pub or os.path.join(temp_secrets_dir, "vapid_public_key.txt")

    if os.path.exists(private_path) and os.path.exists(public_path):
        try:
            with open(public_path, "r", encoding="utf-8") as f:
                pub_key = f.read().strip()
            _cached_public_key = pub_key
            _cached_private_key_path = private_path
            return private_path, pub_key
        except Exception as e:
            logger.warning("Failed to load temp VAPID keys: %s. Regenerating.", e)

    if Vapid is None:
        raise RuntimeError("py_vapid is required to generate development VAPID keys")

    # Generate ephemeral development VAPID EC keypair outside repository tree
    logger.info("Generating temporary development VAPID keypair in %s", temp_secrets_dir)
    vapid = Vapid()
    vapid.generate_keys()

    with open(private_path, "wb") as f:
        f.write(vapid.private_pem())

    raw_pub = vapid.public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    b64_pub = base64.urlsafe_b64encode(raw_pub).rstrip(b"=").decode("utf-8")

    with open(public_path, "w", encoding="utf-8") as f:
        f.write(b64_pub)

    _cached_public_key = b64_pub
    _cached_private_key_path = private_path
    return private_path, b64_pub


def get_vapid_private_key_path() -> str:
    priv_path, _ = init_vapid_keys()
    return priv_path


def get_vapid_public_key() -> str:
    _, pub_key = init_vapid_keys()
    return pub_key


def get_vapid_claims() -> Dict[str, Any]:
    subject = os.getenv("VAPID_CLAIMS_EMAIL", "mailto:admin@go-on.edu")
    if not subject.startswith("mailto:") and not subject.startswith("https://"):
        subject = f"mailto:{subject}"
    return {
        "sub": subject,
    }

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


def init_vapid_keys() -> Tuple[str, str]:
    """
    Initializes VAPID keys. If keys exist on disk or in env, loads them.
    Otherwise, generates a new EC P-256 keypair and saves it to secrets/.
    Returns (private_key_path, public_key_base64url).
    """
    global _cached_public_key, _cached_private_key_path

    if _cached_public_key and _cached_private_key_path and os.path.exists(_cached_private_key_path):
        return _cached_private_key_path, _cached_public_key

    global SECRETS_DIR, DEFAULT_PRIVATE_KEY_PATH, DEFAULT_PUBLIC_KEY_PATH
    try:
        os.makedirs(SECRETS_DIR, exist_ok=True)
    except (PermissionError, OSError):
        SECRETS_DIR = os.path.join(tempfile.gettempdir(), "go_on_secrets")
        os.makedirs(SECRETS_DIR, exist_ok=True)
        DEFAULT_PRIVATE_KEY_PATH = os.path.join(SECRETS_DIR, "vapid_private_key.pem")
        DEFAULT_PUBLIC_KEY_PATH = os.path.join(SECRETS_DIR, "vapid_public_key.txt")
    private_path = os.getenv("VAPID_PRIVATE_KEY_PATH", DEFAULT_PRIVATE_KEY_PATH)
    public_path = os.getenv("VAPID_PUBLIC_KEY_PATH", DEFAULT_PUBLIC_KEY_PATH)

    # Check if files exist
    if os.path.exists(private_path) and os.path.exists(public_path):
        try:
            with open(public_path, "r", encoding="utf-8") as f:
                pub_key = f.read().strip()
            _cached_public_key = pub_key
            _cached_private_key_path = private_path
            logger.info("Loaded existing VAPID keys from %s", private_path)
            return private_path, pub_key
        except Exception as e:
            logger.warning("Failed to load existing VAPID keys: %s. Regenerating.", e)

    # Generate new VAPID EC keypair
    logger.info("Generating new VAPID keypair...")
    vapid = Vapid()
    vapid.generate_keys()

    # Save private key PEM
    with open(private_path, "wb") as f:
        f.write(vapid.private_pem())

    # Format public key as uncompressed point in base64url
    raw_pub = vapid.public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    b64_pub = base64.urlsafe_b64encode(raw_pub).rstrip(b"=").decode("utf-8")

    with open(public_path, "w", encoding="utf-8") as f:
        f.write(b64_pub)

    _cached_public_key = b64_pub
    _cached_private_key_path = private_path
    logger.info("Generated and saved new VAPID keypair to %s (public key: %s...)", private_path, b64_pub[:12])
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

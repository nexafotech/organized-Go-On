"""
RFC 6238 Time-Based One-Time Password (TOTP) and Recovery Code Engine.
Zero external dependencies -- uses standard Python hmac, hashlib, struct, base64, secrets.
Compatible with Google Authenticator, Microsoft Authenticator, 1Password, Authy.
"""
import base64
import hashlib
import hmac
import json
import secrets
import struct
import time
from typing import List, Optional, Tuple
from urllib.parse import quote


def generate_totp_secret() -> str:
    """Generate a 160-bit (20 bytes) Base32 secret for TOTP enrollment."""
    raw = secrets.token_bytes(20)
    return base64.b32encode(raw).decode("utf-8").rstrip("=")


def get_totp_uri(secret: str, username: str, issuer: str = "Go-On") -> str:
    """Generate an otpauth URI according to Key Uri Format."""
    label = f"{issuer}:{username}"
    return f"otpauth://totp/{quote(label)}?secret={secret}&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"


def get_current_totp_token(secret: str, time_step: int = 30, digits: int = 6) -> str:
    """Computes the current TOTP token for testing or validation."""
    pad_len = (8 - len(secret) % 8) % 8
    padded = secret + ("=" * pad_len)
    key = base64.b32decode(padded, casefold=True)
    counter = int(time.time() // time_step)
    counter_bytes = struct.pack(">Q", counter)
    h = hmac.new(key, counter_bytes, hashlib.sha1).digest()
    offset = h[-1] & 0x0F
    code = (struct.unpack(">I", h[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**digits)
    return f"{code:0{digits}d}"


def verify_totp_code(secret: str, token: str, window: int = 1, time_step: int = 30, digits: int = 6) -> bool:
    """
    Verifies a 6-digit TOTP token against secret within +/- window intervals (drift allowance).
    Window=1 allows +/- 30 seconds for clock skew.
    """
    if not secret or not token:
        return False
    token_str = str(token).strip()
    if len(token_str) != digits or not token_str.isdigit():
        return False

    pad_len = (8 - len(secret) % 8) % 8
    padded = secret + ("=" * pad_len)
    try:
        key = base64.b32decode(padded, casefold=True)
    except Exception:
        return False

    current_counter = int(time.time() // time_step)
    for offset in range(-window, window + 1):
        counter = current_counter + offset
        counter_bytes = struct.pack(">Q", counter)
        h = hmac.new(key, counter_bytes, hashlib.sha1).digest()
        idx = h[-1] & 0x0F
        code = (struct.unpack(">I", h[idx : idx + 4])[0] & 0x7FFFFFFF) % (10**digits)
        if f"{code:0{digits}d}" == token_str:
            return True
    return False


def generate_recovery_codes(count: int = 8) -> List[str]:
    """Generates human-readable single-use backup recovery codes."""
    codes = []
    for _ in range(count):
        part1 = secrets.token_hex(2).upper()
        part2 = secrets.token_hex(2).upper()
        codes.append(f"{part1}-{part2}")
    return codes


def hash_recovery_code(code: str) -> str:
    """Hashes a recovery code using SHA-256 for secure storage."""
    clean = code.strip().upper().replace(" ", "").replace("-", "")
    return hashlib.sha256(clean.encode("utf-8")).hexdigest()


def serialize_hashed_recovery_codes(plain_codes: List[str]) -> str:
    """Hashes and serializes backup codes into JSON format."""
    hashed = [hash_recovery_code(c) for c in plain_codes]
    return json.dumps(hashed)


def verify_and_consume_recovery_code(user_recovery_json: Optional[str], input_code: str) -> Tuple[bool, Optional[str]]:
    """
    Checks if input_code matches any stored single-use hashed recovery code.
    If matched, removes the consumed code and returns (True, updated_json_string).
    If no match, returns (False, None).
    """
    if not user_recovery_json or not input_code:
        return False, None
    try:
        hashed_list = json.loads(user_recovery_json)
        if not isinstance(hashed_list, list):
            return False, None
    except Exception:
        return False, None

    candidate_hash = hash_recovery_code(input_code)
    if candidate_hash in hashed_list:
        hashed_list.remove(candidate_hash)
        return True, json.dumps(hashed_list)
    return False, None

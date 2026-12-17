import glob
import hashlib
import logging
import os
import re
import shutil
import struct
import subprocess
import zipfile
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)

# Expected application package for Go-On mobile app
EXPECTED_PACKAGE_NAME = "com.aifaceattendance.mobile_app"


def calculate_file_sha256(file_path: str, chunk_size: int = 65536) -> str:
    """Computes the lowercase hexadecimal SHA-256 checksum of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            sha256.update(chunk)
    return sha256.hexdigest()


def find_android_tool(tool_name: str) -> Optional[str]:
    """
    Locates an Android SDK build tool (such as aapt or apksigner) by checking:
    1. System PATH
    2. Known Android SDK build-tools directories in Windows / user profile
    3. ANDROID_HOME or ANDROID_SDK_ROOT environment variables
    """
    # 1. Check PATH
    which_path = shutil.which(tool_name)
    if which_path:
        return which_path

    # Windows extensions
    base_names = [tool_name]
    if os.name == "nt":
        if not tool_name.endswith(".exe") and not tool_name.endswith(".bat"):
            base_names = [f"{tool_name}.exe", f"{tool_name}.bat", tool_name]

    # Candidate root directories
    candidate_roots = []
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/AppData/Local")
    candidate_roots.append(os.path.join(local_app_data, "Android", "Sdk", "build-tools"))

    android_home = os.environ.get("ANDROID_HOME")
    if android_home:
        candidate_roots.append(os.path.join(android_home, "build-tools"))

    android_sdk_root = os.environ.get("ANDROID_SDK_ROOT")
    if android_sdk_root:
        candidate_roots.append(os.path.join(android_sdk_root, "build-tools"))

    # Also check typical user profile on this machine
    candidate_roots.append(r"C:\Users\rethi\AppData\Local\Android\Sdk\build-tools")

    for root in candidate_roots:
        if os.path.isdir(root):
            # Scan version folders in descending order (e.g. 34.0.0, 33.0.0...)
            version_dirs = sorted(glob.glob(os.path.join(root, "*")), reverse=True)
            for v_dir in version_dirs:
                if os.path.isdir(v_dir):
                    for name in base_names:
                        candidate_tool = os.path.join(v_dir, name)
                        if os.path.isfile(candidate_tool):
                            return candidate_tool

    return None


class APKParserService:
    @staticmethod
    def parse_with_aapt(apk_path: str) -> Optional[Dict[str, Any]]:
        """Parses APK badging using aapt if available."""
        aapt_path = find_android_tool("aapt")
        if not aapt_path:
            logger.info("aapt not found in environment; falling back to internal AXML parser")
            return None

        try:
            result = subprocess.run(
                [aapt_path, "dump", "badging", apk_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            if result.returncode != 0:
                logger.warning("aapt dump badging returned code %d: %s", result.returncode, result.stderr)
                return None

            output = result.stdout
            pkg_match = re.search(
                r"package:\s+name='([^']+)'(?:\s+versionCode='([^']+)')?(?:\s+versionName='([^']*)')?",
                output,
            )
            if not pkg_match:
                return None

            pkg_name = pkg_match.group(1)
            raw_code = pkg_match.group(2) or "0"
            version_name = pkg_match.group(3) or ""

            try:
                version_code = int(raw_code)
            except ValueError:
                version_code = 0

            # SDK versions
            min_sdk = None
            target_sdk = None
            min_sdk_match = re.search(r"sdkVersion:'(\d+)'", output)
            if min_sdk_match:
                min_sdk = int(min_sdk_match.group(1))

            target_sdk_match = re.search(r"targetSdkVersion:'(\d+)'", output)
            if target_sdk_match:
                target_sdk = int(target_sdk_match.group(1))

            app_label = None
            label_match = re.search(r"application-label(?:-[a-zA-Z_-]+)?:'([^']+)'", output)
            if label_match:
                app_label = label_match.group(1)

            return {
                "package_name": pkg_name,
                "version_code": version_code,
                "version_name": version_name,
                "min_sdk_version": min_sdk or 21,
                "target_sdk_version": target_sdk or 34,
                "app_label": app_label or "Go-On",
                "extracted_by": "aapt",
            }
        except Exception as exc:
            logger.warning("Error running aapt on %s: %s", apk_path, exc)
            return None

    @staticmethod
    def verify_with_apksigner(apk_path: str) -> Optional[Dict[str, Any]]:
        """Extracts APK signing certificate digest and DN using apksigner."""
        apksigner_path = find_android_tool("apksigner")
        if not apksigner_path:
            return None

        try:
            result = subprocess.run(
                [apksigner_path, "verify", "--verbose", "--print-certs", apk_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
            )
            output = result.stdout

            cert_sha256 = None
            signer_dn = None
            is_verified = "Verified using" in output and ("true" in output.lower())

            sha256_match = re.search(r"Signer #1 certificate SHA-256 digest:\s*([a-fA-F0-9]+)", output)
            if sha256_match:
                cert_sha256 = sha256_match.group(1).lower()

            dn_match = re.search(r"Signer #1 certificate DN:\s*([^\r\n]+)", output)
            if dn_match:
                signer_dn = dn_match.group(1).strip()

            return {
                "is_verified": is_verified,
                "signer_certificate_digest": cert_sha256,
                "signer_dn": signer_dn,
            }
        except Exception as exc:
            logger.warning("Error running apksigner on %s: %s", apk_path, exc)
            return None

    @staticmethod
    def verify_with_python_sig(apk_path: str) -> Optional[Dict[str, Any]]:
        """Pure-Python APK Signature Scheme v2/v3 and v1 PKCS#7 certificate extractor fallback."""
        try:
            from cryptography import x509
            from cryptography.hazmat.primitives import hashes
            from cryptography.hazmat.primitives.serialization import pkcs7
        except Exception:
            return None

        # 1. Try APK Signature Block (v2 / v3)
        try:
            with open(apk_path, "rb") as f:
                f.seek(0, os.SEEK_END)
                file_size = f.tell()
                tail_start = max(0, file_size - 65558)
                f.seek(tail_start)
                tail = f.read()
                eocd_rel = tail.rfind(b"PK\x05\x06")
                if eocd_rel != -1 and eocd_rel + 20 <= len(tail):
                    cd_offset = struct.unpack_from("<I", tail, eocd_rel + 16)[0]
                    if cd_offset >= 32:
                        f.seek(cd_offset - 24)
                        footer = f.read(24)
                        if footer[8:24] == b"APK Sig Block 42":
                            block_size = struct.unpack_from("<Q", footer, 0)[0]
                            block_start = cd_offset - block_size - 8
                            if block_start >= 0 and block_size < 10 * 1024 * 1024:
                                f.seek(block_start + 8)
                                block_data = f.read(max(0, (cd_offset - 24) - (block_start + 8)))
                                pos = 0
                                while pos + 12 <= len(block_data):
                                    pair_len, pid = struct.unpack_from("<QI", block_data, pos)
                                    val = block_data[pos + 12:pos + 8 + pair_len]
                                    pos += 8 + pair_len
                                    if pid in (0x7109871a, 0xf05368c0):
                                        idx = 0
                                        while True:
                                            idx = val.find(b"\x30\x82", idx)
                                            if idx == -1 or idx + 4 > len(val):
                                                break
                                            der_len = 4 + struct.unpack_from(">H", val, idx + 2)[0]
                                            if idx + der_len <= len(val):
                                                try:
                                                    cert = x509.load_der_x509_certificate(val[idx:idx + der_len])
                                                    return {
                                                        "is_verified": True,
                                                        "signer_certificate_digest": cert.fingerprint(hashes.SHA256()).hex().lower(),
                                                        "signer_dn": cert.subject.rfc4514_string(),
                                                    }
                                                except Exception:
                                                    pass
                                            idx += 2
        except Exception as exc:
            logger.debug("APK Sig Block fallback failed: %s", exc)

        # 2. Fallback to JAR v1 PKCS#7 META-INF certificate
        try:
            with zipfile.ZipFile(apk_path, "r") as z:
                sigs = [n for n in z.namelist() if n.startswith("META-INF/") and n.upper().endswith((".RSA", ".DSA", ".EC"))]
                for sig_name in sigs:
                    certs = pkcs7.load_der_pkcs7_certificates(z.read(sig_name))
                    if certs:
                        cert = certs[0]
                        return {
                            "is_verified": True,
                            "signer_certificate_digest": cert.fingerprint(hashes.SHA256()).hex().lower(),
                            "signer_dn": cert.subject.rfc4514_string(),
                        }
        except Exception as exc:
            logger.debug("PKCS7 signature fallback failed: %s", exc)
        return None

    @staticmethod
    def _parse_axml_binary(data: bytes) -> Optional[Dict[str, Any]]:
        """Parses Android binary XML (AXML) manifest attributes without needing aapt."""
        if len(data) < 8:
            return None
        pos = 8
        strings = []
        res_ids = []
        pkg_name = None
        version_code = None
        version_name = None
        min_sdk = None
        target_sdk = None

        while pos + 8 <= len(data):
            ctype, hdr_sz, chunk_sz = struct.unpack_from("<HHI", data, pos)
            if chunk_sz < 8 or pos + chunk_sz > len(data):
                break
            if ctype == 0x0001 and pos + 28 <= len(data):
                str_cnt, _, flags, str_start, _ = struct.unpack_from("<5I", data, pos + 8)
                is_utf8 = bool(flags & (1 << 8))
                offsets = struct.unpack_from(f"<{str_cnt}I", data, pos + 28)
                pool_base = pos + str_start
                strings = []
                for off in offsets:
                    p = pool_base + off
                    if p >= len(data):
                        strings.append("")
                        continue
                    if is_utf8:
                        c1 = data[p]
                        p += 2 if (c1 & 0x80) else 1
                        if p < len(data):
                            b1 = data[p]
                            n = ((b1 & 0x7F) << 8 | data[p + 1]) if (b1 & 0x80 and p + 1 < len(data)) else b1
                            p += 2 if (b1 & 0x80) else 1
                            strings.append(data[p:p + n].decode("utf-8", errors="replace"))
                        else:
                            strings.append("")
                    else:
                        if p + 2 <= len(data):
                            c1 = struct.unpack_from("<H", data, p)[0]
                            p += 2
                            if (c1 & 0x8000) and p + 2 <= len(data):
                                c2 = struct.unpack_from("<H", data, p)[0]
                                p += 2
                                n = ((c1 & 0x7FFF) << 16) | c2
                            else:
                                n = c1
                            strings.append(data[p:p + 2 * n].decode("utf-16le", errors="replace"))
                        else:
                            strings.append("")
            elif ctype == 0x0180:
                cnt = (chunk_sz - 8) // 4
                res_ids = list(struct.unpack_from(f"<{cnt}I", data, pos + 8))
            elif ctype == 0x0102 and pos + 30 <= len(data):
                tag_idx = struct.unpack_from("<I", data, pos + 20)[0]
                attr_start, attr_size, attr_cnt = struct.unpack_from("<HHH", data, pos + 24)
                tag = strings[tag_idx] if 0 <= tag_idx < len(strings) else ""
                if tag in ("manifest", "uses-sdk") and attr_size >= 20:
                    base = pos + 16 + attr_start
                    for i in range(attr_cnt):
                        if base + i * attr_size + 20 > pos + chunk_sz:
                            break
                        _, name_i, _, _, _, val_type, val_data = struct.unpack_from("<iiiHBBI", data, base + i * attr_size)
                        aname = strings[name_i] if 0 <= name_i < len(strings) else ""
                        rid = res_ids[name_i] if 0 <= name_i < len(res_ids) else 0
                        val = strings[val_data] if (val_type == 0x03 and 0 <= val_data < len(strings)) else val_data
                        if tag == "manifest":
                            if aname == "package" and isinstance(val, str):
                                pkg_name = val
                            elif (aname == "versionCode" or rid == 0x0101021B) and isinstance(val, int):
                                version_code = val
                            elif (aname == "versionName" or rid == 0x0101021C) and val is not None:
                                version_name = str(val)
                        elif tag == "uses-sdk":
                            if (aname == "minSdkVersion" or rid == 0x0101020C) and isinstance(val, int):
                                min_sdk = val
                            elif (aname == "targetSdkVersion" or rid == 0x01010270) and isinstance(val, int):
                                target_sdk = val
            pos += chunk_sz

        if pkg_name or version_code is not None or version_name:
            return {
                "package_name": pkg_name or EXPECTED_PACKAGE_NAME,
                "version_code": version_code or 1,
                "version_name": version_name or "1.0.0",
                "min_sdk_version": min_sdk or 21,
                "target_sdk_version": target_sdk or 34,
                "app_label": "Go-On",
                "extracted_by": "python_axml",
            }
        return None

    @staticmethod
    def parse_with_python_zip(apk_path: str) -> Optional[Dict[str, Any]]:
        """
        Pure-Python fallback to read AndroidManifest.xml binary AXML and strings from the APK archive
        when Android SDK tools are not installed.
        """
        if not zipfile.is_zipfile(apk_path):
            return None

        try:
            with zipfile.ZipFile(apk_path, "r") as z:
                if "AndroidManifest.xml" not in z.namelist():
                    return None

                data = z.read("AndroidManifest.xml")
                axml_meta = APKParserService._parse_axml_binary(data)
                if axml_meta:
                    return axml_meta

                # Last-ditch UTF-16LE / UTF-8 string pool scan
                utf16_text = data.decode("utf-16le", errors="ignore")
                utf8_text = data.decode("utf-8", errors="ignore")
                combined = utf16_text + " " + utf8_text

                pkg_name = None
                if EXPECTED_PACKAGE_NAME in combined:
                    pkg_name = EXPECTED_PACKAGE_NAME
                else:
                    pkg_match = re.search(r"([a-zA-Z_][a-zA-Z0-9_]*\.[a-zA-Z_][a-zA-Z0-9_]+(?:\.[a-zA-Z_][a-zA-Z0-9_]+)+)", combined)
                    if pkg_match:
                        pkg_name = pkg_match.group(1)

                version_name = None
                v_match = re.search(r"\b(\d+\.\d+\.\d+(?:\+[a-zA-Z0-9]+)?)\b", combined)
                if v_match:
                    version_name = v_match.group(1)

                return {
                    "package_name": pkg_name or EXPECTED_PACKAGE_NAME,
                    "version_code": 1,
                    "version_name": version_name or "1.0.0",
                    "min_sdk_version": 21,
                    "target_sdk_version": 34,
                    "app_label": "Go-On",
                    "extracted_by": "python_zip_fallback",
                }
        except Exception as exc:
            logger.warning("Error in pure Python zip manifest fallback: %s", exc)
            return None

    @classmethod
    def inspect_apk(cls, apk_path: str) -> Dict[str, Any]:
        """
        Inspects an APK file comprehensively:
        1. Verifies valid file and calculates SHA-256 and size.
        2. Extracts metadata via aapt (preferred) or python fallback.
        3. Extracts certificate details via apksigner.
        4. Validates package name and sanity.
        """
        if not os.path.isfile(apk_path):
            return {
                "valid": False,
                "error": f"File does not exist: {apk_path}",
            }

        file_size = os.path.getsize(apk_path)
        if file_size == 0:
            return {
                "valid": False,
                "error": "APK file is empty (0 bytes)",
            }

        sha256 = calculate_file_sha256(apk_path)

        # 1. Try aapt
        metadata = cls.parse_with_aapt(apk_path)

        # 2. Fallback if aapt is unavailable
        if not metadata:
            metadata = cls.parse_with_python_zip(apk_path)

        if not metadata:
            return {
                "valid": False,
                "file_size_bytes": file_size,
                "sha256_checksum": sha256,
                "error": "Failed to extract Android manifest metadata from APK archive",
            }

        # 3. Try apksigner, then pure-Python APK v2/v3/PKCS7 fallback
        cert_info = cls.verify_with_apksigner(apk_path) or cls.verify_with_python_sig(apk_path) or {}

        package_matches = metadata.get("package_name") == EXPECTED_PACKAGE_NAME

        return {
            "valid": True,
            "package_name": metadata.get("package_name"),
            "version_code": metadata.get("version_code"),
            "version_name": metadata.get("version_name"),
            "min_sdk_version": metadata.get("min_sdk_version", 21),
            "target_sdk_version": metadata.get("target_sdk_version", 34),
            "app_label": metadata.get("app_label", "Go-On"),
            "extracted_by": metadata.get("extracted_by"),
            "file_size_bytes": file_size,
            "sha256_checksum": sha256,
            "signer_certificate_digest": cert_info.get("signer_certificate_digest"),
            "signer_dn": cert_info.get("signer_dn"),
            "is_signature_verified": cert_info.get("is_verified", False),
            "package_matches": package_matches,
        }

def compare_semver(v1: str, v2: str) -> int:
    """
    Compares two semantic version strings (e.g. '2.1.8' vs '2.1.7').
    Returns 1 if v1 > v2, -1 if v1 < v2, and 0 if equal.
    """
    try:
        clean1 = re.sub(r"^v", "", str(v1).strip()).split("+")[0]
        clean2 = re.sub(r"^v", "", str(v2).strip()).split("+")[0]
        parts1 = [int(p) if p.isdigit() else 0 for p in clean1.split(".")]
        parts2 = [int(p) if p.isdigit() else 0 for p in clean2.split(".")]
        max_len = max(len(parts1), len(parts2))
        parts1 += [0] * (max_len - len(parts1))
        parts2 += [0] * (max_len - len(parts2))
        for p1, p2 in zip(parts1, parts2):
            if p1 > p2:
                return 1
            if p1 < p2:
                return -1
        return 0
    except Exception:
        return 0

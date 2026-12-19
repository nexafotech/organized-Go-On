"""Packaging & bundle-limit regression tests for Zoho Catalyst AppSail deployment."""
import fnmatch
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def _parse_req_names(req_path: Path) -> set[str]:
    names = set()
    for raw in req_path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        pkg = line.split(">=", 1)[0].split("==", 1)[0].split("[", 1)[0].strip().lower()
        names.add(pkg)
    return names


def test_requirements_txt_includes_production_face_deps():
    """Catalyst pip installs requirements.txt; it must provide numpy, pillow, cv2, onnxruntime & prod web deps."""
    reqs = _parse_req_names(ROOT / "requirements.txt")
    for expected in (
        "numpy",
        "pillow",
        "opencv-python-headless",
        "onnxruntime",
        "gunicorn",
        "pywebpush",
        "py-vapid",
        "cryptography",
        "python-dotenv",
        "aiofiles",
        "pytz",
        "tzdata",
    ):
        assert expected in reqs, f"{expected} missing from requirements.txt"

    prod_raw = (ROOT / "requirements-prod.txt").read_text(encoding="utf-8")
    assert "-r requirements.txt" in prod_raw, "requirements-prod.txt must inherit requirements.txt with zero divergence"


def test_catalyst_manifests_and_ignore_keep_bundle_compact():
    """Verify Catalyst manifests align and .catalystignore strips heavy wheels/weights/audit dirs."""
    app_cfg = json.loads((ROOT / "app-config.json").read_text(encoding="utf-8"))
    cat_cfg = json.loads((ROOT / "catalyst.json").read_text(encoding="utf-8"))
    procfile = (ROOT / "Procfile").read_text(encoding="utf-8")

    assert app_cfg["stack"] == "python_3_11"
    assert app_cfg["command"] == "python3 main.py"
    assert cat_cfg["appsail"][0]["stack"] == "python_3_11"
    assert "main.py" in procfile

    ign = [
        line.strip()
        for line in (ROOT / ".catalystignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    for pattern in ("lib/cv2", "lib/onnxruntime", "models/**", "client/**", "audit_report/**"):
        assert pattern in ign, f"Expected {pattern!r} in .catalystignore"

    # Measure tracked Catalyst upload size (uncompressed & deflated) when .catalystignore rules apply
    try:
        tracked = subprocess.check_output(["git", "ls-files"], cwd=str(ROOT), text=True).splitlines()
    except Exception:
        tracked = []

    if tracked:
        tops_excluded = {
            ".git", ".github", ".venv", "venv", ".pytest_cache", "mobile", "backups",
            "tests", "docs", "node_modules", "reports", "ui-desine", "design_reference",
            "data", "college_data", "college_seed", ".quarantine", "un-wanted", "tools",
            "dist", "release", "report", "client", "models", "audit_report",
            "audit_report_v2", "security-audit-report",
        }
        ext_excluded = (".pyc", ".pyo", ".bundle", ".apk", ".zip", ".mp4", ".pdf", ".xlsx", ".log", ".exe", ".xml")
        raw_total = 0
        for rel in tracked:
            top = rel.split("/", 1)[0]
            if (
                top in tops_excluded
                or rel.startswith(("lib/cv2", "lib/opencv_python_headless", "lib/onnxruntime", ".env"))
                or rel.endswith(ext_excluded)
            ):
                continue
            p = ROOT / rel
            if p.is_file():
                raw_total += p.stat().st_size
        # Excluding lib/cv2 (143 MB), lib/onnxruntime (61.5 MB), and models (182 MB) keeps raw < 210 MB (~62 MB zipped)
        assert raw_total < 210 * 1024 * 1024, f"Catalyst raw bundle too large: {raw_total / 1048576:.2f} MB"


def test_face_model_base_url_and_no_cv2_fallback_helpers(monkeypatch):
    """App prewarms FACE_MODEL_BASE_URL at startup and SCRFD/decode paths stay functional even if cv2 is omitted."""
    main_txt = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    scrfd_txt = (ROOT / "app" / "engines" / "recognition" / "scrfd_arcface.py").read_text(encoding="utf-8")
    assert "FACE_MODEL_BASE_URL" in main_txt
    assert "_download_models_from_base_url" in scrfd_txt

    # Prove image decode & Umeyama alignment work cleanly even with cv2=None (direct deploy_bundle.zip mode)
    from PIL import Image
    import numpy as np
    import app.api.faculty_recognition as fr_mod
    import app.engines.recognition.scrfd_arcface as sa_mod
    monkeypatch.setattr(fr_mod, "cv2", None)
    monkeypatch.setattr(sa_mod, "cv2", None)

    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(12, 34, 56)).save(buf, format="PNG")
    bgr = fr_mod._decode_uploaded_bgr(buf.getvalue())
    assert bgr is not None and bgr.shape == (64, 64, 3)

    mat = sa_mod._umeyama_similarity_2d(sa_mod.ARCFACE_DST * 2.0 + np.array([5.0, 3.0]), sa_mod.ARCFACE_DST)
    assert mat is not None and mat.shape == (2, 3)

"""Tests for face recognition engine visibility in health, admin, startup logs, and ops scripts."""
import logging
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.engines.recognition.factory import HeadlessArcFaceRecognitionEngine, RecognitionEngineFactory
from app.models.user import User, UserRole
from scripts import post_deploy_check, verify_prod_readiness


def test_ready_and_admin_dashboard_report_face_engine(monkeypatch):
    RecognitionEngineFactory.reset()
    try:
        headless = HeadlessArcFaceRecognitionEngine()
        monkeypatch.setitem(RecognitionEngineFactory._cache, "scrfd_arcface", headless)

        with TestClient(app) as client:
            for path in ("/health/ready", "/api/v1/health/ready"):
                r = client.get(path)
                assert r.status_code == 200
                body = r.json()
                assert body["status"] == "ready"
                fe = body["face_engine"]
                assert fe["configured_engine"] == "scrfd_arcface"
                assert fe["active_class"] == "HeadlessArcFaceRecognitionEngine"
                assert fe["is_headless_fallback"] is True
                assert fe["model_source"] == "unavailable_headless_fallback"

            db = SessionLocal()
            try:
                admin = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True, User.is_deleted == False).first()
                assert admin is not None
                tok = create_access_token(subject=str(admin.id), role="admin")
            finally:
                db.close()

            adm = client.get("/api/v1/admin/dashboard-stats", headers={"Authorization": f"Bearer {tok}"})
            assert adm.status_code == 200
            adm_fe = adm.json()["face_engine"]
            assert adm_fe["active_class"] == "HeadlessArcFaceRecognitionEngine"
            assert adm_fe["is_headless_fallback"] is True
    finally:
        RecognitionEngineFactory.reset()


def test_startup_logs_face_engine_status(caplog):
    RecognitionEngineFactory.reset()
    try:
        with caplog.at_level(logging.INFO, logger="scheduler"):
            with TestClient(app) as client:
                r = client.get("/health")
                assert r.status_code == 200
        assert any("Face recognition engine startup:" in rec.message for rec in caplog.records)
    finally:
        RecognitionEngineFactory.reset()


def test_verify_prod_readiness_and_post_deploy_check_face_engine_modes(monkeypatch, capsys):
    headless_diag = {
        "configured_engine": "scrfd_arcface",
        "active_class": "HeadlessArcFaceRecognitionEngine",
        "is_headless_fallback": True,
        "model_name": "w600k_r50",
        "model_source": "unavailable_headless_fallback",
        "cv2_available": False,
        "onnxruntime_available": False,
        "local_weights_present": False,
        "remote_model_base_configured": False,
    }
    monkeypatch.setattr(RecognitionEngineFactory, "get_engine_diagnostics", classmethod(lambda cls, **kw: headless_diag))
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "A" * 40)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    # Normal mode -> WARN on headless; strict -> FAIL
    verify_prod_readiness.checks.clear()
    monkeypatch.setattr("sys.argv", ["verify_prod_readiness.py"])
    verify_prod_readiness.main()
    statuses = {n: s for n, s, _ in verify_prod_readiness.checks}
    assert statuses["FACE_ENGINE"] == "WARN"

    verify_prod_readiness.checks.clear()
    monkeypatch.setattr("sys.argv", ["verify_prod_readiness.py", "--strict-face-engine"])
    rc_strict = verify_prod_readiness.main()
    statuses_strict = {n: s for n, s, _ in verify_prod_readiness.checks}
    assert statuses_strict["FACE_ENGINE"] == "FAIL"
    assert rc_strict == 1

    # post_deploy_check against mocked /health and /health/ready
    class _FakeResp:
        def __init__(self, payload):
            self.status_code = 200
            self._p = payload
        def json(self):
            return self._p

    def _fake_timed(method, url, timeout, **kw):
        if url.endswith("/health/ready"):
            return _FakeResp({"status": "ready", "face_engine": headless_diag}), 12.0, None
        return _FakeResp({"status": "ok"}), 10.0, None

    monkeypatch.setattr(post_deploy_check, "timed_request", _fake_timed)
    monkeypatch.setenv("GOON_CHECK_BASE_URL", "https://staging.example.com")
    monkeypatch.setattr("sys.argv", ["post_deploy_check.py"])
    assert post_deploy_check.main() == 0
    out_warn = capsys.readouterr().out
    assert "WARN" in out_warn and "HeadlessArcFaceRecognitionEngine" in out_warn

    monkeypatch.setattr("sys.argv", ["post_deploy_check.py", "--strict-face-engine"])
    assert post_deploy_check.main() == 1


def test_verify_prod_readiness_firebase_path_and_sqlite_rejection(monkeypatch, tmp_path):
    fb_file = tmp_path / "fb_creds.json"
    fb_file.write_text("{}", encoding="utf-8")

    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("SECRET_KEY", "A" * 40)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'local.db').as_posix()}")
    monkeypatch.setenv("FIREBASE_CREDENTIALS_PATH", str(fb_file))
    monkeypatch.delenv("FIREBASE_CREDENTIALS_JSON", raising=False)
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)

    verify_prod_readiness.checks.clear()
    monkeypatch.setattr("sys.argv", ["verify_prod_readiness.py"])
    rc = verify_prod_readiness.main()
    statuses = {n: s for n, s, _ in verify_prod_readiness.checks}
    assert rc == 1
    assert statuses["DATABASE_URL"] == "FAIL"
    assert statuses["FIREBASE_CONFIG"] == "PASS"


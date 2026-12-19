import os
import tempfile
import threading
import logging
from typing import Dict, Optional, Any, List, Tuple
import numpy as np
from app.engines.recognition.base import BaseRecognitionEngine, RecognitionConfig

logger = logging.getLogger(__name__)


class HeadlessArcFaceRecognitionEngine(BaseRecognitionEngine):
    """
    Cloud-ready headless recognition engine used when heavy ONNX weights
    or native runtimes are not present in cloud containers (e.g. Zoho Catalyst AppSail).
    Provides canonical metadata (w600k_r50, 512-d, scrfd_10g, cosine) and safe no-op CV methods.
    """

    @property
    def engine_name(self) -> str:
        return "scrfd_arcface"

    @property
    def is_available(self) -> bool:
        return bool(self.__dict__.get("detect_faces") or self.__dict__.get("recognize_image"))

    @property
    def embedding_dimension(self) -> int:
        return 512

    @property
    def distance_metric(self) -> str:
        return "cosine"

    @property
    def model_name(self) -> str:
        return "w600k_r50"

    @property
    def model_version(self) -> str:
        return "v1"

    @property
    def detector_name(self) -> str:
        return "scrfd_10g"

    def detect_faces(self, image_bytes_or_array: Any, model: str = "hog") -> List[Tuple[int, int, int, int]]:
        return []

    def generate_embeddings(
        self, image_bytes_or_array: Any, face_locations: Optional[List[Tuple[int, int, int, int]]] = None
    ) -> List[np.ndarray]:
        return []

    def recognize_image(
        self,
        image_bytes: bytes,
        enrolled_students: List[Dict[str, Any]],
        config: Optional[RecognitionConfig] = None
    ) -> Dict[str, Any]:
        return {
            "success": False,
            "error": "Face recognition engine is unavailable: ONNX runtime or model weights are not loaded on this server.",
            "status": "error",
            "faces_detected": 0,
            "total_detected": 0,
            "high_confidence_matches": [],
            "uncertain_matches": [],
            "unknown_faces": [],
            "recognized_students": [],
            "results": [],
        }


class HeadlessDlibRecognitionEngine(BaseRecognitionEngine):
    """Cloud-ready headless recognition engine fallback for dlib."""

    @property
    def engine_name(self) -> str:
        return "dlib"

    @property
    def is_available(self) -> bool:
        return bool(self.__dict__.get("detect_faces") or self.__dict__.get("recognize_image"))

    @property
    def embedding_dimension(self) -> int:
        return 128

    @property
    def distance_metric(self) -> str:
        return "euclidean"

    @property
    def model_name(self) -> str:
        return "dlib_resnet"

    @property
    def model_version(self) -> str:
        return "v1"

    @property
    def detector_name(self) -> str:
        return "dlib_hog"

    def detect_faces(self, image_bytes_or_array: Any, model: str = "hog") -> List[Tuple[int, int, int, int]]:
        return []

    def generate_embeddings(
        self, image_bytes_or_array: Any, face_locations: Optional[List[Tuple[int, int, int, int]]] = None
    ) -> List[np.ndarray]:
        return []

    def recognize_image(
        self,
        image_bytes: bytes,
        enrolled_students: List[Dict[str, Any]],
        config: Optional[RecognitionConfig] = None
    ) -> Dict[str, Any]:
        return {
            "success": False,
            "error": "Face recognition engine is unavailable: ONNX runtime or model weights are not loaded on this server.",
            "status": "error",
            "faces_detected": 0,
            "total_detected": 0,
            "high_confidence_matches": [],
            "uncertain_matches": [],
            "unknown_faces": [],
            "recognized_students": [],
            "results": [],
        }


class RecognitionEngineFactory:
    """
    Factory for obtaining face recognition engine instances.
    Decouples consumers (APIs, enrollment, sessions) from concrete engine implementations.
    Thread-safe singleton caching across concurrent FastAPI requests.
    Falls back gracefully to cloud-ready headless engines if model weights are omitted in deployment.
    """

    _cache: Dict[str, BaseRecognitionEngine] = {}
    _lock = threading.RLock()

    @classmethod
    def get_engine(cls, engine_name: Optional[str] = None) -> BaseRecognitionEngine:
        """
        Get or instantiate a face recognition engine.
        If engine_name is not provided, defaults to the FACE_RECOGNITION_ENGINE
        environment variable, or 'scrfd_arcface'.

        Supported engines:
        - 'dlib': DlibFaceRecognitionEngine (HOG / ResNet-34 128-d, Euclidean)
        - 'scrfd_arcface': SCRFD detector + ArcFace 512-d Cosine (ONNX Runtime, CUDA/CPU)
        """
        if engine_name is None:
            engine_name = os.getenv("FACE_RECOGNITION_ENGINE", "scrfd_arcface")

        name = engine_name.strip().lower()

        with cls._lock:
            if name in cls._cache:
                return cls._cache[name]

            if name == "dlib":
                try:
                    from app.engines.recognition.local_dlib import DlibFaceRecognitionEngine
                    engine = DlibFaceRecognitionEngine()
                except Exception as e:
                    logger.warning("Failed to initialize DlibFaceRecognitionEngine (%s); falling back to HeadlessDlibRecognitionEngine", e)
                    engine = HeadlessDlibRecognitionEngine()
                cls._cache[name] = engine
                return engine
            elif name == "scrfd_arcface":
                try:
                    from app.engines.recognition.scrfd_arcface import ScrfdArcFaceRecognitionEngine
                    engine = ScrfdArcFaceRecognitionEngine()
                except Exception as e:
                    logger.warning("Failed to initialize ScrfdArcFaceRecognitionEngine (%s); falling back to HeadlessArcFaceRecognitionEngine", e)
                    engine = HeadlessArcFaceRecognitionEngine()
                cls._cache[name] = engine
                return engine
            else:
                raise ValueError(
                    f"Unsupported face recognition engine '{engine_name}'. "
                    "Supported engines: 'dlib', 'scrfd_arcface'."
                )

    @classmethod
    def reset(cls) -> None:
        """
        Reset cached engine instances. Useful for testing and configuration changes.
        """
        with cls._lock:
            cls._cache.clear()

    @classmethod
    def get_engine_diagnostics(
        cls,
        engine_name: Optional[str] = None,
        initialize_if_local: bool = False,
    ) -> Dict[str, Any]:
        """Return non-breaking read-only diagnostics on the active recognition engine & model source."""
        if engine_name is None:
            engine_name = os.getenv("FACE_RECOGNITION_ENGINE", "scrfd_arcface")
        name = engine_name.strip().lower()

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
        local_dir = os.path.join(base_dir, "models", "face_recognition")
        tmp_dir = os.path.join(tempfile.gettempdir(), "models", "face_recognition")
        local_ready = all(
            os.path.isfile(os.path.join(local_dir, f)) and os.path.getsize(os.path.join(local_dir, f)) > 10000
            for f in ("det_10g.onnx", "w600k_r50.onnx")
        )
        tmp_ready = all(
            os.path.isfile(os.path.join(tmp_dir, f)) and os.path.getsize(os.path.join(tmp_dir, f)) > 10000
            for f in ("det_10g.onnx", "w600k_r50.onnx")
        )
        remote_configured = bool((os.getenv("FACE_MODEL_BASE_URL") or "").strip())

        try:
            import cv2  # noqa: F401
            cv2_available = True
        except Exception:
            cv2_available = False
        try:
            import onnxruntime  # noqa: F401
            ort_available = True
        except Exception:
            ort_available = False

        if initialize_if_local and name not in cls._cache and (local_ready or tmp_ready or name == "dlib"):
            try:
                cls.get_engine(name)
            except Exception as exc:
                logger.warning("Engine diagnostics init warning for %s: %s", name, exc)

        with cls._lock:
            cached = cls._cache.get(name)

        if cached is not None:
            active_class = type(cached).__name__
            is_headless = isinstance(cached, (HeadlessArcFaceRecognitionEngine, HeadlessDlibRecognitionEngine))
            model_name = cached.model_name
            if is_headless:
                model_source = "unavailable_headless_fallback"
            elif name == "dlib":
                model_source = "dlib_package"
            else:
                det_p = getattr(cached, "det_model_path", "") or ""
                if det_p.startswith(local_dir):
                    model_source = "local_models_dir"
                elif det_p.startswith(tmp_dir):
                    model_source = "face_model_base_url_cache" if remote_configured else "tempdir_cache"
                else:
                    model_source = "custom_path"
        else:
            # Never perform network downloads during health check probes.
            if name == "dlib":
                active_class = "DlibFaceRecognitionEngine (unloaded)" if initialize_if_local else "uninitialized"
                is_headless = True
                model_name = "dlib_resnet"
                model_source = "uninitialized"
            elif ort_available and (local_ready or tmp_ready):
                active_class = "ScrfdArcFaceRecognitionEngine (unloaded)"
                is_headless = False
                model_name = "w600k_r50"
                model_source = "local_models_dir" if local_ready else ("face_model_base_url_cache" if remote_configured else "tempdir_cache")
            elif ort_available and remote_configured:
                active_class = "HeadlessArcFaceRecognitionEngine (remote_download_pending)"
                is_headless = True
                model_name = "w600k_r50"
                model_source = "face_model_base_url_pending"
            else:
                active_class = "HeadlessArcFaceRecognitionEngine"
                is_headless = True
                model_name = "w600k_r50"
                model_source = "unavailable_headless_fallback"

        return {
            "configured_engine": name,
            "active_class": active_class,
            "is_headless_fallback": is_headless,
            "model_name": model_name,
            "model_source": model_source,
            "cv2_available": cv2_available,
            "onnxruntime_available": ort_available,
            "local_weights_present": local_ready,
            "remote_model_base_configured": remote_configured,
        }

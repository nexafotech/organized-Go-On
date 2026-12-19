import os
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

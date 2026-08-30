"""
Face detection module using InsightFace SCRFD.

Detects multiple faces in an image/frame and returns bounding boxes with confidence scores.
Optimized for CPU inference via smaller detection size and optional frame downscaling.
"""

import os
import threading
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from insightface.app import FaceAnalysis

from config.URLs import (
    DETECTION_FRAME_MAX_WIDTH,
    DETECTION_SIZE,
    INSIGHTFACE_MODEL,
    ONNX_NUM_THREADS,
    USE_GPU,
)


# Global lock: ONNX Runtime native C++ inference is not thread-safe.
# Concurrent calls from multiple camera threads cause SIGSEGV on Linux.
_onnx_inference_lock = threading.Lock()


class FaceDetector:
    """Detects faces in images using InsightFace SCRFD model."""

    def __init__(
        self,
        use_gpu: bool = USE_GPU,
        det_size: Optional[Tuple[int, int]] = None,
        model_name: str = INSIGHTFACE_MODEL,
        max_frame_width: int = DETECTION_FRAME_MAX_WIDTH,
    ):
        """
        Initialize the face detector.

        Args:
            use_gpu: Whether to use GPU for inference (ctx_id >= 0). Defaults to CPU (-1).
            det_size: Detection model input size (width, height).
            model_name: InsightFace model pack (buffalo_l, buffalo_s, etc.).
            max_frame_width: Downscale frames wider than this before inference.
        """
        self.use_gpu = use_gpu
        self.det_size = det_size or (DETECTION_SIZE, DETECTION_SIZE)
        self.max_frame_width = max_frame_width

        # Limit ONNX Runtime CPU threads for predictable performance
        if not use_gpu:
            os.environ.setdefault("OMP_NUM_THREADS", str(ONNX_NUM_THREADS))
            os.environ.setdefault("MKL_NUM_THREADS", str(ONNX_NUM_THREADS))

        # Dynamically select execution providers for ONNX Runtime
        providers = []
        if use_gpu:
            import onnxruntime as ort
            available = ort.get_available_providers()
            if "CUDAExecutionProvider" in available:
                providers.append("CUDAExecutionProvider")
            if "DmlExecutionProvider" in available:
                providers.append("DmlExecutionProvider")
        providers.append("CPUExecutionProvider")

        self.app = FaceAnalysis(name=model_name, providers=providers)
        ctx_id = 0 if use_gpu else -1
        self.app.prepare(ctx_id=ctx_id, det_size=self.det_size)

    def _prepare_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, float]:
        """Downscale large frames to reduce CPU inference cost. Returns (frame, scale)."""
        height, width = frame.shape[:2]
        if width <= self.max_frame_width:
            return frame, 1.0

        scale = self.max_frame_width / width
        new_height = int(height * scale)
        resized = cv2.resize(
            frame,
            (self.max_frame_width, new_height),
            interpolation=cv2.INTER_LINEAR,
        )
        return resized, scale

    def _scale_bbox(self, bbox: List[float], scale: float = 1.0) -> List[float]:
        """Map bounding box coordinates back to the original frame size."""
        if scale == 1.0 or scale <= 0:
            return bbox
        inv = 1.0 / scale
        return [coord * inv for coord in bbox]

    def _scale_keypoints(self, kps: Optional[List[List[float]]], scale: float = 1.0) -> Optional[List[List[float]]]:
        if kps is None or scale == 1.0 or scale <= 0:
            return kps
        inv = 1.0 / scale
        return [[x * inv, y * inv] for x, y in kps]

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect all faces in a frame.

        Args:
            frame: Input image/frame (numpy array, BGR format).

        Returns:
            List of detected faces with bbox, confidence, keypoints, and embedding.
        """
        if frame is None or frame.size == 0:
            return []

        inference_frame, scale = self._prepare_frame(frame)

        try:
            with _onnx_inference_lock:
                faces = self.app.get(inference_frame)
        except Exception as e:
            print(f"Error during face detection: {e}")
            return []

        detections = []
        for face in faces:
            detection = {
                "bbox": self._scale_bbox(face.bbox.tolist(), scale),
                "confidence": float(face.det_score),
                "kps": self._scale_keypoints(
                    face.kps.tolist() if hasattr(face, "kps") else None,
                    scale
                ),
                "embedding": face.normed_embedding.astype(np.float32),
            }
            detections.append(detection)

        return detections

    def filter_by_confidence(
        self,
        detections: List[Dict[str, Any]],
        min_confidence: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Filter detections by confidence threshold."""
        return [d for d in detections if d["confidence"] >= min_confidence]

    def get_bounding_boxes(self, detections: List[Dict[str, Any]]) -> List[List[int]]:
        """Extract bounding boxes from detections."""
        return [d["bbox"] for d in detections]

    def get_embeddings(self, detections: List[Dict[str, Any]]) -> np.ndarray:
        """Extract embeddings from detections as (N, 512) array."""
        if not detections:
            return np.array([])
        return np.array([d["embedding"] for d in detections])

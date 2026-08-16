"""
Face detection module using InsightFace SCRFD.

Detects multiple faces in an image/frame and returns bounding boxes with confidence scores.
"""

import numpy as np
from insightface.app import FaceAnalysis
from typing import List, Tuple, Dict, Any


class FaceDetector:
    """Detects faces in images using InsightFace SCRFD model."""

    def __init__(self, use_gpu: bool = False, det_size: Tuple[int, int] = (640, 640)):
        """
        Initialize the face detector.

        Args:
            use_gpu: Whether to use GPU for inference (ctx_id >= 0). Defaults to CPU (-1).
            det_size: Detection model input size (width, height).
        """
        self.use_gpu = use_gpu
        self.det_size = det_size
        
        # Initialize InsightFace with SCRFD detector
        self.app = FaceAnalysis(name="buffalo_l")
        
        # Prepare with GPU/CPU context
        ctx_id = 0 if use_gpu else -1
        self.app.prepare(
            ctx_id=ctx_id,
            det_size=det_size
        )

    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect all faces in a frame.

        Args:
            frame: Input image/frame (numpy array, BGR format).

        Returns:
            List of detected faces with:
                - bbox: [x1, y1, x2, y2] bounding box coordinates
                - confidence: Detection confidence score (0-1)
                - kps: Keypoints (5-point landmark positions)
                - embedding: Face embedding (512-D ArcFace vector)
        """
        if frame is None or frame.size == 0:
            return []

        try:
            faces = self.app.get(frame)
        except Exception as e:
            print(f"Error during face detection: {e}")
            return []

        # Convert to standardized format
        detections = []
        for face in faces:
            detection = {
                "bbox": face.bbox.tolist(),  # [x1, y1, x2, y2]
                "confidence": float(face.det_score),  # Detection confidence
                "kps": face.kps.tolist() if hasattr(face, "kps") else None,  # Keypoints
                "embedding": face.normed_embedding.astype(np.float32),
            }
            detections.append(detection)

        return detections

    def filter_by_confidence(
        self, 
        detections: List[Dict[str, Any]], 
        min_confidence: float = 0.5
    ) -> List[Dict[str, Any]]:
        """
        Filter detections by confidence threshold.

        Args:
            detections: List of detections from detect()
            min_confidence: Minimum confidence score to keep.

        Returns:
            Filtered detections.
        """
        return [d for d in detections if d["confidence"] >= min_confidence]

    def get_bounding_boxes(self, detections: List[Dict[str, Any]]) -> List[List[int]]:
        """
        Extract bounding boxes from detections.

        Args:
            detections: List of detections from detect()

        Returns:
            List of [x1, y1, x2, y2] coordinates.
        """
        return [d["bbox"] for d in detections]

    def get_embeddings(self, detections: List[Dict[str, Any]]) -> np.ndarray:
        """
        Extract embeddings from detections.

        Args:
            detections: List of detections from detect()

        Returns:
            Array of shape (num_faces, 512) with normalized embeddings.
        """
        if not detections:
            return np.array([])
        
        return np.array([d["embedding"] for d in detections])

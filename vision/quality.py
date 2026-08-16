"""
Face quality assessment module.

Evaluates face quality based on factors such as:
- Face size/resolution
- Blur detection
- Pose (frontal-ness)
- Face confidence score
"""

import cv2
import numpy as np
from typing import Dict, Any, List


class FaceQualityAssessor:
    """Assesses the quality of detected faces for enrollment and recognition."""

    def __init__(
        self,
        min_face_size: int = 50,
        min_confidence: float = 0.7,
        max_blur_threshold: float = 100.0,
    ):
        """
        Initialize the quality assessor.

        Args:
            min_face_size: Minimum face width/height in pixels.
            min_confidence: Minimum detection confidence (0-1).
            max_blur_threshold: Maximum Laplacian variance (higher = less blur).
        """
        self.min_face_size = min_face_size
        self.min_confidence = min_confidence
        self.max_blur_threshold = max_blur_threshold

    def assess(
        self,
        frame: np.ndarray,
        detection: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Assess the quality of a detected face.

        Args:
            frame: Original image/frame (BGR).
            detection: Detection dict with 'bbox', 'confidence', etc.

        Returns:
            Quality assessment dict with:
                - quality_score: Overall score (0-1, higher is better)
                - is_good_quality: Boolean indicating if face meets thresholds
                - reasons: List of quality issues found
                - metrics: Dict with individual metric scores
        """
        reasons = []
        metrics = {}

        # 1. Check detection confidence
        confidence = detection.get("confidence", 0)
        metrics["confidence"] = confidence
        if confidence < self.min_confidence:
            reasons.append(f"Low detection confidence: {confidence:.2f}")

        # 2. Check face size
        bbox = detection.get("bbox", [0, 0, 0, 0])
        x1, y1, x2, y2 = [int(v) for v in bbox]
        face_width = x2 - x1
        face_height = y2 - y1
        face_size = min(face_width, face_height)
        metrics["face_size"] = face_size
        if face_size < self.min_face_size:
            reasons.append(f"Face too small: {face_size} < {self.min_face_size}")

        # 3. Check blur (Laplacian variance)
        try:
            # Crop face region
            face_roi = frame[max(0, y1) : min(frame.shape[0], y2),
                             max(0, x1) : min(frame.shape[1], x2)]
            
            if face_roi.size > 0:
                gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
                laplacian = cv2.Laplacian(gray, cv2.CV_64F)
                blur_score = laplacian.var()
                metrics["blur_score"] = blur_score
                
                if blur_score < self.max_blur_threshold:
                    reasons.append(f"Face too blurry: {blur_score:.1f}")
            else:
                metrics["blur_score"] = 0
                reasons.append("Face region out of bounds")
        except Exception as e:
            metrics["blur_score"] = -1
            reasons.append(f"Blur assessment failed: {str(e)}")

        # 4. Check pose (frontal-ness) using angle deviation
        # InsightFace provides pose angles; estimate from keypoints if available
        kps = detection.get("kps")
        if kps is not None and len(kps) >= 2:
            pose_score = self._estimate_frontality(kps)
            metrics["pose_score"] = pose_score
            if pose_score < 0.6:
                reasons.append(f"Poor frontal pose: {pose_score:.2f}")
        else:
            metrics["pose_score"] = 1.0  # Assume frontal if no keypoints

        # Calculate overall quality score
        quality_score = (
            min(confidence / self.min_confidence, 1.0) * 0.3 +
            min(face_size / self.min_face_size, 1.0) * 0.3 +
            min(metrics.get("blur_score", 0) / self.max_blur_threshold, 1.0) * 0.2 +
            metrics.get("pose_score", 1.0) * 0.2
        )
        quality_score = max(0, min(quality_score, 1.0))

        is_good_quality = len(reasons) == 0

        return {
            "quality_score": float(quality_score),
            "is_good_quality": is_good_quality,
            "reasons": reasons,
            "metrics": metrics,
        }

    def filter_faces(
        self,
        frame: np.ndarray,
        detections: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Filter detections by quality and return good and bad faces.

        Args:
            frame: Original image/frame.
            detections: List of detections from FaceDetector.

        Returns:
            Dict with:
                - good_faces: Detections that pass quality checks
                - bad_faces: Detections that fail quality checks
                - assessments: Full quality assessment for all faces
        """
        good_faces = []
        bad_faces = []
        assessments = []

        for detection in detections:
            assessment = self.assess(frame, detection)
            assessment["detection"] = detection
            assessments.append(assessment)

            if assessment["is_good_quality"]:
                good_faces.append(detection)
            else:
                bad_faces.append(detection)

        return {
            "good_faces": good_faces,
            "bad_faces": bad_faces,
            "assessments": assessments,
        }

    @staticmethod
    def _estimate_frontality(keypoints: List[List[float]]) -> float:
        """
        Estimate how frontal a face is based on 5-point keypoints.

        Args:
            keypoints: List of [x, y] coordinates for 5 landmarks.

        Returns:
            Frontal score (0-1, 1.0 = perfectly frontal).
        """
        if len(keypoints) < 5:
            return 1.0

        # Eyes, nose, mouth corners
        # InsightFace keypoints: [left_eye, right_eye, nose, left_mouth, right_mouth]
        left_eye = np.array(keypoints[0])
        right_eye = np.array(keypoints[1])
        nose = np.array(keypoints[2])

        # Calculate eye-nose symmetry
        eye_center = (left_eye + right_eye) / 2
        nose_to_eye_x = abs(nose[0] - eye_center[0])
        eye_dist = np.linalg.norm(right_eye - left_eye)

        # Normalized asymmetry (0 = symmetric, 1 = very asymmetric)
        if eye_dist > 0:
            asymmetry = nose_to_eye_x / eye_dist
            frontal_score = max(0, 1.0 - asymmetry)
        else:
            frontal_score = 1.0

        return float(frontal_score)

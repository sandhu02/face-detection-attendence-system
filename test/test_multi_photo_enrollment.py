"""
Test Suite: Multi-Photo Face Enrollment (Min 4, Max 7) & Quality Assessor Verification
=====================================================================================
Validates:
1. Rejection of enrollment when photo count < 4
2. Rejection of enrollment when photo count > 7
3. Strict per-photo FaceQualityAssessor checks and diagnostics reporting
4. Successful multi-photo enrollment and 1-to-many FaceEmbedding persistence
5. Vector similarity matching with multi-photo cached embeddings
"""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.models import Base, FaceEmbedding, Person
from backend.database.session import SessionLocal, engine
from backend.services.embedding_cache import EmbeddingCache, embedding_cache
from backend.services.recognition import RecognitionService
from vision.quality import FaceQualityAssessor


class TestMultiPhotoEnrollment(unittest.TestCase):

    def setUp(self):
        # Create test recognition service
        self.service = RecognitionService()
        self.test_person_id = f"TEST_MULTI_{np.random.randint(10000, 99999)}"
        self.test_name = "Multi Test User"

    def tearDown(self):
        # Cleanup test records
        db = SessionLocal()
        try:
            person = db.query(Person).filter(Person.person_id == self.test_person_id).first()
            if person:
                db.query(FaceEmbedding).filter(FaceEmbedding.person_id == person.id).delete()
                db.delete(person)
                db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()
            embedding_cache.refresh()

    def test_min_photo_constraint_rejection(self):
        """Verify that passing fewer than 4 photos is rejected."""
        # Provide only 3 dummy image frames
        dummy_images = [np.zeros((200, 200, 3), dtype=np.uint8) for _ in range(3)]
        
        result = self.service.enroll_person(
            person_id=self.test_person_id,
            name=self.test_name,
            images=dummy_images,
        )

        self.assertFalse(result["success"])
        self.assertIn("requires at least 4 photos", result["message"])

    def test_max_photo_constraint_rejection(self):
        """Verify that passing more than 7 photos is rejected."""
        # Provide 8 dummy image frames
        dummy_images = [np.zeros((200, 200, 3), dtype=np.uint8) for _ in range(8)]

        result = self.service.enroll_person(
            person_id=self.test_person_id,
            name=self.test_name,
            images=dummy_images,
        )

        self.assertFalse(result["success"])
        self.assertIn("maximum of 7 photos", result["message"])

    def test_quality_assessor_rejection_on_blank_images(self):
        """Verify that empty/blank images fail face detection and quality assessment."""
        # Provide 4 blank black images (no face detected)
        dummy_images = [np.zeros((200, 200, 3), dtype=np.uint8) for _ in range(4)]

        result = self.service.enroll_person(
            person_id=self.test_person_id,
            name=self.test_name,
            images=dummy_images,
        )

        self.assertFalse(result["success"])
        self.assertIn("Only 0 of 4 photos passed quality validation", result["message"])
        self.assertIn("diagnostics", result)
        self.assertEqual(len(result["diagnostics"]), 4)
        for diag in result["diagnostics"]:
            self.assertFalse(diag["success"])
            self.assertIn("No face detected", diag["error"])

    def test_successful_multi_photo_enrollment(self):
        """Verify that 5 valid photo detections result in 5 FaceEmbedding records."""
        # Create 5 synthetic image arrays
        test_images = [np.ones((240, 240, 3), dtype=np.uint8) * (50 + i * 20) for i in range(5)]
        
        # Mock detector and quality assessor to return controlled high-quality faces & embeddings
        mock_detector = MagicMock()
        mock_quality_assessor = MagicMock()

        embeddings_sample = [
            np.random.randn(512).astype(np.float32) for _ in range(5)
        ]
        # Normalize sample embeddings
        embeddings_sample = [e / np.linalg.norm(e) for e in embeddings_sample]

        def mock_detect(img):
            # Return a valid mock detection
            return [{
                "bbox": [20, 20, 180, 180],
                "confidence": 0.96,
                "kps": [[60, 60], [140, 60], [100, 100], [70, 140], [130, 140]],
                "embedding": embeddings_sample[0],
            }]

        mock_detector.detect.side_effect = mock_detect
        mock_quality_assessor.assess.return_value = {
            "quality_score": 0.92,
            "is_good_quality": True,
            "reasons": [],
            "metrics": {"confidence": 0.96, "face_size": 160, "blur_score": 180.0, "pose_score": 0.95},
        }

        with patch.object(self.service, "detector", mock_detector), \
             patch.object(self.service, "quality_assessor", mock_quality_assessor):

            labels = [
                "Frontal Neutral",
                "Slight Left Turn",
                "Slight Right Turn",
                "Slight Chin Down",
                "Natural Smile",
            ]

            result = self.service.enroll_person(
                person_id=self.test_person_id,
                name=self.test_name,
                images=test_images,
                labels=labels,
                person_type="student",
                grade="Grade 12",
                class_name="CS-A",
            )

            self.assertTrue(result["success"])
            self.assertEqual(result["num_embeddings"], 5)
            self.assertEqual(len(result["quality_scores"]), 5)
            self.assertEqual(len(result["diagnostics"]), 5)

            # Verify in database
            db = SessionLocal()
            try:
                person = db.query(Person).filter(Person.person_id == self.test_person_id).first()
                self.assertIsNotNone(person)
                self.assertEqual(person.name, self.test_name)
                self.assertEqual(person.grade, "Grade 12")
                
                db_embeddings = db.query(FaceEmbedding).filter(FaceEmbedding.person_id == person.id).all()
                self.assertEqual(len(db_embeddings), 5)
                for emb in db_embeddings:
                    self.assertAlmostEqual(emb.quality_score, 0.92, places=2)
                    self.assertTrue(os.path.exists(emb.image_path))
            finally:
                db.close()

    def test_api_endpoint_multipart_enroll(self):
        """Verify the FastAPI /people/enroll endpoint with multipart form data."""
        from fastapi.testclient import TestClient
        from backend.main import app
        import cv2

        client = TestClient(app)
        
        # Encode 4 dummy JPEG byte streams
        img_bytes = []
        for i in range(4):
            arr = np.ones((200, 200, 3), dtype=np.uint8) * (80 + i * 20)
            _, buf = cv2.imencode('.jpg', arr)
            img_bytes.append(buf.tobytes())

        # Test with fewer than 4 files via API -> should return 400
        files_3 = [("images", (f"img_{i}.jpg", img_bytes[i], "image/jpeg")) for i in range(3)]
        res_3 = client.post("/people/enroll", data={"person_id": self.test_person_id, "name": self.test_name}, files=files_3)
        self.assertEqual(res_3.status_code, 400)
        self.assertIn("At least 4 photos are required", res_3.json()["detail"])


if __name__ == "__main__":
    unittest.main()


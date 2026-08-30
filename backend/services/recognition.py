import os
import cv2
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime

from backend.database.models import Person, FaceEmbedding, Observation
from backend.database.session import SessionLocal
from backend.services.embedding_cache import embedding_cache
from vision.detector import FaceDetector
from vision.quality import FaceQualityAssessor
from config.URLs import (
    ENROLLMENT_PHOTO_PATH,
    MIN_ENROLLMENT_QUALITY,
    MIN_FACE_CONFIDENCE,
    MIN_FACE_SIZE,
    RECOGNITION_THRESHOLD,
    USE_GPU,
)


class RecognitionService:
    """Service for face enrollment and recognition."""

    def __init__(self, use_gpu: bool = USE_GPU):
        self.detector = FaceDetector(use_gpu=use_gpu)
        self.quality_assessor = FaceQualityAssessor(min_face_size=MIN_FACE_SIZE)
        self.recognition_threshold = RECOGNITION_THRESHOLD
        self.embedding_cache = embedding_cache

    def enroll_person(
        self,
        person_id: str,
        name: str,
        image: np.ndarray,
        person_type: str = "student",
        department: Optional[str] = None,
        admission_number: Optional[str] = None,
        gender: Optional[str] = None,
        grade: Optional[str] = None,
        class_name: Optional[str] = None,
        section: Optional[str] = None,
        academic_session: Optional[str] = None,
        status: Optional[str] = None,
        assigned_entrance_policy: Optional[str] = None,
        employee_id: Optional[str] = None,
        designation: Optional[str] = None,
        shift: Optional[str] = None,
        grace_period: Optional[int] = None,
        joining_date: Optional[datetime] = None,
    ) -> Dict:
        """Enroll a new person with a face image."""
        db = SessionLocal()

        try:
            detections = self.detector.detect(image)
            if not detections:
                return {
                    "success": False,
                    "message": "No face detected in enrollment image",
                }

            detection = max(
                detections,
                key=lambda d: (d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1]),
            )

            assessment = self.quality_assessor.assess(image, detection)
            quality_score = assessment["quality_score"]

            if quality_score < MIN_ENROLLMENT_QUALITY:
                return {
                    "success": False,
                    "message": (
                        f"Image quality too low ({quality_score:.2f} < "
                        f"{MIN_ENROLLMENT_QUALITY}). Issues: "
                        f"{', '.join(assessment['reasons'])}"
                    ),
                    "quality_score": quality_score,
                }

            embedding = detection["embedding"]
            if embedding is None:
                return {
                    "success": False,
                    "message": "Failed to generate face embedding",
                }

            import re
            safe_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', person_id)
            folder = os.path.join(ENROLLMENT_PHOTO_PATH, safe_id)
            os.makedirs(folder, exist_ok=True)

            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            image_path = os.path.join(folder, f"enrollment_{timestamp}.jpg")
            cv2.imwrite(image_path, image)

            existing_person = (
                db.query(Person)
                .filter(Person.person_id == person_id)
                .first()
            )

            if existing_person:
                existing_person.name = name
                existing_person.person_type = person_type
                existing_person.department = department
                # Student fields
                existing_person.admission_number = admission_number
                existing_person.gender = gender
                existing_person.grade = grade
                existing_person.class_name = class_name
                existing_person.section = section
                existing_person.academic_session = academic_session
                existing_person.status = status
                existing_person.assigned_entrance_policy = assigned_entrance_policy
                # Employee fields
                existing_person.employee_id = employee_id
                existing_person.designation = designation
                existing_person.shift = shift
                existing_person.grace_period = grace_period
                existing_person.joining_date = joining_date
            else:
                existing_person = Person(
                    person_id=person_id,
                    name=name,
                    person_type=person_type,
                    department=department,
                    # Student specific fields
                    admission_number=admission_number,
                    gender=gender,
                    grade=grade,
                    class_name=class_name,
                    section=section,
                    academic_session=academic_session,
                    status=status,
                    assigned_entrance_policy=assigned_entrance_policy,
                    # Employee specific fields
                    employee_id=employee_id,
                    designation=designation,
                    shift=shift,
                    grace_period=grace_period,
                    joining_date=joining_date,
                )
                db.add(existing_person)

            db.flush()

            face_embedding = FaceEmbedding(
                person_id=existing_person.id,
                embedding=embedding.tolist(),
                quality_score=quality_score,
                image_path=image_path,
            )
            db.add(face_embedding)
            db.commit()

            self.embedding_cache.refresh()

            return {
                "success": True,
                "message": "Person enrolled successfully",
                "person_id": person_id,
                "quality_score": quality_score,
                "embedding_size": len(embedding),
            }

        except Exception as e:
            db.rollback()
            return {
                "success": False,
                "message": f"Enrollment failed: {str(e)}",
            }
        finally:
            db.close()

    def recognize_person(
        self,
        image: np.ndarray,
        confidence_threshold: Optional[float] = None,
    ) -> Dict:
        """Recognize a person from an image."""
        threshold = confidence_threshold or self.recognition_threshold

        try:
            detections = self.detector.detect(image)
            if not detections:
                return {
                    "success": True,
                    "detections": [],
                    "is_unknown": True,
                    "person_id": None,
                    "name": None,
                    "confidence": 0.0,
                }

            detections = self.detector.filter_by_confidence(
                detections,
                min_confidence=MIN_FACE_CONFIDENCE,
            )

            if not detections:
                return {
                    "success": True,
                    "detections": [],
                    "is_unknown": True,
                    "person_id": None,
                    "name": None,
                    "confidence": 0.0,
                }

            embeddings = np.array(
                [d["embedding"] for d in detections],
                dtype=np.float32,
            )
            matches = self.embedding_cache.match_batch(embeddings, threshold=threshold)

            results = []
            for match in matches:
                if match["is_recognized"]:
                    results.append(
                        {
                            "person_id": match["person_id"],
                            "name": match["name"],
                            "confidence": match["confidence"],
                            "is_unknown": False,
                        }
                    )
                else:
                    results.append(
                        {
                            "person_id": None,
                            "name": None,
                            "confidence": match["confidence"],
                            "is_unknown": True,
                        }
                    )

            if results:
                best_result = max(results, key=lambda r: r["confidence"])
                best_result["success"] = True
                best_result["detections"] = len(detections)
                return best_result

            return {
                "success": True,
                "person_id": None,
                "name": None,
                "confidence": 0.0,
                "is_unknown": True,
                "detections": len(detections),
            }

        except Exception as e:
            return {
                "success": False,
                "message": f"Recognition failed: {str(e)}",
                "person_id": None,
                "name": None,
                "confidence": 0.0,
                "is_unknown": True,
            }

    def log_observation(
        self,
        camera_id: int,
        embedding: np.ndarray,
        confidence: float,
        quality_score: Optional[float] = None,
        person_id: Optional[int] = None,
        is_unknown: bool = False,
        snapshot_path: Optional[str] = None,
    ) -> Optional[int]:
        """Log a face observation to the database."""
        db = SessionLocal()

        try:
            observation = Observation(
                camera_id=camera_id,
                person_id=person_id,
                embedding=embedding.tolist(),
                confidence=confidence,
                quality_score=quality_score,
                snapshot_path=snapshot_path,
                is_unknown=is_unknown,
            )
            db.add(observation)
            db.commit()
            return observation.id
        except Exception as e:
            db.rollback()
            print(f"Error logging observation: {e}")
            return None
        finally:
            db.close()

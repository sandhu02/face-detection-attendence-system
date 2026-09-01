import os
import cv2
import numpy as np
from typing import Dict, List, Optional, Union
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
        images: Union[List[np.ndarray], np.ndarray],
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
        labels: Optional[List[str]] = None,
    ) -> Dict:
        """
        Enroll a new person with multiple face images (minimum 4, maximum 7).
        Runs FaceQualityAssessor on each image before creating face embeddings.
        """
        if isinstance(images, np.ndarray):
            images = [images]
        elif not isinstance(images, list):
            return {
                "success": False,
                "message": "Invalid images input: expected list of image arrays.",
            }

        num_images = len(images)
        if num_images < 4:
            return {
                "success": False,
                "message": f"Multi-photo enrollment requires at least 4 photos (received {num_images}).",
            }
        if num_images > 7:
            return {
                "success": False,
                "message": f"Multi-photo enrollment allows a maximum of 7 photos (received {num_images}).",
            }

        default_labels = [
            "Frontal Neutral",
            "Left Turn (~15°)",
            "Right Turn (~15°)",
            "Chin Down (~10°)",
            "Chin Up (~10°)",
            "Smile / Expression",
            "Alternate / Glasses",
        ]

        # Step 1: Quality check and feature extraction on every image
        validated_items = []
        diagnostics = []

        for idx, img in enumerate(images):
            label = (
                labels[idx]
                if labels and idx < len(labels)
                else (default_labels[idx] if idx < len(default_labels) else f"Photo {idx+1}")
            )

            if img is None or not isinstance(img, np.ndarray) or img.size == 0:
                diagnostics.append({
                    "index": idx + 1,
                    "label": label,
                    "success": False,
                    "error": "Invalid or empty image data",
                })
                continue

            detections = self.detector.detect(img)
            if not detections:
                diagnostics.append({
                    "index": idx + 1,
                    "label": label,
                    "success": False,
                    "error": "No face detected in image",
                })
                continue

            # Pick largest detected face
            detection = max(
                detections,
                key=lambda d: (d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1]),
            )

            # Strict Face Quality Assessment
            assessment = self.quality_assessor.assess(img, detection)
            quality_score = assessment["quality_score"]

            if quality_score < MIN_ENROLLMENT_QUALITY:
                issues = ", ".join(assessment["reasons"]) if assessment["reasons"] else "Below quality threshold"
                diagnostics.append({
                    "index": idx + 1,
                    "label": label,
                    "success": False,
                    "quality_score": round(quality_score, 3),
                    "error": f"Quality too low ({quality_score:.2f} < {MIN_ENROLLMENT_QUALITY}). Issues: {issues}",
                })
                continue

            embedding = detection.get("embedding")
            if embedding is None:
                diagnostics.append({
                    "index": idx + 1,
                    "label": label,
                    "success": False,
                    "quality_score": round(quality_score, 3),
                    "error": "Failed to extract ArcFace embedding",
                })
                continue

            validated_items.append({
                "index": idx + 1,
                "label": label,
                "image": img,
                "embedding": embedding,
                "quality_score": quality_score,
            })
            diagnostics.append({
                "index": idx + 1,
                "label": label,
                "success": True,
                "quality_score": round(quality_score, 3),
            })

        if len(validated_items) < 4:
            failed_reasons = []
            for d in diagnostics:
                if not d.get("success"):
                    d_label = d.get("label") or f"Photo {d.get('index', '?')}"
                    d_err = d.get("error", "Quality issue")
                    failed_reasons.append(f"[{d_label}]: {d_err}")
            return {
                "success": False,
                "message": (
                    f"Only {len(validated_items)} of {num_images} photos passed quality validation "
                    f"(minimum 4 required). Issues:\n" + "\n".join(failed_reasons)
                ),
                "diagnostics": diagnostics,
            }

        # Step 2: Database transaction & file persistence
        db = SessionLocal()
        try:
            import re
            safe_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', person_id)
            folder = os.path.join(ENROLLMENT_PHOTO_PATH, safe_id)
            os.makedirs(folder, exist_ok=True)
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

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

            # Save each validated image and add FaceEmbedding record
            enrolled_embeddings = []
            for item in validated_items:
                image_filename = f"enrollment_{timestamp}_{item['index']}.jpg"
                image_path = os.path.join(folder, image_filename)
                cv2.imwrite(image_path, item["image"])

                face_embedding = FaceEmbedding(
                    person_id=existing_person.id,
                    embedding=item["embedding"].tolist(),
                    quality_score=item["quality_score"],
                    image_path=image_path,
                )
                db.add(face_embedding)
                enrolled_embeddings.append(face_embedding)

            db.commit()

            # Invalidate and reload embedding cache
            self.embedding_cache.refresh()

            return {
                "success": True,
                "message": f"Successfully enrolled {name} ({person_id}) with {len(enrolled_embeddings)} face embeddings.",
                "person_id": person_id,
                "name": name,
                "num_embeddings": len(enrolled_embeddings),
                "quality_scores": [round(item["quality_score"], 3) for item in validated_items],
                "diagnostics": diagnostics,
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

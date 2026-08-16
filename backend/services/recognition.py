import os
import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime

from backend.database.models import Person, FaceEmbedding, Observation, CameraStream
from backend.database.session import SessionLocal
from vision.recognizer import FaceRecognizer
from vision.detector import FaceDetector
from vision.quality import FaceQualityAssessor
from config.URLs import (
    ENROLLMENT_PHOTO_PATH,
    UNKNOWN_SNAPSHOT_PATH,
    RECOGNITION_THRESHOLD,
    MIN_ENROLLMENT_QUALITY,
    MIN_FACE_CONFIDENCE,
)


class RecognitionService:
    """Service for face enrollment and recognition."""

    def __init__(self, use_gpu: bool = False):
        """
        Initialize the recognition service.

        Args:
            use_gpu: Whether to use GPU for inference.
        """
        self.recognizer = FaceRecognizer()
        self.detector = FaceDetector(use_gpu=use_gpu)
        self.quality_assessor = FaceQualityAssessor()
        self.recognition_threshold = RECOGNITION_THRESHOLD

    def enroll_person(
        self,
        person_id: str,
        name: str,
        image: np.ndarray,
        person_type: str = "student",
        department: Optional[str] = None,
    ) -> Dict:
        """
        Enroll a new person with a face image.

        Args:
            person_id: Unique person ID (e.g., student number).
            name: Person's full name.
            image: Enrollment image (BGR numpy array).
            person_type: Type of person (student/teacher/staff).
            department: Department/program name.

        Returns:
            Dict with enrollment result containing:
                - success: Boolean
                - message: Status message
                - person_id: Person's ID
                - quality_score: Image quality score
                - embedding_size: Size of generated embedding
        """
        db = SessionLocal()
        
        try:
            # Assess image quality
            detections = self.detector.detect(image)
            if not detections:
                return {
                    "success": False,
                    "message": "No face detected in enrollment image",
                }

            # Use the largest face detected
            detection = max(
                detections,
                key=lambda d: (d["bbox"][2] - d["bbox"][0]) * (d["bbox"][3] - d["bbox"][1])
            )

            assessment = self.quality_assessor.assess(image, detection)
            quality_score = assessment["quality_score"]

            if quality_score < MIN_ENROLLMENT_QUALITY:
                return {
                    "success": False,
                    "message": f"Image quality too low ({quality_score:.2f} < {MIN_ENROLLMENT_QUALITY}). Issues: {', '.join(assessment['reasons'])}",
                    "quality_score": quality_score,
                }

            # Get embedding
            embedding = detection["embedding"]
            if embedding is None:
                return {
                    "success": False,
                    "message": "Failed to generate face embedding",
                }

            # Save enrollment photo
            folder = os.path.join(ENROLLMENT_PHOTO_PATH, person_id)
            os.makedirs(folder, exist_ok=True)

            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            image_path = os.path.join(folder, f"enrollment_{timestamp}.jpg")
            cv2.imwrite(image_path, image)

            # Check if person already exists
            existing_person = (
                db.query(Person)
                .filter(Person.person_id == person_id)
                .first()
            )

            if existing_person:
                # Update existing person info
                existing_person.name = name
                existing_person.person_type = person_type
                existing_person.department = department
            else:
                # Create new person
                existing_person = Person(
                    person_id=person_id,
                    name=name,
                    person_type=person_type,
                    department=department,
                )
                db.add(existing_person)

            db.flush()  # Ensure person is saved so we have an ID

            # Add face embedding
            face_embedding = FaceEmbedding(
                person_id=existing_person.id,
                embedding=embedding.tolist(),  # pgvector expects list
                quality_score=quality_score,
                image_path=image_path,
            )
            db.add(face_embedding)

            db.commit()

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
        """
        Recognize a person from an image.

        Args:
            image: Input image (BGR numpy array).
            confidence_threshold: Override default recognition threshold.

        Returns:
            Dict with recognition result containing:
                - success: Boolean
                - person_id: Recognized person ID (or None if unknown)
                - name: Recognized person name (or None if unknown)
                - confidence: Similarity score (0-1)
                - is_unknown: Whether person is unknown
                - detections: List of all detections in image
        """
        threshold = confidence_threshold or self.recognition_threshold
        db = SessionLocal()

        try:
            # Detect all faces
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

            # Filter by confidence
            detections = self.detector.filter_by_confidence(
                detections,
                min_confidence=MIN_FACE_CONFIDENCE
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

            # Process each detection
            results = []
            for detection in detections:
                embedding = detection["embedding"]
                
                # Query similar embeddings from database
                query_result = db.query(
                    FaceEmbedding,
                    Person
                ).join(
                    Person,
                    FaceEmbedding.person_id == Person.id
                ).all()

                best_match = None
                best_similarity = 0

                for face_emb, person in query_result:
                    # Calculate similarity
                    similarity = self._calculate_similarity(
                        embedding,
                        np.array(face_emb.embedding)
                    )
                    
                    if similarity > best_similarity:
                        best_similarity = similarity
                        best_match = person

                if best_match and best_similarity >= threshold:
                    results.append({
                        "person_id": best_match.person_id,
                        "name": best_match.name,
                        "confidence": float(best_similarity),
                        "is_unknown": False,
                    })
                else:
                    results.append({
                        "person_id": None,
                        "name": None,
                        "confidence": float(best_similarity) if best_match else 0.0,
                        "is_unknown": True,
                    })

            # Return the best result (highest confidence)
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
        finally:
            db.close()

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
        """
        Log a face observation to the database.

        Args:
            camera_id: ID of the camera.
            embedding: Face embedding.
            confidence: Detection confidence.
            quality_score: Face quality score.
            person_id: Recognized person ID (or None if unknown).
            is_unknown: Whether this is an unknown face.
            snapshot_path: Path to saved snapshot.

        Returns:
            Observation ID if successful, None otherwise.
        """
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

    @staticmethod
    def _calculate_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two normalized embeddings.

        Args:
            embedding1: First embedding.
            embedding2: Second embedding.

        Returns:
            Similarity score (0-1).
        """
        return float(np.dot(embedding1, embedding2))

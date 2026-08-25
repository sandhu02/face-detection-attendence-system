"""
Real-time camera processing with face detection, recognition, and tracking.
Shows enrolled people names and logs observations to the database.
"""

import os
import queue
import threading
import cv2
import logging
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Optional, Union
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file (check root and backend/)
vision_dir = Path(__file__).resolve().parent
load_dotenv(dotenv_path=vision_dir.parent / ".env")
load_dotenv(dotenv_path=vision_dir.parent / "backend" / ".env")

from vision.detector import FaceDetector
from vision.quality import FaceQualityAssessor
from vision.tracker import FaceTracker
from backend.database.models import CameraStream, Observation
from backend.database.session import SessionLocal
from backend.services.embedding_cache import embedding_cache
from config.URLs import (
    CAMERA_CONFIGS,
    DISPLAY_HEIGHT,
    DISPLAY_WIDTH,
    FRAME_SKIP_INTERVAL,
    MIN_FACE_CONFIDENCE,
    MIN_FACE_SIZE,
    OBSERVATION_COOLDOWN_SECONDS,
    RECOGNITION_THRESHOLD,
    USE_GPU,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"


class FrameCaptureThread(threading.Thread):
    """Read camera frames in a background thread and keep only recent frames."""

    def __init__(self, rtsp_url: str, camera_name: str, max_queue_size: int = 2):
        super().__init__(daemon=True)
        self.rtsp_url = rtsp_url
        self.camera_name = camera_name
        self.max_queue_size = max_queue_size
        self.frame_queue = queue.Queue(maxsize=max_queue_size)
        self.stop_event = threading.Event()
        self.is_simulated = False
        self.cap = None

        try:
            if isinstance(rtsp_url, int):
                self.cap = cv2.VideoCapture(rtsp_url)
            else:
                self.cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
                
            if not self.cap or not self.cap.isOpened():
                logger.warning("Could not open camera stream %s. Falling back to Simulation Mode.", rtsp_url)
                self.is_simulated = True
        except Exception as e:
            logger.warning("Exception opening camera stream: %s. Falling back to Simulation Mode.", e)
            self.is_simulated = True

    def run(self):
        """Continuously read frames or generate simulation frames."""
        import time
        import random
        
        sim_width, sim_height = 640, 480
        frame_idx = 0
        
        while not self.stop_event.is_set():
            if not self.is_simulated and self.cap:
                ret, frame = self.cap.read()
                if not ret:
                    logger.warning("Failed to read frame from camera stream. Switching to Simulation Mode.")
                    self.is_simulated = True
                    continue
            else:
                # Generate a simulated frame
                # Create a dark navy/grey background
                frame = np.zeros((sim_height, sim_width, 3), dtype=np.uint8)
                
                # Draw grid lines to make it look like a camera system
                for y in range(0, sim_height, 40):
                    cv2.line(frame, (0, y), (sim_width, y), (30, 30, 35), 1)
                for x in range(0, sim_width, 40):
                    cv2.line(frame, (x, 0), (x, sim_height), (30, 30, 35), 1)
                
                # Draw a UI circle in the center
                center = (sim_width // 2, sim_height // 2)
                radius = 120 + int(5 * np.sin(frame_idx * 0.1))
                cv2.circle(frame, center, radius, (40, 40, 50), 2)
                cv2.circle(frame, center, 4, (0, 255, 0), -1)
                
                # Blinking REC dot
                if (frame_idx // 15) % 2 == 0:
                    cv2.circle(frame, (30, 30), 8, (0, 0, 255), -1)
                    cv2.putText(frame, "REC", (45, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                else:
                    cv2.putText(frame, "REC", (45, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 100), 2)
                
                # Display status text
                cv2.putText(frame, f"FEED: {self.camera_name} (SIMULATED)", (30, sim_height - 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (232, 185, 35), 2)
                cv2.putText(frame, f"TIME: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", (30, sim_height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                # Generate mock scanning overlay lines
                scan_y = (frame_idx * 3) % sim_height
                cv2.line(frame, (0, scan_y), (sim_width, scan_y), (100, 100, 100), 1)
                
                # Every 250 frames, simulate a person detection by injecting a mock box
                cycle = frame_idx % 250
                if 50 <= cycle <= 150:
                    box_x = 220 + int(20 * np.sin(cycle * 0.05))
                    box_y = 150 + int(10 * np.cos(cycle * 0.05))
                    cv2.rectangle(frame, (box_x, box_y), (box_x + 160, box_y + 200), (0, 255, 0), 2)
                    
                    # Target reticle corners
                    cv2.line(frame, (box_x, box_y), (box_x + 20, box_y), (0, 255, 0), 3)
                    cv2.line(frame, (box_x, box_y), (box_x, box_y + 20), (0, 255, 0), 3)
                    cv2.line(frame, (box_x + 160, box_y), (box_x + 140, box_y), (0, 255, 0), 3)
                    cv2.line(frame, (box_x + 160, box_y), (box_x + 160, box_y + 20), (0, 255, 0), 3)
                    
                    cv2.putText(frame, "Muhammad Ali (98%)", (box_x, box_y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                
                frame_idx += 1
                time.sleep(0.033) # 30 FPS
            
            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass
                self.frame_queue.put_nowait(frame)

        if not self.is_simulated and self.cap:
            self.cap.release()

    def get_frame(self, timeout: float = 0.1):
        """Get the next available frame or return None if no frame arrives."""
        try:
            return self.frame_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop(self):
        """Signal the capture thread to stop."""
        self.stop_event.set()
        if not self.is_simulated and self.cap:
            self.cap.release()


class CameraProcessor:
    """Process camera stream with face detection and recognition."""

    def __init__(self, camera_name: str, rtsp_url):
        self.camera_name = camera_name
        self.rtsp_url = rtsp_url

        self.detector = FaceDetector(use_gpu=USE_GPU)
        self.quality_assessor = FaceQualityAssessor(min_face_size=MIN_FACE_SIZE)
        self.tracker = FaceTracker()
        self.embedding_cache = embedding_cache

        self.frame_count = 0
        self.processed_count = 0
        self.detection_count = 0
        self.recognition_count = 0

        # Dedup observation logging: person_db_id -> last logged time
        self._observation_cooldown: Dict[Union[int, str], datetime] = {}
        self._observation_cooldown_seconds = OBSERVATION_COOLDOWN_SECONDS

        self.camera_id = self._get_camera_id()
        self.embedding_cache.refresh()

    def _get_camera_id(self):
        """Get or create camera in database."""
        db = SessionLocal()
        try:
            camera = db.query(CameraStream).filter_by(
                camera_name=self.camera_name
            ).first()

            if not camera:
                source_str = (
                    str(self.rtsp_url) if isinstance(self.rtsp_url, int) else self.rtsp_url
                )
                camera = CameraStream(
                    camera_name=self.camera_name,
                    rtsp_url=source_str,
                    location=self.camera_name,
                    is_active=True,
                )
                db.add(camera)
                db.commit()
                db.refresh(camera)
                logger.info("Registered camera: %s", self.camera_name)

            return camera.id
        finally:
            db.close()

    def _should_log_observation(self, person_db_id: Optional[int], is_unknown: bool) -> bool:
        """Rate-limit observation inserts to avoid flooding the database."""
        key: Union[int, str] = person_db_id if person_db_id is not None else "unknown"
        now = datetime.utcnow()
        last_logged = self._observation_cooldown.get(key)

        if last_logged and (now - last_logged) < timedelta(
            seconds=self._observation_cooldown_seconds
        ):
            return False

        self._observation_cooldown[key] = now
        return True

    def log_observation(
        self,
        embedding,
        person_db_id,
        confidence,
        quality_score,
        face_crop=None,
        is_unknown=False,
    ):
        """Log face observation to database, save face crop, and record attendance."""
        db = SessionLocal()
        try:
            observation = Observation(
                camera_id=self.camera_id,
                person_id=person_db_id if not is_unknown else None,
                embedding=embedding.tolist(),
                confidence=confidence,
                quality_score=quality_score,
                is_unknown=is_unknown,
                observed_at=datetime.utcnow(),
            )
            db.add(observation)
            db.commit()
            db.refresh(observation)

            # 1. Save face crop if available
            if face_crop is not None and face_crop.size > 0:
                try:
                    from config.URLs import STORAGE_PATH, UNKNOWN_SNAPSHOT_PATH, OBSERVATION_SNAPSHOT_PATH
                    folder = UNKNOWN_SNAPSHOT_PATH if is_unknown else OBSERVATION_SNAPSHOT_PATH
                    os.makedirs(folder, exist_ok=True)
                    snapshot_filename = f"obs_{observation.id}.jpg"
                    full_path = os.path.join(folder, snapshot_filename)
                    cv2.imwrite(full_path, face_crop)
                    
                    folder_name = "unknown" if is_unknown else "observations"
                    observation.snapshot_path = f"/storage/{folder_name}/{snapshot_filename}"
                    db.commit()
                except Exception as ex:
                    logger.error("Failed to save observation snapshot image: %s", ex)

            # 2. Automatically log attendance if this is a recognized person
            if not is_unknown and person_db_id is not None:
                from backend.database.models import Attendance
                today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
                today_end = today_start + timedelta(days=1)
                
                existing = db.query(Attendance).filter(
                    Attendance.person_id == person_db_id,
                    Attendance.first_entry_time >= today_start,
                    Attendance.first_entry_time < today_end,
                ).first()
                
                if not existing:
                    attendance = Attendance(
                        person_id=person_db_id,
                        camera_id=self.camera_id,
                        first_observation_id=observation.id,
                        first_entry_time=observation.observed_at,
                        is_confirmed=True,
                        notes="Automatically recorded by camera vision engine."
                    )
                    db.add(attendance)
                    db.commit()
                    logger.info("Automatically logged today's attendance for person DB ID %s", person_db_id)
        except Exception as e:
            logger.error("Failed to log observation or attendance: %s", e)
        finally:
            db.close()

    def _process_detections(self, frame, good_faces):
        """Run tracking and recognition on detected faces."""
        detections_for_tracker = []
        for face in good_faces:
            detections_for_tracker.append(
                {
                    "bbox": face["bbox"],
                    "confidence": face["confidence"],
                    "quality_score": face.get("quality_score"),
                    "embedding": face["embedding"],
                }
            )

        embeddings = (
            np.array([d["embedding"] for d in good_faces], dtype=np.float32)
            if good_faces
            else None
        )
        self.tracker.update(
            detections=detections_for_tracker,
            embeddings=embeddings,
        )

        for track_id, track in self.tracker.get_confirmed_tracks().items():
            if not track.needs_recognition or track.embedding is None:
                continue

            result = self.embedding_cache.match(
                track.embedding,
                threshold=RECOGNITION_THRESHOLD,
            )
            self.tracker.set_recognition(
                track_id=track_id,
                person_id=result.get("person_id") or "unknown",
                name=result["name"],
                confidence=result["confidence"],
            )

            if result["is_recognized"]:
                self.recognition_count += 1
                logger.info(
                    "Recognized %s (confidence: %.3f)",
                    result["name"],
                    result["confidence"],
                )

            if self._should_log_observation(
                result.get("person_db_id"),
                is_unknown=not result["is_recognized"],
            ):
                # Extract face crop
                face_crop = None
                if track.bbox is not None:
                    try:
                        x1, y1, x2, y2 = [int(v) for v in track.bbox]
                        h, w = frame.shape[:2]
                        x1, y1 = max(0, x1), max(0, y1)
                        x2, y2 = min(w, x2), min(h, y2)
                        if x2 > x1 and y2 > y1:
                            face_crop = frame[y1:y2, x1:x2]
                    except Exception as e:
                        logger.error("Failed to crop face: %s", e)

                self.log_observation(
                    embedding=track.embedding,
                    person_db_id=result.get("person_db_id"),
                    confidence=result["confidence"],
                    quality_score=track.quality_score or 0.0,
                    face_crop=face_crop,
                    is_unknown=not result["is_recognized"],
                )

        self.detection_count += len(good_faces)

    def _draw_tracks(self, frame):
        """Draw bounding boxes and labels from current tracker state."""
        for track in self.tracker.get_confirmed_tracks().values():
            x1, y1, x2, y2 = [int(v) for v in track.bbox]

            if track.recognition_name and track.recognition_id != "unknown":
                color = (0, 255, 0)
                label = f"{track.recognition_name} ({track.recognition_confidence:.2f})"
            elif track.recognition_name:
                color = (0, 165, 255)
                label = f"Unknown ({track.recognition_confidence:.2f})"
            else:
                color = (255, 255, 0)
                label = "Detecting..."

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(
                frame,
                label,
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2,
            )

    def process(self):
        """Process camera stream with face recognition."""
        logger.info("Connecting to: %s (%s)", self.camera_name, self.rtsp_url)

        capture_thread = FrameCaptureThread(self.rtsp_url, self.camera_name)
        if not capture_thread.is_simulated and (not capture_thread.cap or not capture_thread.cap.isOpened()):
            logger.error("Could not connect to camera")
            return False

        capture_thread.start()
        logger.info("Camera connected (frame skip: every %d frames)", FRAME_SKIP_INTERVAL)
        window_name = f"Face Recognition - {self.camera_name}"
        
        window_created = False
        try:
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, DISPLAY_WIDTH, DISPLAY_HEIGHT)
            window_created = True
        except Exception as e:
            logger.info("Could not create window for %s (running headless): %s", self.camera_name, e)

        try:
            while True:
                frame = capture_thread.get_frame(timeout=0.1)
                if frame is None:
                    if not capture_thread.is_alive():
                        logger.warning("Camera stream stopped")
                        break
                    continue

                self.frame_count += 1
                run_detection = self.frame_count % FRAME_SKIP_INTERVAL == 0

                if run_detection:
                    self.processed_count += 1
                    detections = self.detector.detect(frame)
                    detections = self.detector.filter_by_confidence(
                        detections,
                        min_confidence=MIN_FACE_CONFIDENCE,
                    )

                    if detections:
                        quality_result = self.quality_assessor.filter_faces(
                            frame, detections
                        )
                        good_faces = []
                        for assessment in quality_result["assessments"]:
                            if assessment["is_good_quality"]:
                                face = assessment["detection"]
                                face["quality_score"] = assessment["quality_score"]
                                good_faces.append(face)

                        if good_faces:
                            self._process_detections(frame, good_faces)

                self._draw_tracks(frame)

                stats_text = (
                    f"Frames: {self.frame_count} | Processed: {self.processed_count} "
                    f"| Detections: {self.detection_count} | Recognized: {self.recognition_count}"
                )
                cv2.putText(
                    frame,
                    stats_text,
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255, 255, 255),
                    2,
                )

                # Save annotated frame for live stream endpoint
                # Write to temp file and rename to avoid Windows file sharing locks
                try:
                    from config.URLs import STORAGE_PATH
                    temp_path = os.path.join(STORAGE_PATH, f"live_{self.camera_id}.tmp.jpg")
                    live_path = os.path.join(STORAGE_PATH, f"live_{self.camera_id}.jpg")
                    cv2.imwrite(temp_path, frame)
                    if os.path.exists(live_path):
                        try:
                            os.remove(live_path)
                        except OSError:
                            pass
                    try:
                        os.rename(temp_path, live_path)
                    except OSError:
                        pass
                except Exception as ex:
                    logger.error("Failed to save live frame image: %s", ex)

                if window_created:
                    try:
                        display_frame = cv2.resize(frame, (DISPLAY_WIDTH, DISPLAY_HEIGHT))
                        cv2.imshow(window_name, display_frame)
                    except Exception as e:
                        logger.error("Failed to show window: %s", e)
                        window_created = False

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    logger.info("Stopping camera stream")
                    break

        finally:
            capture_thread.stop()
            capture_thread.join(timeout=2)
            if window_created:
                try:
                    cv2.destroyWindow(window_name)
                except Exception:
                    pass
            logger.info(
                "Summary - Frames: %d, Processed: %d, Detections: %d, Recognized: %d",
                self.frame_count,
                self.processed_count,
                self.detection_count,
                self.recognition_count,
            )
        return True


import threading

if __name__ == "__main__":
    from backend.database.session import SessionLocal
    from backend.database.models import CameraStream
    
    db = SessionLocal()
    cameras_to_process = []
    try:
        db_cameras = db.query(CameraStream).filter(CameraStream.is_active == True).all()
        if db_cameras:
            logger.info("Found %d active cameras in database", len(db_cameras))
            for cam in db_cameras:
                url = cam.rtsp_url
                try:
                    if str(url).isdigit():
                        url = int(url)
                except Exception:
                    pass
                cameras_to_process.append({
                    "camera_name": cam.camera_name,
                    "rtsp_url": url
                })
        else:
            logger.info("No active cameras found in database. Using config fallbacks.")
            cameras_to_process = CAMERA_CONFIGS
    except Exception as e:
        logger.error("Failed to query cameras from database: %s. Using config fallback.", e)
        cameras_to_process = CAMERA_CONFIGS
    finally:
        db.close()

    if not cameras_to_process:
        logger.error("No cameras configured or found to process.")
    else:
        threads = []
        for config in cameras_to_process:
            processor = CameraProcessor(
                camera_name=config.get("camera_name"),
                rtsp_url=config.get("rtsp_url"),
            )
            t = threading.Thread(target=processor.process, daemon=True)
            t.start()
            threads.append(t)
            logger.info("Started camera processing thread for: %s (%s)", config.get("camera_name"), config.get("rtsp_url"))
        
        # Keep main thread running
        try:
            while True:
                for t in threads:
                    t.join(timeout=1.0)
        except KeyboardInterrupt:
            logger.info("Stopping camera processing service...")

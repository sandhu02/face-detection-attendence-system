"""
Real-time camera processing with face detection, recognition, and tracking.
Shows enrolled people names and logs observations to the database.
"""

import os

# ── Must be set BEFORE any native library (ONNX Runtime, OpenBLAS, InsightFace)
# is imported. Prevents OpenMP from spawning its own thread pool inside a Python
# threading context, which causes SIGSEGV on Linux with ONNX Runtime ≥ 1.16.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
import base64
import queue
import threading
import time
import cv2
import logging
import numpy as np
import websocket
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Union, Set, Tuple
from concurrent.futures import ThreadPoolExecutor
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
    SHOW_STREAM_WINDOWS,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"


class StreamClient:
    """Manages raw frame WebSocket connection to the backend server.

    Uses a dedicated background thread with WebSocketApp so that Uvicorn's
    ping/pong keepalive frames are handled automatically.  Frames are queued
    and sent from that thread, so the camera processing loop is never blocked
    by network I/O or reconnection attempts.
    """

    def __init__(self, camera_id: int):
        self.camera_id = camera_id
        self._frame_queue: queue.Queue = queue.Queue(maxsize=2)
        self._stop_event = threading.Event()
        self._connected = False

        # Read backend host and port from config
        from config.URLs import API_HOST, API_PORT
        # Handle 0.0.0.0 bind address: connect to localhost (127.0.0.1) instead
        host = "127.0.0.1" if API_HOST == "0.0.0.0" else API_HOST
        self.ws_url = f"ws://{host}:{API_PORT}/cameras/{camera_id}/feed"

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    # ── public API (called from the camera processing thread) ────────────

    def send_frame(self, frame_bytes: bytes):
        """Queue a frame for sending.  Never blocks the caller."""
        try:
            self._frame_queue.put_nowait(frame_bytes)
        except queue.Full:
            # Drop the oldest frame so we always have the latest
            try:
                self._frame_queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._frame_queue.put_nowait(frame_bytes)
            except queue.Full:
                pass

    def close(self):
        """Signal the sender thread to shut down."""
        self._stop_event.set()

    # ── background sender thread ─────────────────────────────────────────

    def _run(self):
        """Connect, send queued frames, reconnect on failure."""
        while not self._stop_event.is_set():
            ws = None
            try:
                ws = websocket.create_connection(
                    self.ws_url,
                    timeout=3.0,
                    # enable_multithread lets send() and recv() happen from
                    # different threads; the websocket-client library will
                    # automatically respond to PING frames when we call recv().
                    enable_multithread=True,
                )
                self._connected = True
                logger.info(
                    "Connected frame stream to backend for camera ID %s",
                    self.camera_id,
                )

                # Start a small helper that keeps reading control frames
                # (PING → auto-PONG) so Uvicorn doesn't time us out.
                ping_stop = threading.Event()
                ping_thread = threading.Thread(
                    target=self._recv_loop, args=(ws, ping_stop), daemon=True
                )
                ping_thread.start()

                while not self._stop_event.is_set():
                    try:
                        frame = self._frame_queue.get(timeout=0.5)
                    except queue.Empty:
                        continue
                    ws.send_binary(frame)

            except Exception as e:
                if self._connected:
                    logger.warning("Disconnected from backend stream: %s", e)
                    self._connected = False
            finally:
                ping_stop_ref = locals().get("ping_stop")
                if ping_stop_ref:
                    ping_stop_ref.set()
                if ws:
                    try:
                        ws.close()
                    except Exception:
                        pass
                self._connected = False

            # Back off before reconnecting (unless we're shutting down)
            if not self._stop_event.is_set():
                self._stop_event.wait(timeout=1.0)

    @staticmethod
    def _recv_loop(ws, stop_event: threading.Event):
        """Read from the WebSocket so that PING frames get answered with PONG."""
        while not stop_event.is_set():
            try:
                ws.recv()
            except Exception:
                break


class FrameCaptureThread(threading.Thread):
    """Read camera frames in a background thread and keep only recent frames."""

    def __init__(self, rtsp_url: str, camera_name: str, max_queue_size: int = 2):
        super().__init__(daemon=True)
        self.rtsp_url = rtsp_url
        self.camera_name = camera_name
        self.max_queue_size = max_queue_size
        self.frame_queue = queue.Queue(maxsize=max_queue_size)
        self.stop_event = threading.Event()
        self.is_offline = False
        self.cap = None

        try:
            if isinstance(rtsp_url, int):
                self.cap = cv2.VideoCapture(rtsp_url)
            else:
                self.cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
                
            if not self.cap or not self.cap.isOpened():
                logger.warning("Could not open camera stream %s. Falling back to Offline Mode.", rtsp_url)
                self.is_offline = True
        except Exception as e:
            logger.warning("Exception opening camera stream: %s. Falling back to Offline Mode.", e)
            self.is_offline = True

    def run(self):
        """Continuously read frames or generate offline placeholder frames."""
        sim_width, sim_height = 640, 480
        
        while not self.stop_event.is_set():
            if not self.is_offline and self.cap:
                ret, frame = self.cap.read()
                if not ret:
                    logger.warning("Failed to read frame from camera stream. Switching to Offline Mode.")
                    self.is_offline = True
                    continue
            else:
                # Generate an offline frame
                frame = np.zeros((sim_height, sim_width, 3), dtype=np.uint8)
                cv2.rectangle(frame, (0, 0), (sim_width, sim_height), (22, 23, 29), -1)
                
                text = "Camera offline"
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 0.8
                thickness = 2
                text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
                text_x = (sim_width - text_size[0]) // 2
                text_y = (sim_height + text_size[1]) // 2
                
                cv2.putText(
                    frame,
                    text,
                    (text_x, text_y),
                    font,
                    font_scale,
                    (80, 80, 240),
                    thickness,
                    cv2.LINE_AA
                )
                time.sleep(0.2)
            
            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                try:
                    self.frame_queue.get_nowait()
                except queue.Empty:
                    pass
                self.frame_queue.put_nowait(frame)

        if not self.is_offline and self.cap:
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
        if not self.is_offline and self.cap:
            self.cap.release()


class CameraProcessor:
    """Process camera stream with face detection and recognition."""

    def __init__(self, camera_name: str, rtsp_url):
        self.camera_name = camera_name
        self.rtsp_url = rtsp_url

        self.detector = FaceDetector(use_gpu=USE_GPU)
        self.quality_assessor = FaceQualityAssessor(min_face_size=MIN_FACE_SIZE)
        self.tracker = FaceTracker(min_hits=1)
        self.embedding_cache = embedding_cache

        self.frame_count = 0

        # Dedup observation logging: person_db_id -> last logged time
        self._observation_cooldown: Dict[Union[int, str], datetime] = {}
        self._observation_cooldown_seconds = OBSERVATION_COOLDOWN_SECONDS

        # Thread pool executor for offloading database logging & snapshot encoding
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="obs_logger")
        # In-memory attendance cache: (person_db_id, today_date_str)
        self._attendance_logged_today: Set[Tuple[int, str]] = set()

        self.camera_id = self._get_camera_id()
        self.embedding_cache.refresh()
        self.stream_client = StreamClient(self.camera_id)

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

    def _should_log_observation(
        self,
        person_db_id: Optional[int],
        is_unknown: bool,
        track_id: Optional[int] = None,
    ) -> bool:
        """Rate-limit observation inserts to avoid flooding the database."""
        if person_db_id is not None:
            key: Union[int, str] = person_db_id
        elif track_id is not None:
            key = f"unknown_track_{track_id}"
        else:
            key = "unknown"

        now = datetime.now(timezone.utc)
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
        """Log face observation to database, save face crop as base64, and record attendance."""
        db = SessionLocal()
        try:
            observation = Observation(
                camera_id=self.camera_id,
                person_id=person_db_id if not is_unknown else None,
                embedding=embedding.tolist(),
                confidence=confidence,
                quality_score=quality_score,
                is_unknown=is_unknown,
                observed_at=datetime.now(timezone.utc),
            )
            db.add(observation)
            db.commit()
            db.refresh(observation)

            # Save face crop as base64 data URI in snapshot_path
            if face_crop is not None and face_crop.size > 0:
                try:
                    ret, jpeg_buf = cv2.imencode('.jpg', face_crop, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    if ret:
                        b64 = base64.b64encode(jpeg_buf.tobytes()).decode('ascii')
                        observation.snapshot_path = f"data:image/jpeg;base64,{b64}"
                        db.commit()
                except Exception as ex:
                    db.rollback()
                    logger.error("Failed to encode observation snapshot: %s", ex)

            # Automatically log attendance if this is a recognized person
            if not is_unknown and person_db_id is not None:
                today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                cache_key = (person_db_id, today_str)

                # Skip DB query if attendance for today was already cached
                if cache_key not in self._attendance_logged_today:
                    from backend.database.models import Attendance
                    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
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

                    self._attendance_logged_today.add(cache_key)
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
                is_recognized=result["is_recognized"],
            )

            if result["is_recognized"]:
                logger.info(
                    "Recognized %s (confidence: %.3f)",
                    result["name"],
                    result["confidence"],
                )

            if self._should_log_observation(
                result.get("person_db_id"),
                is_unknown=not result["is_recognized"],
                track_id=track_id,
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
                            face_crop = frame[y1:y2, x1:x2].copy()
                    except Exception as e:
                        logger.error("Failed to crop face: %s", e)

                # Offload DB logging to thread pool so video stream loop is never blocked
                self._executor.submit(
                    self.log_observation,
                    embedding=track.embedding,
                    person_db_id=result.get("person_db_id"),
                    confidence=result["confidence"],
                    quality_score=track.quality_score or 0.0,
                    face_crop=face_crop,
                    is_unknown=not result["is_recognized"],
                )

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
        if not capture_thread.is_offline and (not capture_thread.cap or not capture_thread.cap.isOpened()):
            logger.error("Could not connect to camera")
            return False

        capture_thread.start()
        logger.info("Camera connected (frame skip: every %d frames)", FRAME_SKIP_INTERVAL)
        window_name = f"Face Recognition - {self.camera_name}"
        
        window_created = False
        if SHOW_STREAM_WINDOWS:
            try:
                cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
                cv2.resizeWindow(window_name, DISPLAY_WIDTH, DISPLAY_HEIGHT)
                window_created = True
            except Exception as e:
                logger.info("Could not create window for %s (running headless): %s", self.camera_name, e)

        try:
            while True:
                # Check database status periodically (every 5 seconds) to see if camera is deactivated
                now_time = time.time()
                if not hasattr(self, "_last_active_check") or (now_time - self._last_active_check > 5.0):
                    self._last_active_check = now_time
                    db = SessionLocal()
                    try:
                        camera = db.query(CameraStream).filter(CameraStream.id == self.camera_id).first()
                        if not camera or not camera.is_active:
                            logger.info("Camera %s (ID: %d) deactivated or deleted in database. Stopping stream processing.", self.camera_name, self.camera_id)
                            break
                    except Exception as ex:
                        logger.error("Failed to query camera status from database: %s", ex)
                    finally:
                        db.close()

                frame = capture_thread.get_frame(timeout=0.1)
                if frame is None:
                    if not capture_thread.is_alive():
                        logger.warning("Camera stream stopped")
                        break
                    continue

                self.frame_count += 1
                
                # Only run detection and add text overlay if the camera is online
                if not capture_thread.is_offline:
                    run_detection = self.frame_count % FRAME_SKIP_INTERVAL == 0

                    if run_detection:
                        detections = self.detector.detect(frame)
                        detections = self.detector.filter_by_confidence(
                            detections,
                            min_confidence=MIN_FACE_CONFIDENCE,
                        )

                        good_faces = []
                        if detections:
                            quality_result = self.quality_assessor.filter_faces(
                                frame, detections
                            )
                            for assessment in quality_result["assessments"]:
                                if assessment["is_good_quality"]:
                                    face = assessment["detection"]
                                    face["quality_score"] = assessment["quality_score"]
                                    good_faces.append(face)

                        self._process_detections(frame, good_faces)

                    self._draw_tracks(frame)

                # Send frame to backend via WebSocket feed (annotated frame or offline notice)
                try:
                    ret, jpeg = cv2.imencode('.jpg', frame)
                    if ret:
                        self.stream_client.send_frame(jpeg.tobytes())
                except Exception as ex:
                    logger.error("Failed to encode/send live frame image: %s", ex)

                if window_created:
                    try:
                        display_frame = cv2.resize(frame, (DISPLAY_WIDTH, DISPLAY_HEIGHT))
                        cv2.imshow(window_name, display_frame)
                        if cv2.waitKey(1) & 0xFF == ord("q"):
                            logger.info("Stopping camera stream")
                            break
                    except Exception as e:
                        logger.error("Failed to show window: %s", e)
                        window_created = False

        finally:
            capture_thread.stop()
            capture_thread.join(timeout=2)
            self.stream_client.close()
            try:
                self._executor.shutdown(wait=False)
            except Exception:
                pass

            if window_created:
                try:
                    cv2.destroyWindow(window_name)
                except Exception:
                    pass
            logger.info("Finished camera stream processing for %s", self.camera_name)
        return True


import threading

if __name__ == "__main__":
    from backend.database.session import SessionLocal
    from backend.database.models import CameraStream

    active_processors = {}  # camera_id -> (thread, processor)
    logger.info("Starting camera processing service...")

    # Populate default fallback cameras once on startup if database is completely empty
    db_init = SessionLocal()
    try:
        if db_init.query(CameraStream).count() == 0:
            logger.info("Database is empty. Populating with default fallback cameras.")
            for config in CAMERA_CONFIGS:
                cam = CameraStream(
                    camera_name=config.get("camera_name"),
                    rtsp_url=str(config.get("rtsp_url")),
                    location=config.get("location", config.get("camera_name")),
                    is_active=True
                )
                db_init.add(cam)
            db_init.commit()
    except Exception as e:
        logger.error("Error checking/populating default cameras: %s", e)
    finally:
        db_init.close()

    try:
        while True:
            db = SessionLocal()
            try:
                # Get all active cameras
                db_cameras = db.query(CameraStream).filter(CameraStream.is_active == True).all()
                active_ids = {cam.id for cam in db_cameras}

                # Start threads for newly activated cameras
                for cam in db_cameras:
                    if cam.id not in active_processors:
                        url = cam.rtsp_url
                        try:
                            if str(url).isdigit():
                                url = int(url)
                        except Exception:
                            pass

                        processor = CameraProcessor(
                            camera_name=cam.camera_name,
                            rtsp_url=url,
                        )
                        t = threading.Thread(target=processor.process, daemon=True)
                        t.start()
                        active_processors[cam.id] = (t, processor)
                        logger.info("Started camera processing thread for: %s (ID: %d)", cam.camera_name, cam.id)

            except Exception as e:
                logger.error("Error updating camera streams from database: %s", e)
            finally:
                db.close()

            # Clean up finished/deactivated camera threads
            finished_ids = []
            for cam_id, (t, processor) in active_processors.items():
                if not t.is_alive():
                    finished_ids.append(cam_id)

            for cam_id in finished_ids:
                logger.info("Cleaned up camera processing thread for ID %d", cam_id)
                del active_processors[cam_id]

            time.sleep(2.0)

    except KeyboardInterrupt:
        logger.info("Stopping camera processing service...")

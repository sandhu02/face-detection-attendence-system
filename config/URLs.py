import os
from typing import Dict, List

# Database Configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://attendance:attendance_password@localhost:5432/attendance"
)

# Camera Configurations
# Load from environment or use defaults
CAMERA_CONFIGS: List[Dict[str, str]] = []

# Try to load from environment first
camera_config_env = os.getenv("CAMERA_CONFIGS")
if camera_config_env:
    import json
    try:
        CAMERA_CONFIGS = json.loads(camera_config_env)
    except json.JSONDecodeError:
        print("Warning: Invalid CAMERA_CONFIGS JSON in environment")

# Fallback to hardcoded defaults if not in environment
if not CAMERA_CONFIGS:
    CAMERA_CONFIGS = [
        # {
        #     "camera_name": "entrance_1",
        #     "rtsp_url": os.getenv("CAMERA_1_RTSP", "rtsp://admin:Punjab70@192.168.10.232:554/live3.sdp"),
        #     "location": "Main Entrance",
        # }
        {
            "camera_name": "Webcam",
            "rtsp_url": 0,  # This will be detected as int and handled correctly
        }
    ]

# Model Configuration
USE_GPU = os.getenv("USE_GPU", "True").lower() == "true"
INSIGHTFACE_MODEL = os.getenv("INSIGHTFACE_MODEL", "buffalo_s")
DETECTION_SIZE = int(os.getenv("DETECTION_SIZE", "320"))
DETECTION_FRAME_MAX_WIDTH = int(os.getenv("DETECTION_FRAME_MAX_WIDTH", "480"))
ONNX_NUM_THREADS = int(os.getenv("ONNX_NUM_THREADS", "4"))
MIN_FACE_CONFIDENCE = float(os.getenv("MIN_FACE_CONFIDENCE", "0.5"))
MIN_FACE_SIZE = int(os.getenv("MIN_FACE_SIZE", "50"))

# Performance Configuration
FRAME_SKIP_INTERVAL = max(1, int(os.getenv("FRAME_SKIP_INTERVAL", "1")))
EMBEDDING_CACHE_TTL_SECONDS = int(os.getenv("EMBEDDING_CACHE_TTL_SECONDS", "300"))
OBSERVATION_COOLDOWN_SECONDS = int(os.getenv("OBSERVATION_COOLDOWN_SECONDS", "60"))
DISPLAY_WIDTH = int(os.getenv("DISPLAY_WIDTH", "1280"))
DISPLAY_HEIGHT = int(os.getenv("DISPLAY_HEIGHT", "720"))
SHOW_STREAM_WINDOWS = os.getenv("SHOW_STREAM_WINDOWS", "False").lower() == "true"

# Recognition Configuration
RECOGNITION_THRESHOLD = float(os.getenv("RECOGNITION_THRESHOLD", "0.6"))
MIN_ENROLLMENT_QUALITY = float(os.getenv("MIN_ENROLLMENT_QUALITY", "0.7"))

# Storage Configuration
STORAGE_PATH = os.getenv("STORAGE_PATH", "storage")
ENROLLMENT_PHOTO_PATH = os.path.join(STORAGE_PATH, "enrollment")
UNKNOWN_SNAPSHOT_PATH = os.path.join(STORAGE_PATH, "unknown")
OBSERVATION_SNAPSHOT_PATH = os.path.join(STORAGE_PATH, "observations")

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
API_DEBUG = os.getenv("API_DEBUG", "False").lower() == "true"

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "logs/attendance.log")


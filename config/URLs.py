import os
import warnings
from pathlib import Path
from typing import Dict, List
from dotenv import load_dotenv

# Suppress scikit-image FutureWarning triggered by insightface face_align
warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    message=r".*`estimate` is deprecated.*",
)

# Ensure .env is loaded regardless of which entrypoint imports config.URLs
_root_dir = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=_root_dir / ".env")
load_dotenv(dotenv_path=_root_dir / "backend" / ".env")

# ==============================================================================
# SENSITIVE CREDENTIALS (Defaults provided, configurable via environment)
# ==============================================================================

# Database Connection URL (Contains sensitive DB credentials)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://attendance:attendance_password@localhost:5432/attendance"
)

# Admin Authentication Credentials
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "awais")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "awais123")
SECRET_KEY = os.getenv("SECRET_KEY", "hira-science-college-attendance-key-2026").encode()

# Camera Configurations (JSON or single RTSP fallback)
CAMERA_CONFIGS: List[Dict[str, str]] = []
camera_config_env = os.getenv("CAMERA_CONFIGS")
if camera_config_env:
    import json
    try:
        CAMERA_CONFIGS = json.loads(camera_config_env)
    except json.JSONDecodeError:
        print("Warning: Invalid CAMERA_CONFIGS JSON in environment")

if not CAMERA_CONFIGS:
    CAMERA_CONFIGS = [
        {
            "camera_name": "Webcam",
            "rtsp_url": 0,  # 0 for default webcam, or RTSP URL string
        }
    ]

# ==============================================================================
# SYSTEM CONFIGURATIONS (Non-sensitive defaults centralized in URLs.py)
# ==============================================================================

# Model Configuration
USE_GPU = os.getenv("USE_GPU", "True").lower() == "true"
INSIGHTFACE_MODEL = os.getenv("INSIGHTFACE_MODEL", "buffalo_s")
DETECTION_SIZE = int(os.getenv("DETECTION_SIZE", "640"))
DETECTION_FRAME_MAX_WIDTH = int(os.getenv("DETECTION_FRAME_MAX_WIDTH", "480"))
ONNX_NUM_THREADS = int(os.getenv("ONNX_NUM_THREADS", "4"))
MIN_FACE_CONFIDENCE = float(os.getenv("MIN_FACE_CONFIDENCE", "0.5"))
MIN_FACE_SIZE = int(os.getenv("MIN_FACE_SIZE", "50"))

# Recognition Configuration
RECOGNITION_THRESHOLD = float(os.getenv("RECOGNITION_THRESHOLD", "0.6"))
MIN_ENROLLMENT_QUALITY = float(os.getenv("MIN_ENROLLMENT_QUALITY", "0.7"))

# Performance & Streaming Configuration
FRAME_SKIP_INTERVAL = max(1, int(os.getenv("FRAME_SKIP_INTERVAL", "3")))
EMBEDDING_CACHE_TTL_SECONDS = int(os.getenv("EMBEDDING_CACHE_TTL_SECONDS", "300"))
OBSERVATION_COOLDOWN_SECONDS = int(os.getenv("OBSERVATION_COOLDOWN_SECONDS", "60"))
DISPLAY_WIDTH = int(os.getenv("DISPLAY_WIDTH", "1280"))
DISPLAY_HEIGHT = int(os.getenv("DISPLAY_HEIGHT", "720"))
SHOW_STREAM_WINDOWS = os.getenv("SHOW_STREAM_WINDOWS", "False").lower() == "true"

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

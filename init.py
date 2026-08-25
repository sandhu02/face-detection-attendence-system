"""
Initialize project directories and configuration.

This module ensures all necessary directories and configurations are in place.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file (check root and backend/)
root_dir = Path(__file__).resolve().parent
load_dotenv(dotenv_path=root_dir / ".env")
load_dotenv(dotenv_path=root_dir / "backend" / ".env")

from config.URLs import (
    STORAGE_PATH,
    ENROLLMENT_PHOTO_PATH,
    UNKNOWN_SNAPSHOT_PATH,
    OBSERVATION_SNAPSHOT_PATH,
    LOG_FILE,
)


def init_directories():
    """Create all necessary storage directories."""
    
    directories = [
        STORAGE_PATH,
        ENROLLMENT_PHOTO_PATH,
        UNKNOWN_SNAPSHOT_PATH,
        OBSERVATION_SNAPSHOT_PATH,
        os.path.dirname(LOG_FILE),
    ]
    
    for directory in directories:
        if directory:  # Skip if empty
            Path(directory).mkdir(parents=True, exist_ok=True)
            print(f"✓ Directory ready: {directory}")


def init_database():
    """Initialize database tables (without migrations for now)."""
    try:
        from backend.database.session import engine
        from backend.database.models import Base
        
        Base.metadata.create_all(bind=engine)
        print("✓ Database tables created")
        
        # Run schema migration script
        try:
            from backend.database.migrations.migration_002_add_student_employee_fields import migrate
            migrate()
        except Exception as me:
            print(f"⚠ Warning: Could not run schema migrations: {me}")
    except Exception as e:
        print(f"⚠ Warning: Could not initialize database: {e}")
        print("  Ensure PostgreSQL is running and DATABASE_URL is configured")


def init_config():
    """Print configuration summary."""
    try:
        from config.URLs import (
            DATABASE_URL, API_HOST, API_PORT, 
            RECOGNITION_THRESHOLD, MIN_ENROLLMENT_QUALITY,
            CAMERA_CONFIGS
        )
        
        print("\n=== Configuration ===")
        print(f"Database: {DATABASE_URL.split('@')[0]}...@...")
        print(f"API: {API_HOST}:{API_PORT}")
        print(f"Recognition threshold: {RECOGNITION_THRESHOLD}")
        print(f"Enrollment quality minimum: {MIN_ENROLLMENT_QUALITY}")
        print(f"Camera configs: {len(CAMERA_CONFIGS)} camera(s)")
        
    except Exception as e:
        print(f"⚠ Warning: Could not load config: {e}")


def main():
    """Run all initialization steps."""
    print("\n=== Initializing Attendance System ===\n")
    
    init_directories()
    print()
    init_database()
    print()
    init_config()
    print("\n✓ Initialization complete!\n")


if __name__ == "__main__":
    main()

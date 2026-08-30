#!/usr/bin/env python3
"""
Initialize project virtual environment, env configuration, directories, and database migrations.

This script ensures all environment variables, virtual environments, storage directories,
and database tables/migrations are up to date.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


def init_env_file():
    """Create default .env if it does not exist."""
    env_path = ROOT_DIR / ".env"

    if not env_path.exists():
        default_content = (
            "# Database Connection (Contains sensitive database credentials)\n"
            "DATABASE_URL=postgresql+psycopg2://attendance:attendance_password@localhost:5432/attendance\n\n"
            "# Camera RTSP Streams (Contains sensitive RTSP credentials)\n"
            "CAMERA_1_RTSP=rtsp://username:password@192.168.10.232:554/live3.sdp\n\n"
            "# Admin Authentication Credentials\n"
            "ADMIN_USERNAME=awais\n"
            "ADMIN_PASSWORD=awais123\n"
            "SECRET_KEY=hira-science-college-attendance-key-2026\n"
        )
        env_path.write_text(default_content, encoding="utf-8")
        print("[OK] Created default .env file")
    else:
        print("[OK] .env file exists")



def init_virtualenv():
    """Ensure virtual environment exists and install dependencies if missing."""
    venv_dir = ROOT_DIR / ".venv"
    alt_venv_dir = ROOT_DIR / "venv"

    if not venv_dir.exists() and not alt_venv_dir.exists():
        print("[SETUP] Virtual environment not found. Creating .venv...")
        import venv
        venv.create(venv_dir, with_pip=True)
        print("[OK] Virtual environment created at .venv")

        # Install requirements
        req_file = ROOT_DIR / "requirements.txt"
        if req_file.exists():
            print("[SETUP] Installing dependencies from requirements.txt...")
            pip_bin = (
                venv_dir / ("Scripts" if sys.platform == "win32" else "bin") / ("pip.exe" if sys.platform == "win32" else "pip")
            )
            subprocess.run([str(pip_bin), "install", "-r", str(req_file)], check=True)
            print("[OK] Dependencies installed successfully")
    else:
        active_venv = venv_dir if venv_dir.exists() else alt_venv_dir
        print(f"[OK] Virtual environment exists ({active_venv.name})")

    patch_vendor_compatibility()


def patch_vendor_compatibility():
    """Patch upstream library compatibility issues (e.g. insightface with scikit-image >= 0.26)."""
    venv_dirs = [ROOT_DIR / ".venv", ROOT_DIR / "venv"]
    for venv_dir in venv_dirs:
        if not venv_dir.exists():
            continue
        lib_candidates = list(venv_dir.glob("Lib/site-packages")) + list(venv_dir.glob("lib/python*/site-packages"))
        for sp in lib_candidates:
            face_align_file = sp / "insightface" / "utils" / "face_align.py"
            if face_align_file.exists():
                try:
                    content = face_align_file.read_text(encoding="utf-8")
                    old_code = "    tform = trans.SimilarityTransform()\n    tform.estimate(lmk, dst)"
                    new_code = (
                        "    if hasattr(trans.SimilarityTransform, 'from_estimate'):\n"
                        "        tform = trans.SimilarityTransform.from_estimate(lmk, dst)\n"
                        "    else:\n"
                        "        tform = trans.SimilarityTransform()\n"
                        "        tform.estimate(lmk, dst)"
                    )
                    if old_code in content:
                        content = content.replace(old_code, new_code)
                        face_align_file.write_text(content, encoding="utf-8")
                        print("[OK] Patched insightface face_align.py for scikit-image compatibility")
                except Exception as e:
                    print(f"[WARN] Could not patch face_align.py: {e}")


def init_frontend():
    """Ensure frontend dependencies are installed."""
    frontend_dir = ROOT_DIR / "frontend"
    node_modules = frontend_dir / "node_modules"
    if frontend_dir.exists() and not node_modules.exists():
        print("[SETUP] Frontend node_modules not found. Running npm install...")
        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        try:
            subprocess.run([npm_cmd, "install"], cwd=frontend_dir, check=True)
            print("[OK] Frontend dependencies installed successfully")
        except Exception as e:
            print(f"[WARN] Could not install frontend dependencies: {e}")
    elif node_modules.exists():
        print("[OK] Frontend node_modules exists")


def init_directories():
    """Create all necessary storage directories."""
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=ROOT_DIR / ".env")

    try:
        from config.URLs import (
            STORAGE_PATH,
            ENROLLMENT_PHOTO_PATH,
            UNKNOWN_SNAPSHOT_PATH,
            OBSERVATION_SNAPSHOT_PATH,
            LOG_FILE,
        )

        directories = [
            STORAGE_PATH,
            ENROLLMENT_PHOTO_PATH,
            UNKNOWN_SNAPSHOT_PATH,
            OBSERVATION_SNAPSHOT_PATH,
            os.path.dirname(LOG_FILE) if LOG_FILE else None,
        ]

        for directory in directories:
            if directory:
                Path(directory).mkdir(parents=True, exist_ok=True)
                print(f"[OK] Directory ready: {directory}")
    except Exception as e:
        print(f"[WARN] Could not initialize directories: {e}")


def init_database():
    """Initialize database, enable vector extension, and run all schema migrations."""
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=ROOT_DIR / ".env")

    try:
        from backend.database.session import engine
        from backend.database.models import Base
        from sqlalchemy import text

        # 1. Enable pgvector extension if PostgreSQL is active
        with engine.connect() as conn:
            try:
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
                conn.commit()
                print("[OK] pgvector extension enabled")
            except Exception as ve:
                print(f"[INFO] Note on pgvector extension: {ve}")

        # 2. Create base tables
        Base.metadata.create_all(bind=engine)
        print("[OK] Base database tables verified/created")

        # 3. Migration 002: Add Student & Employee fields
        try:
            from backend.database.migrations.migration_002_add_student_employee_fields import (
                migrate as migrate_student_employee,
            )
            migrate_student_employee()
        except Exception as me:
            print(f"[INFO] Note on Migration 002: {me}")

        # 4. Migration: Alter observations.snapshot_path to TEXT
        try:
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE observations ALTER COLUMN snapshot_path TYPE TEXT;"))
                conn.commit()
                print("[OK] Observations snapshot_path column migrated to TEXT")
        except Exception as me:
            print(f"[INFO] Note on snapshot_path migration: {me}")

    except Exception as e:
        print(f"[WARN] Could not initialize database: {e}")
        print("  Ensure PostgreSQL is running (e.g. docker compose up -d) and DATABASE_URL is configured")


def init_config():
    """Print configuration summary."""
    try:
        from config.URLs import (
            DATABASE_URL,
            API_HOST,
            API_PORT,
            RECOGNITION_THRESHOLD,
            MIN_ENROLLMENT_QUALITY,
            CAMERA_CONFIGS,
        )

        print("\n=== Configuration Summary ===")
        db_display = (
            DATABASE_URL.split("@")[0] + "...@..."
            if "@" in DATABASE_URL
            else DATABASE_URL
        )
        print(f"Database URL : {db_display}")
        print(f"API Server   : {API_HOST}:{API_PORT}")
        print(f"Threshold    : {RECOGNITION_THRESHOLD}")
        print(f"Min Quality  : {MIN_ENROLLMENT_QUALITY}")
        print(f"Cameras      : {len(CAMERA_CONFIGS)} configured")

    except Exception as e:
        print(f"[WARN] Could not load config: {e}")


def ensure_venv_python():
    """If a virtualenv exists but we're running under system Python, re-exec with venv Python."""
    py_ext = ".exe" if sys.platform == "win32" else ""
    bin_dir = "Scripts" if sys.platform == "win32" else "bin"
    venv_python = ROOT_DIR / ".venv" / bin_dir / f"python{py_ext}"
    if not venv_python.exists():
        venv_python = ROOT_DIR / "venv" / bin_dir / f"python{py_ext}"

    if venv_python.exists() and Path(sys.executable).resolve() != venv_python.resolve():
        if os.environ.get("_INIT_REEXEC") != "1":
            os.environ["_INIT_REEXEC"] = "1"
            print(f"[INFO] Switching to virtual environment Python: {venv_python}")
            os.execv(str(venv_python), [str(venv_python)] + sys.argv)


def main():
    """Run all initialization steps."""
    print("\n=========================================")
    print("  Initializing Attendance System")
    print("=========================================\n")

    print("[1/5] Checking environment configuration (.env)...")
    init_env_file()
    print()

    print("[2/5] Checking virtual environment & dependencies...")
    init_virtualenv()
    ensure_venv_python()
    init_frontend()
    print()

    print("[3/5] Initializing storage directories...")
    init_directories()
    print()

    print("[4/5] Initializing database & running schema migrations...")
    init_database()
    print()

    print("[5/5] Checking configuration...")
    init_config()

    print("\n=========================================")
    print("  [OK] System Initialization Complete!")
    print("=========================================\n")


if __name__ == "__main__":
    main()


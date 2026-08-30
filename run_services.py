#!/usr/bin/env python3
"""
Cross-platform service runner for Attendance System.
Launches Docker DB, initializes system/migrations, Backend, Vision Camera, and Frontend services.
"""

import sys
import os
import subprocess
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"


def get_python_executable():
    """Detect virtual environment Python binary or fallback to current python."""
    venv_win = ROOT_DIR / ".venv" / "Scripts" / "python.exe"
    venv_win2 = ROOT_DIR / "venv" / "Scripts" / "python.exe"
    venv_nix = ROOT_DIR / ".venv" / "bin" / "python"
    venv_nix2 = ROOT_DIR / "venv" / "bin" / "python"

    if venv_win.exists():
        return str(venv_win)
    elif venv_win2.exists():
        return str(venv_win2)
    elif venv_nix.exists():
        return str(venv_nix)
    elif venv_nix2.exists():
        return str(venv_nix2)

    return sys.executable


def start_docker():
    """Run docker compose up -d."""
    print("[1/4] Starting Docker containers (Database)...")
    try:
        res = subprocess.run(["docker", "compose", "up", "-d"], cwd=ROOT_DIR)
        if res.returncode != 0:
            subprocess.run(["docker-compose", "up", "-d"], cwd=ROOT_DIR)
    except Exception as e:
        print(f"Warning: Docker compose attempt failed: {e}")


def run_initialization(python_exe):
    """Run init.py for environment setup and DB migrations."""
    print("\nRunning system initialization & database migrations...")
    try:
        subprocess.run([python_exe, "init.py"], cwd=ROOT_DIR, check=True)
    except Exception as e:
        print(f"Warning: System initialization step reported an issue: {e}")


def ensure_frontend_dependencies():
    """Ensure frontend dependencies are installed via npm install if node_modules is missing."""
    node_modules = FRONTEND_DIR / "node_modules"
    if not node_modules.exists():
        print("[SETUP] Frontend node_modules not found. Running npm install...")
        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        try:
            subprocess.run([npm_cmd, "install"], cwd=FRONTEND_DIR, check=True)
            print("[OK] Frontend dependencies installed successfully.\n")
        except Exception as e:
            print(f"[WARN] Failed to run npm install in frontend: {e}\n")


def main():
    print("=" * 45)
    print("  Starting Attendance System Services")
    print("=" * 45 + "\n")

    start_docker()

    python_exe = get_python_executable()
    print(f"Using Python: {python_exe}\n")

    run_initialization(python_exe)

    ensure_frontend_dependencies()

    processes = []

    try:
        # Backend
        print("[2/4] Starting Backend Service (backend.main)...")
        p_backend = subprocess.Popen([python_exe, "-m", "backend.main"], cwd=ROOT_DIR)
        processes.append(("Backend", p_backend))

        # Vision Camera
        print("[3/4] Starting Vision Camera Service (vision.camera)...")
        p_vision = subprocess.Popen([python_exe, "-m", "vision.camera"], cwd=ROOT_DIR)
        processes.append(("Vision Camera", p_vision))

        # Frontend
        print("[4/4] Starting Frontend Dev Server (npm run dev)...")
        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        p_frontend = subprocess.Popen([npm_cmd, "run", "dev"], cwd=FRONTEND_DIR)
        processes.append(("Frontend", p_frontend))

        print("\n" + "=" * 45)
        print("  All services are running!")
        print("  Press Ctrl+C to stop all services.")
        print("=" * 45 + "\n")

        while True:
            time.sleep(1)
            for name, p in processes:
                if p.poll() is not None:
                    print(f"Service '{name}' exited with code {p.returncode}")

    except KeyboardInterrupt:
        print("\nStopping all services...")
    finally:
        for name, p in processes:
            if p.poll() is None:
                print(f"Terminating {name}...")
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
        print("All services stopped.")


if __name__ == "__main__":
    main()

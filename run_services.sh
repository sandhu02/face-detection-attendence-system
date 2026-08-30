#!/usr/bin/env bash

# Exit on error
set -e

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$SCRIPT_DIR"

echo "========================================="
echo "  Starting Attendance System Services"
echo "========================================="
echo ""

# 1. Docker Compose for Database
echo "[1/4] Starting Docker containers (Database)..."
if command -v docker &> /dev/null && docker compose version &> /dev/null; then
    docker compose up -d
elif command -v docker-compose &> /dev/null; then
    docker-compose up -d
else
    echo "Warning: Neither 'docker compose' nor 'docker-compose' command was found."
fi
echo ""

# Determine Python executable
PYTHON_BIN="python3"
if [ -f "$SCRIPT_DIR/.venv/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/.venv/bin/python"
    source "$SCRIPT_DIR/.venv/bin/activate" 2>/dev/null || true
elif [ -f "$SCRIPT_DIR/venv/bin/python" ]; then
    PYTHON_BIN="$SCRIPT_DIR/venv/bin/python"
    source "$SCRIPT_DIR/venv/bin/activate" 2>/dev/null || true
fi

echo "Using Python: $PYTHON_BIN"
echo ""

# System Initialization & Database Migrations
echo "Running system initialization and database migrations..."
"$PYTHON_BIN" init.py
echo ""

# Array to keep track of background PIDs
PIDS=()

cleanup() {
    echo ""
    echo "========================================="
    echo "  Stopping all background services..."
    echo "========================================="
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
    done
    wait 2>/dev/null || true
    echo "All services stopped."
}

# Trap Ctrl+C (SIGINT), SIGTERM, and EXIT
trap cleanup INT TERM EXIT

# 2. Backend Service
echo "[2/4] Starting Backend Service (backend.main)..."
"$PYTHON_BIN" -m backend.main &
PIDS+=($!)

# 3. Vision Camera Service
echo "[3/4] Starting Vision Camera Service (vision.camera)..."
"$PYTHON_BIN" -m vision.camera &
PIDS+=($!)

# 4. Frontend Service
echo "[4/4] Starting Frontend Dev Server (npm run dev)..."
if [ ! -d "$SCRIPT_DIR/frontend/node_modules" ]; then
    echo "Frontend node_modules not found. Running npm install..."
    (cd "$SCRIPT_DIR/frontend" && npm install)
fi
(cd "$SCRIPT_DIR/frontend" && npm run dev) &
PIDS+=($!)

echo ""
echo "========================================="
echo "  All services are running!"
echo "  Press Ctrl+C to stop all services."
echo "========================================="
echo ""

# Wait for background processes
wait

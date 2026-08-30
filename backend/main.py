import logging
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file (check root and backend/)
backend_dir = Path(__file__).resolve().parent
load_dotenv(dotenv_path=backend_dir.parent / ".env")
load_dotenv(dotenv_path=backend_dir / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.api.people import router as people_router
from backend.api.cameras import router as cameras_router
from backend.api.attendence import router as attendance_router
from backend.api.auth import router as auth_router
from backend.api.reports import router as reports_router
from backend.database.models import Base
from backend.database.session import engine
from config.URLs import LOG_LEVEL, LOG_FILE, API_DEBUG, API_HOST, API_PORT

# Setup logging
log_dir = Path(LOG_FILE).parent
log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(),
    ]
)

logger = logging.getLogger(__name__)

# Initialize database
try:
    from sqlalchemy import text
    with engine.connect() as conn:
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            conn.commit()
        except Exception as ext_err:
            logger.info("pgvector extension check note: %s", ext_err)
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
except Exception as e:
    logger.error(f"Failed to create database tables: {e}")

# Create FastAPI app
app = FastAPI(
    title="Campus Face Recognition Attendance System",
    version="0.1.0",
    debug=API_DEBUG,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(people_router)
app.include_router(cameras_router)
app.include_router(attendance_router)
app.include_router(reports_router)

# Mount static storage directory
from fastapi.staticfiles import StaticFiles
import os
os.makedirs("storage", exist_ok=True)
app.mount("/storage", StaticFiles(directory="storage"), name="storage")


@app.get("/")
def root():
    """Health check endpoint."""
    return {
        "message": "Attendance System API",
        "version": "0.1.0",
        "status": "healthy",
    }


@app.get("/health")
def health_check():
    """Detailed health check."""
    db_status = "healthy"
    db = None
    try:
        from backend.database.session import SessionLocal
        from sqlalchemy import text
        db = SessionLocal()
        db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"error: {str(e)}"
        logger.error(f"Database health check failed: {e}")
    finally:
        if db is not None:
            db.close()
    
    return {
        "api": "healthy",
        "database": db_status,
    }


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("Starting Attendance System API")
    logger.info(f"Debug mode: {API_DEBUG}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("Shutting down Attendance System API")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=API_HOST,
        port=API_PORT,
        ws_ping_interval=None,   # Disable WebSocket ping — vision client handles keepalive
        ws_ping_timeout=None,
    )

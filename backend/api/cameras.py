"""
Camera management API endpoints.

Manage camera configurations, status, and stream monitoring.
"""

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from backend.database.session import SessionLocal
from backend.database.models import CameraStream


router = APIRouter(
    prefix="/cameras",
    tags=["Cameras"]
)


@router.get("/list")
async def list_cameras(active_only: bool = False):
    """
    List all configured cameras.
    
    Args:
        active_only: Only return active cameras
    
    Returns:
        List of camera configurations
    """
    db = SessionLocal()
    try:
        query = db.query(CameraStream)
        
        if active_only:
            query = query.filter(CameraStream.is_active == True)
        
        cameras = query.all()
        
        return [
            {
                "id": c.id,
                "camera_name": c.camera_name,
                "location": c.location,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat(),
            }
            for c in cameras
        ]
    finally:
        db.close()


@router.post("/add")
async def add_camera(
    camera_name: str,
    rtsp_url: str,
    location: str,
):
    """
    Add a new camera configuration.
    
    Args:
        camera_name: Unique camera name/identifier
        rtsp_url: RTSP stream URL
        location: Physical location description
    
    Returns:
        Created camera configuration
    """
    db = SessionLocal()
    try:
        # Check if camera already exists
        existing = db.query(CameraStream).filter(
            CameraStream.camera_name == camera_name
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Camera '{camera_name}' already exists"
            )
        
        camera = CameraStream(
            camera_name=camera_name,
            rtsp_url=rtsp_url,
            location=location,
        )
        
        db.add(camera)
        db.commit()
        
        return {
            "success": True,
            "id": camera.id,
            "camera_name": camera.camera_name,
            "location": camera.location,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to add camera: {str(e)}"
        )
    finally:
        db.close()


@router.get("/detail/{camera_id}")
async def get_camera_detail(camera_id: int):
    """
    Get detailed information about a camera.
    
    Args:
        camera_id: Camera ID
    
    Returns:
        Camera configuration and status
    """
    db = SessionLocal()
    try:
        camera = db.query(CameraStream).filter(
            CameraStream.id == camera_id
        ).first()
        
        if not camera:
            raise HTTPException(
                status_code=404,
                detail="Camera not found"
            )
        
        # Count recent observations
        from backend.database.models import Observation
        from datetime import datetime, timedelta
        
        recent_obs = db.query(Observation).filter(
            Observation.camera_id == camera_id,
            Observation.observed_at >= datetime.utcnow() - timedelta(hours=1)
        ).count()
        
        return {
            "id": camera.id,
            "camera_name": camera.camera_name,
            "location": camera.location,
            "is_active": camera.is_active,
            "observations_1h": recent_obs,
            "created_at": camera.created_at.isoformat(),
        }
    finally:
        db.close()


@router.put("/toggle/{camera_id}")
async def toggle_camera(camera_id: int, active: bool):
    """
    Enable or disable a camera.
    
    Args:
        camera_id: Camera ID
        active: Whether to activate or deactivate
    
    Returns:
        Updated camera status
    """
    db = SessionLocal()
    try:
        camera = db.query(CameraStream).filter(
            CameraStream.id == camera_id
        ).first()
        
        if not camera:
            raise HTTPException(
                status_code=404,
                detail="Camera not found"
            )
        
        camera.is_active = active
        db.commit()
        
        return {
            "success": True,
            "camera_name": camera.camera_name,
            "is_active": camera.is_active,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update camera: {str(e)}"
        )
    finally:
        db.close()

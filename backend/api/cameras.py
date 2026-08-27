"""
Camera management API endpoints.

Manage camera configurations, status, and stream monitoring.
"""

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from backend.database.session import SessionLocal
from backend.database.models import CameraStream


def check_camera_online(camera_id: int) -> bool:
    import os
    import time
    from config.URLs import STORAGE_PATH
    status_path = os.path.join(STORAGE_PATH, f"status_{camera_id}.txt")
    if os.path.exists(status_path):
        try:
            mtime = os.path.getmtime(status_path)
            # If updated in the last 10 seconds
            if time.time() - mtime < 10:
                with open(status_path, "r") as f:
                    status = f.read().strip()
                return status == "online"
        except Exception:
            pass
    return False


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
                "rtsp_url": c.rtsp_url,
                "location": c.location,
                "is_active": c.is_active,
                "is_online": check_camera_online(c.id),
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
            "is_online": check_camera_online(camera_id),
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


import asyncio
import os
from fastapi.responses import StreamingResponse

@router.get("/{camera_id}/stream")
async def get_camera_stream(camera_id: int):
    """Serve a live MJPEG stream for a camera from its latest saved frame."""
    db = SessionLocal()
    try:
        camera = db.query(CameraStream).filter(CameraStream.id == camera_id).first()
        if not camera:
            raise HTTPException(status_code=404, detail="Camera not found")
        if not camera.is_active:
            raise HTTPException(status_code=400, detail="Camera stream is disabled")
    finally:
        db.close()

    async def frame_generator():
        import time
        from config.URLs import STORAGE_PATH
        live_path = os.path.join(STORAGE_PATH, f"live_{camera_id}.jpg")
        
        last_active_check = 0.0
        is_camera_active = True
        
        while True:
            # Periodically verify that the camera is still active in the database
            now = time.time()
            if now - last_active_check > 2.0:
                last_active_check = now
                db_session = SessionLocal()
                try:
                    cam = db_session.query(CameraStream).filter(CameraStream.id == camera_id).first()
                    is_camera_active = cam.is_active if cam else False
                except Exception:
                    pass
                finally:
                    db_session.close()
            
            if not is_camera_active:
                break
                
            frame_bytes = None
            if check_camera_online(camera_id) and os.path.exists(live_path):
                try:
                    with open(live_path, "rb") as f:
                        frame_bytes = f.read()
                except Exception:
                    pass
            else:
                try:
                    import cv2
                    import numpy as np
                    
                    # Create a dark placeholder image
                    img = np.zeros((360, 640, 3), dtype=np.uint8)
                    cv2.rectangle(img, (0, 0), (640, 360), (22, 23, 29), -1)
                    
                    text = "Camera offline"
                    font = cv2.FONT_HERSHEY_SIMPLEX
                    font_scale = 0.8
                    thickness = 2
                    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
                    text_x = (640 - text_size[0]) // 2
                    text_y = (360 + text_size[1]) // 2
                    
                    cv2.putText(
                        img,
                        text,
                        (text_x, text_y),
                        font,
                        font_scale,
                        (80, 80, 240),
                        thickness,
                        cv2.LINE_AA
                    )
                    
                    _, jpeg = cv2.imencode('.jpg', img)
                    frame_bytes = jpeg.tobytes()
                except Exception:
                    pass
            
            if frame_bytes:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            await asyncio.sleep(0.1)  # ~10 FPS limit

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, private",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


from pydantic import BaseModel

class CameraUpdate(BaseModel):
    camera_name: str = None
    rtsp_url: str = None
    location: str = None
    is_active: bool = None


@router.put("/update/{camera_id}")
async def update_camera(camera_id: int, data: CameraUpdate):
    """
    Update a camera configuration.
    """
    db = SessionLocal()
    try:
        camera = db.query(CameraStream).filter(CameraStream.id == camera_id).first()
        if not camera:
            raise HTTPException(
                status_code=404,
                detail="Camera not found"
            )
        
        if data.camera_name is not None:
            # Check if name is taken by another camera
            existing = db.query(CameraStream).filter(
                CameraStream.camera_name == data.camera_name,
                CameraStream.id != camera_id
            ).first()
            if existing:
                raise HTTPException(
                    status_code=400,
                    detail=f"Camera '{data.camera_name}' already exists"
                )
            camera.camera_name = data.camera_name
            
        if data.rtsp_url is not None:
            camera.rtsp_url = data.rtsp_url
            
        if data.location is not None:
            camera.location = data.location
            
        if data.is_active is not None:
            camera.is_active = data.is_active
            
        db.commit()
        db.refresh(camera)
        
        return {
            "success": True,
            "id": camera.id,
            "camera_name": camera.camera_name,
            "location": camera.location,
            "is_active": camera.is_active,
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to update camera: {str(e)}"
        )
    finally:
        db.close()


@router.delete("/delete/{camera_id}")
async def delete_camera(camera_id: int):
    """
    Delete a camera configuration and its related observations and attendances.
    """
    db = SessionLocal()
    try:
        camera = db.query(CameraStream).filter(CameraStream.id == camera_id).first()
        if not camera:
            raise HTTPException(
                status_code=404,
                detail="Camera not found"
            )
        
        from backend.database.models import Observation, Attendance
        # Delete related observations and attendances to prevent foreign key errors
        db.query(Observation).filter(Observation.camera_id == camera_id).delete()
        db.query(Attendance).filter(Attendance.camera_id == camera_id).delete()
        
        db.delete(camera)
        db.commit()
        
        return {
            "success": True,
            "message": f"Camera '{camera_id}' successfully deleted"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete camera: {str(e)}"
        )
    finally:
        db.close()

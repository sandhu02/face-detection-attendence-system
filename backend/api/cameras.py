"""
Camera management API endpoints.

Manage camera configurations, status, and stream monitoring.
"""

import asyncio
import time
from typing import Dict, Tuple, Optional
from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database.session import SessionLocal
from backend.database.models import CameraStream


class StreamManager:
    def __init__(self):
        self.active_connections = {}  # camera_id -> WebSocket
        self.latest_frames = {}       # camera_id -> bytes
        self._subscribers = {}        # camera_id -> Set[asyncio.Queue]

    def subscribe(self, camera_id: int) -> asyncio.Queue:
        q = asyncio.Queue(maxsize=1)
        if camera_id not in self._subscribers:
            self._subscribers[camera_id] = set()
        self._subscribers[camera_id].add(q)
        # Pre-seed with latest frame if available for instant display
        if camera_id in self.latest_frames:
            try:
                q.put_nowait(self.latest_frames[camera_id])
            except asyncio.QueueFull:
                pass
        return q

    def unsubscribe(self, camera_id: int, q: asyncio.Queue):
        if camera_id in self._subscribers:
            self._subscribers[camera_id].discard(q)
            if not self._subscribers[camera_id]:
                del self._subscribers[camera_id]

    async def update_frame(self, camera_id: int, frame_bytes: bytes):
        self.latest_frames[camera_id] = frame_bytes
        subscribers = list(self._subscribers.get(camera_id, set()))
        for q in subscribers:
            if q.full():
                try:
                    q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
            try:
                q.put_nowait(frame_bytes)
            except asyncio.QueueFull:
                pass

    def register_feed(self, camera_id: int, websocket: WebSocket):
        self.active_connections[camera_id] = websocket

    def unregister_feed(self, camera_id: int):
        if camera_id in self.active_connections:
            del self.active_connections[camera_id]
        if camera_id in self.latest_frames:
            del self.latest_frames[camera_id]

    def is_online(self, camera_id: int) -> bool:
        return camera_id in self.active_connections


stream_manager = StreamManager()

# In-memory camera status cache with TTL and immediate invalidation
_camera_active_cache: Dict[int, Tuple[bool, float]] = {}
_CAMERA_STATUS_CACHE_TTL = 10.0

def get_camera_active_status(camera_id: int) -> bool:
    now = time.time()
    if camera_id in _camera_active_cache:
        is_active, cached_at = _camera_active_cache[camera_id]
        if now - cached_at < _CAMERA_STATUS_CACHE_TTL:
            return is_active

    db = SessionLocal()
    try:
        cam = db.query(CameraStream).filter(CameraStream.id == camera_id).first()
        is_active = cam.is_active if cam else False
        _camera_active_cache[camera_id] = (is_active, now)
        return is_active
    except Exception:
        return True
    finally:
        db.close()

def invalidate_camera_active_cache(camera_id: Optional[int] = None):
    if camera_id is None:
        _camera_active_cache.clear()
    else:
        _camera_active_cache.pop(camera_id, None)

def check_camera_online(camera_id: int) -> bool:
    return stream_manager.is_online(camera_id)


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
        invalidate_camera_active_cache(camera_id)
        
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


@router.get("/{camera_id}/stream")
async def get_camera_stream(camera_id: int):
    """Serve a live MJPEG stream for a camera from its in-memory frames."""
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
        q = stream_manager.subscribe(camera_id)
        last_active_check = 0.0
        is_camera_active = True
        offline_start_time = None
        
        try:
            while True:
                # Periodically verify that the camera is still active in memory cache
                now = time.time()
                if now - last_active_check > 2.0:
                    last_active_check = now
                    is_camera_active = get_camera_active_status(camera_id)
                
                if not is_camera_active:
                    break
                
                # Grace period: allow up to 5 seconds of offline before ending the stream
                if not check_camera_online(camera_id):
                    if offline_start_time is None:
                        offline_start_time = now
                    elif now - offline_start_time > 5.0:
                        break
                else:
                    offline_start_time = None
                    
                try:
                    # Block until a new frame is available (or timeout)
                    frame_bytes = await asyncio.wait_for(q.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                
                if frame_bytes is None:
                    # Treat as a temporary blip — keep waiting
                    continue
                
                if frame_bytes:
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        finally:
            stream_manager.unsubscribe(camera_id, q)

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={
            "Cache-Control": "no-cache, no-store, must-revalidate, private",
            "Pragma": "no-cache",
            "Expires": "0"
        }
    )


@router.websocket("/{camera_id}/feed")
async def camera_feed_websocket(websocket: WebSocket, camera_id: int):
    """WebSocket endpoint for receiving camera frames from the vision process."""
    await websocket.accept()
    stream_manager.register_feed(camera_id, websocket)
    try:
        while True:
            # Receive binary frame data
            data = await websocket.receive_bytes()
            await stream_manager.update_frame(camera_id, data)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        stream_manager.unregister_feed(camera_id)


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
        invalidate_camera_active_cache(camera_id)
        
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
        # Disassociate/delete related attendances and observations to prevent foreign key errors
        obs_subquery = db.query(Observation.id).filter(Observation.camera_id == camera_id).subquery()
        db.query(Attendance).filter(Attendance.first_observation_id.in_(obs_subquery)).update(
            {Attendance.first_observation_id: None},
            synchronize_session=False
        )
        db.query(Attendance).filter(Attendance.camera_id == camera_id).delete(synchronize_session=False)
        db.query(Observation).filter(Observation.camera_id == camera_id).delete(synchronize_session=False)
        
        db.delete(camera)
        db.commit()
        invalidate_camera_active_cache(camera_id)
        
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

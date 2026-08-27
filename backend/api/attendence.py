"""
Attendance management API endpoints.

Record, query, and manage attendance events.
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime, timedelta

from backend.database.session import SessionLocal
from backend.database.models import Attendance, Person, Observation


router = APIRouter(
    prefix="/attendance",
    tags=["Attendance"]
)


@router.get("/today")
async def get_today_attendance(person_type: str = None):
    """
    Get attendance records for today.
    
    Args:
        person_type: Filter by type (student/teacher/staff)
    
    Returns:
        List of attendance records for today
    """
    db = SessionLocal()
    try:
        # Get start of today
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)
        
        query = db.query(Attendance).filter(
            Attendance.first_entry_time >= today_start,
            Attendance.first_entry_time < today_end,
        )
        
        if person_type:
            query = query.join(Person).filter(Person.person_type == person_type)
        
        records = query.all()
        
        return [
            {
                "id": r.id,
                "person_id": r.person.person_id if r.person else None,
                "person_name": r.person.name if r.person else "Unknown",
                "camera_name": r.camera.camera_name if r.camera else "Unknown",
                "first_entry_time": r.first_entry_time.isoformat() + "Z",
                "is_confirmed": r.is_confirmed,
            }
            for r in records
        ]
    finally:
        db.close()


@router.get("/person/{person_id}")
async def get_person_attendance(
    person_id: str,
    days: int = 7,
):
    """
    Get attendance records for a specific person.
    
    Args:
        person_id: Person's ID
        days: Number of days to look back (default 7)
    
    Returns:
        List of attendance records for the person
    """
    db = SessionLocal()
    try:
        # Find person
        person = db.query(Person).filter(
            Person.person_id == person_id
        ).first()
        
        if not person:
            raise HTTPException(
                status_code=404,
                detail="Person not found"
            )
        
        # Get attendance records
        cutoff = datetime.utcnow() - timedelta(days=days)
        records = db.query(Attendance).filter(
            Attendance.person_id == person.id,
            Attendance.first_entry_time >= cutoff,
        ).order_by(Attendance.first_entry_time.desc()).all()
        
        return {
            "person_id": person.person_id,
            "person_name": person.name,
            "total_entries": len(records),
            "records": [
                {
                    "id": r.id,
                    "camera_name": r.camera.camera_name if r.camera else "Unknown",
                    "first_entry_time": r.first_entry_time.isoformat() + "Z",
                    "is_confirmed": r.is_confirmed,
                }
                for r in records
            ],
        }
    finally:
        db.close()


@router.post("/record")
async def record_attendance(
    person_id: int,
    camera_id: int,
    observation_id: int = None,
):
    """
    Record an attendance event.
    
    Args:
        person_id: Person database ID
        camera_id: Camera ID
        observation_id: Optional observation ID to link
    
    Returns:
        Created attendance record
    """
    db = SessionLocal()
    try:
        # Verify person exists
        person = db.query(Person).filter(Person.id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        
        # Check for duplicate today from same camera
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        existing = db.query(Attendance).filter(
            Attendance.person_id == person_id,
            Attendance.camera_id == camera_id,
            Attendance.first_entry_time >= today_start,
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Attendance already recorded today for this person at this camera"
            )
        
        # Create attendance record
        attendance = Attendance(
            person_id=person_id,
            camera_id=camera_id,
            first_observation_id=observation_id,
            first_entry_time=datetime.utcnow(),
            is_confirmed=True,
        )
        
        db.add(attendance)
        db.commit()
        
        return {
            "success": True,
            "attendance_id": attendance.id,
            "person_id": person.person_id,
            "first_entry_time": attendance.first_entry_time.isoformat() + "Z",
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to record attendance: {str(e)}"
        )
    finally:
        db.close()


@router.get("/summary")
async def get_attendance_summary(
    start_date: str = None,
    end_date: str = None,
):
    """
    Get attendance summary for a date range.
    
    Args:
        start_date: ISO format date (default 7 days ago)
        end_date: ISO format date (default today)
    
    Returns:
        Attendance summary statistics
    """
    db = SessionLocal()
    try:
        # Parse dates
        if end_date:
            end = datetime.fromisoformat(end_date)
        else:
            end = datetime.utcnow()
        
        if start_date:
            start = datetime.fromisoformat(start_date)
        else:
            start = end - timedelta(days=7)
        
        # Query attendance
        records = db.query(Attendance).filter(
            Attendance.first_entry_time >= start,
            Attendance.first_entry_time <= end,
        ).all()
        
        # Count by person type
        from sqlalchemy import func
        by_type = db.query(
            Person.person_type,
            func.count(Attendance.id)
        ).join(
            Person, Attendance.person_id == Person.id
        ).filter(
            Attendance.first_entry_time >= start,
            Attendance.first_entry_time <= end,
        ).group_by(
            Person.person_type
        ).all()
        
        return {
            "period": {
                "start": start.isoformat(),
                "end": end.isoformat(),
            },
            "total_entries": len(records),
            "by_type": {
                ptype: count
                for ptype, count in by_type
            },
        }
    finally:
        db.close()


from pydantic import BaseModel

class ResolveUnknownRequest(BaseModel):
    person_id: str  # The unique string ID (e.g., student ID STU001)

@router.get("/history")
async def get_attendance_history(
    start_date: str = None,
    end_date: str = None,
    person_type: str = None,
    camera_id: int = None,
    search: str = None,
):
    """Get historical attendance records with filters."""
    db = SessionLocal()
    try:
        query = db.query(Attendance).join(Person)
        
        if start_date:
            try:
                start = datetime.fromisoformat(start_date)
                query = query.filter(Attendance.first_entry_time >= start)
            except ValueError:
                pass
                
        if end_date:
            try:
                # Add 1 day to end date to make filter inclusive
                end = datetime.fromisoformat(end_date) + timedelta(days=1)
                query = query.filter(Attendance.first_entry_time < end)
            except ValueError:
                pass
                
        if person_type:
            query = query.filter(Person.person_type == person_type)
            
        if camera_id:
            query = query.filter(Attendance.camera_id == camera_id)
            
        if search:
            query = query.filter(
                (Person.name.ilike(f"%{search}%")) |
                (Person.person_id.ilike(f"%{search}%"))
            )
            
        records = query.order_by(Attendance.first_entry_time.desc()).all()
        
        return [
            {
                "id": r.id,
                "person_id": r.person.person_id if r.person else None,
                "person_name": r.person.name if r.person else "Unknown",
                "person_type": r.person.person_type if r.person else None,
                "department": r.person.department if r.person else None,
                "camera_name": r.camera.camera_name if r.camera else "Unknown",
                "first_entry_time": r.first_entry_time.isoformat() + "Z",
                "is_confirmed": r.is_confirmed,
                "notes": r.notes,
            }
            for r in records
        ]
    finally:
        db.close()

@router.get("/unknown")
async def get_unknown_observations():
    """List all face observations marked as unknown."""
    db = SessionLocal()
    try:
        obs = db.query(Observation).filter(
            Observation.is_unknown == True
        ).order_by(Observation.observed_at.desc()).all()
        
        return [
            {
                "id": o.id,
                "camera_id": o.camera_id,
                "camera_name": o.camera.camera_name if o.camera else "Unknown",
                "observed_at": o.observed_at.isoformat() + "Z",
                "snapshot_path": o.snapshot_path,
                "confidence": o.confidence,
                "quality_score": o.quality_score,
            }
            for o in obs
        ]
    finally:
        db.close()

@router.post("/resolve/{observation_id}")
async def resolve_unknown_face(observation_id: int, req: ResolveUnknownRequest):
    """Associate an unknown face observation with an existing registered person."""
    db = SessionLocal()
    try:
        # Find person
        person = db.query(Person).filter(Person.person_id == req.person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail=f"Person with ID '{req.person_id}' not found")
            
        # Find observation
        obs = db.query(Observation).filter(Observation.id == observation_id).first()
        if not obs:
            raise HTTPException(status_code=404, detail="Observation not found")
            
        if not obs.is_unknown:
            raise HTTPException(status_code=400, detail="This observation is already associated with a person")
            
        # Update observation
        obs.person_id = person.id
        obs.is_unknown = False
        
        # Check if attendance already exists for this person on the day of the observation
        obs_date = obs.observed_at.replace(hour=0, minute=0, second=0, microsecond=0)
        obs_end = obs_date + timedelta(days=1)
        
        attendance = db.query(Attendance).filter(
            Attendance.person_id == person.id,
            Attendance.first_entry_time >= obs_date,
            Attendance.first_entry_time < obs_end
        ).first()
        
        if not attendance:
            # Create a new attendance record
            attendance = Attendance(
                person_id=person.id,
                camera_id=obs.camera_id,
                first_observation_id=obs.id,
                first_entry_time=obs.observed_at,
                is_confirmed=True,
                notes=f"Resolved manually by Admin from unknown face on {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            db.add(attendance)
            
        db.commit()
        return {
            "success": True,
            "message": f"Successfully associated unknown observation with person '{person.name}'",
            "attendance_created": attendance is not None
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to resolve unknown face: {str(e)}")
    finally:
        db.close()


@router.delete("/discard/{observation_id}")
async def discard_unknown_face(observation_id: int):
    """Discard an unknown face observation by deleting it and its snapshot on disk."""
    db = SessionLocal()
    try:
        # Find observation
        obs = db.query(Observation).filter(Observation.id == observation_id).first()
        if not obs:
            raise HTTPException(status_code=404, detail="Observation not found")
            
        # Delete snapshot from disk if it exists
        if obs.snapshot_path:
            import os
            # snapshot_path is like "/storage/unknown/obs_x.jpg", clean up leading slash
            relative_path = obs.snapshot_path.lstrip("/")
            if os.path.exists(relative_path):
                try:
                    os.remove(relative_path)
                except Exception as ex:
                    print(f"Error removing snapshot image {relative_path}: {ex}")
                    
        # Delete the observation record
        db.delete(obs)
        db.commit()
        return {"success": True, "message": "Unknown face observation discarded successfully"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to discard unknown face: {str(e)}")
    finally:
        db.close()

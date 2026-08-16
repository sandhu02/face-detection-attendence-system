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
                "first_entry_time": r.first_entry_time.isoformat(),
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
                    "first_entry_time": r.first_entry_time.isoformat(),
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
            "first_entry_time": attendance.first_entry_time.isoformat(),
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

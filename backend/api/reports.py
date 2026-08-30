import csv
import io
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from backend.database.session import SessionLocal
from backend.database.models import Attendance, Person, CameraStream, Observation, PersonType

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

@router.get("/summary")
async def get_summary():
    """Get high-level summary statistics for the dashboard dashboard."""
    db = SessionLocal()
    try:
        # 1. Total Registered and Active Persons
        total_students = db.query(Person).filter(
            Person.person_type == PersonType.STUDENT,
            Person.is_active == True
        ).count()
        
        total_staff = db.query(Person).filter(
            Person.person_type.in_([PersonType.TEACHER, PersonType.STAFF]),
            Person.is_active == True
        ).count()
        
        total_active_people = total_students + total_staff

        # 2. Today's Dates
        # We define today in UTC (aligns with database timestamps)
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)

        # 3. Present Today (Distinct people recorded in Attendance)
        present_today = db.query(Attendance.person_id).filter(
            Attendance.first_entry_time >= today_start,
            Attendance.first_entry_time < today_end
        ).distinct().count()

        # Present today by type (distinct people)
        present_students = db.query(Attendance.person_id).join(Person).filter(
            Attendance.first_entry_time >= today_start,
            Attendance.first_entry_time < today_end,
            Person.person_type == PersonType.STUDENT
        ).distinct().count()

        present_staff = db.query(Attendance.person_id).join(Person).filter(
            Attendance.first_entry_time >= today_start,
            Attendance.first_entry_time < today_end,
            Person.person_type.in_([PersonType.TEACHER, PersonType.STAFF])
        ).distinct().count()

        # 4. Unknown faces today (is_unknown Observations)
        unknown_today = db.query(Observation).filter(
            Observation.is_unknown == True,
            Observation.observed_at >= today_start,
            Observation.observed_at < today_end
        ).count()

        # 5. Camera Statuses
        active_cameras = db.query(CameraStream).filter(CameraStream.is_active == True).count()
        inactive_cameras = db.query(CameraStream).filter(CameraStream.is_active == False).count()

        # 6. Weekly Attendance Trend (Last 7 Days - distinct persons per day)
        weekly_trend = []
        for i in range(6, -1, -1):
            day_start = today_start - timedelta(days=i)
            day_end = day_start + timedelta(days=1)
            day_present = db.query(Attendance.person_id).filter(
                Attendance.first_entry_time >= day_start,
                Attendance.first_entry_time < day_end,
                Attendance.person_id.isnot(None)
            ).distinct().count()
            weekly_trend.append({
                "date": day_start.strftime("%Y-%m-%d"),
                "day_name": day_start.strftime("%a"),
                "count": day_present
            })

        return {
            "counts": {
                "total_students": total_students,
                "total_staff": total_staff,
                "total_active": total_active_people,
                "present_today": present_today,
                "present_students": present_students,
                "present_staff": present_staff,
                "absent_today": max(0, total_active_people - present_today),
                "unknown_today": unknown_today,
                "active_cameras": active_cameras,
                "inactive_cameras": inactive_cameras,
            },
            "presence_rate": round((present_today / total_active_people * 100), 1) if total_active_people > 0 else 0,
            "weekly_trend": weekly_trend
        }
    finally:
        db.close()

@router.get("/export")
async def export_csv(
    start_date: str = Query(None, description="ISO date format YYYY-MM-DD"),
    end_date: str = Query(None, description="ISO date format YYYY-MM-DD"),
    person_type: str = Query(None, description="Filter by student/teacher/staff")
):
    """Export attendance data as a downloadable CSV file."""
    db = SessionLocal()
    try:
        query = db.query(Attendance).options(
            joinedload(Attendance.person),
            joinedload(Attendance.camera)
        ).outerjoin(Person)
        
        # Apply date filters
        if start_date:
            try:
                start = datetime.fromisoformat(start_date)
                query = query.filter(Attendance.first_entry_time >= start)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid start_date format, use YYYY-MM-DD")
                
        if end_date:
            try:
                # Extend end to include the entire day
                end = datetime.fromisoformat(end_date) + timedelta(days=1)
                query = query.filter(Attendance.first_entry_time < end)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid end_date format, use YYYY-MM-DD")
                
        if person_type:
            query = query.filter(Person.person_type == person_type)

        records = query.order_by(Attendance.first_entry_time.desc()).all()

        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write CSV Headers
        writer.writerow([
            "Attendance ID",
            "Person ID",
            "Name",
            "Type",
            "Department",
            "Camera Source",
            "Location",
            "First Entry Time (UTC)",
            "Status"
        ])
        
        # Write CSV rows
        for r in records:
            writer.writerow([
                r.id,
                r.person.person_id if r.person else "N/A",
                r.person.name if r.person else "Unknown",
                r.person.person_type if r.person else "Unknown",
                r.person.department if r.person else "N/A",
                r.camera.camera_name if r.camera else "Unknown",
                r.camera.location if r.camera else "Unknown",
                r.first_entry_time.strftime("%Y-%m-%d %H:%M:%S"),
                "Present" if r.is_confirmed else "Unconfirmed"
            ])
            
        output.seek(0)
        
        filename = f"attendance_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        headers = {
            "Content-Disposition": f"attachment; filename={filename}"
        }
        
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers=headers
        )
    finally:
        db.close()

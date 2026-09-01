import cv2
import numpy as np
import os
import json
from datetime import datetime
from typing import List, Optional, Union

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session, selectinload
from backend.database.session import SessionLocal
from backend.database.models import Person, FaceEmbedding, Observation, Attendance
from backend.services.recognition import RecognitionService
from config.URLs import ENROLLMENT_PHOTO_PATH


router = APIRouter(
    prefix="/people",
    tags=["People"]
)

recognition_service = RecognitionService()


@router.post("/enroll")
async def enroll_person(
    person_id: str = Form(...),
    name: str = Form(...),
    person_type: str = Form("student"),
    department: str = Form(None),
    images: List[UploadFile] = File(None),
    image: UploadFile = File(None),
    labels: str = Form(None),
    # Student fields
    admission_number: str = Form(None),
    gender: str = Form(None),
    grade: str = Form(None),
    class_name: str = Form(None),
    section: str = Form(None),
    academic_session: str = Form(None),
    status: str = Form(None),
    assigned_entrance_policy: str = Form(None),
    # Employee fields
    employee_id: str = Form(None),
    designation: str = Form(None),
    shift: str = Form(None),
    grace_period: int = Form(None),
    joining_date: str = Form(None),
):
    """
    Enroll a new person with multiple face images (minimum 4, maximum 7).
    """
    upload_files = []
    if images:
        upload_files.extend(images)
    if image:
        upload_files.append(image)

    if not upload_files:
        raise HTTPException(
            status_code=400,
            detail="No enrollment images provided. Please provide between 4 and 7 face photos."
        )

    if len(upload_files) < 4:
        raise HTTPException(
            status_code=400,
            detail=f"At least 4 photos are required for enrollment (received {len(upload_files)})."
        )

    if len(upload_files) > 7:
        raise HTTPException(
            status_code=400,
            detail=f"A maximum of 7 photos are permitted for enrollment (received {len(upload_files)})."
        )

    # Decode all uploaded images
    decoded_frames = []
    for idx, f in enumerate(upload_files):
        contents = await f.read()
        image_array = np.frombuffer(contents, dtype=np.uint8)
        frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if frame is None:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid image file at position {idx+1} ({f.filename or 'unnamed'})"
            )
        decoded_frames.append(frame)

    parsed_labels = None
    if labels:
        try:
            parsed_labels = json.loads(labels) if labels.startswith("[") else [l.strip() for l in labels.split(",")]
        except Exception:
            parsed_labels = [l.strip() for l in labels.split(",")]

    parsed_joining_date = None
    if joining_date:
        try:
            parsed_joining_date = datetime.fromisoformat(joining_date)
        except ValueError:
            pass

    result = recognition_service.enroll_person(
        person_id=person_id,
        name=name,
        images=decoded_frames,
        person_type=person_type,
        department=department,
        admission_number=admission_number,
        gender=gender,
        grade=grade,
        class_name=class_name,
        section=section,
        academic_session=academic_session,
        status=status,
        assigned_entrance_policy=assigned_entrance_policy,
        employee_id=employee_id,
        designation=designation,
        shift=shift,
        grace_period=grace_period,
        joining_date=parsed_joining_date,
        labels=parsed_labels,
    )

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result.get("message", "Enrollment failed")
        )

    return result


@router.post("/recognize")
async def recognize_person(
    image: UploadFile = File(...),
    threshold: float = Form(None),
):
    """
    Recognize a person from an image.
    
    Args:
        image: JPEG/PNG image file
        threshold: Optional confidence threshold override
    
    Returns:
        Recognition result with person_id, name, and confidence
    """
    contents = await image.read()
    image_array = np.frombuffer(contents, dtype=np.uint8)
    frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if frame is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    result = recognition_service.recognize_person(
        image=frame,
        confidence_threshold=threshold,
    )

    if not result.get("success", False):
        raise HTTPException(
            status_code=500,
            detail=result.get("message", "Recognition failed")
        )

    return result


@router.get("/list")
async def list_people(
    person_type: str = None,
    active_only: bool = True,
):
    """
    List enrolled people.
    
    Args:
        person_type: Filter by type (student/teacher/staff)
        active_only: Only return active people
    
    Returns:
        List of people with ID and name
    """
    db = SessionLocal()
    try:
        query = db.query(Person).options(selectinload(Person.embeddings))
        
        if active_only:
            query = query.filter(Person.is_active == True)
        
        if person_type:
            query = query.filter(Person.person_type == person_type)
        
        people = query.all()
        
        return [
            {
                "person_id": p.person_id,
                "name": p.name,
                "person_type": p.person_type,
                "department": p.department,
                "is_active": p.is_active,
                "enrollment_date": p.enrollment_date.isoformat(),
                "num_embeddings": len(p.embeddings),
                # Student fields
                "admission_number": p.admission_number,
                "gender": p.gender,
                "grade": p.grade,
                "class_name": p.class_name,
                "section": p.section,
                "academic_session": p.academic_session,
                "status": p.status,
                "assigned_entrance_policy": p.assigned_entrance_policy,
                # Employee fields
                "employee_id": p.employee_id,
                "designation": p.designation,
                "shift": p.shift,
                "grace_period": p.grace_period,
                "joining_date": p.joining_date.isoformat() if p.joining_date else None,
            }
            for p in people
        ]
    finally:
        db.close()


@router.get("/detail/{person_id}")
async def get_person_detail(person_id: str):
    """
    Get detailed information about a person.
    
    Args:
        person_id: Person's ID
    
    Returns:
        Person details including enrollment images
    """
    db = SessionLocal()
    try:
        person = db.query(Person).options(selectinload(Person.embeddings)).filter(
            Person.person_id == person_id
        ).first()
        
        if not person:
            raise HTTPException(
                status_code=404,
                detail="Person not found"
            )
        
        embeddings = db.query(FaceEmbedding).filter(
            FaceEmbedding.person_id == person.id
        ).all()
        
        return {
            "person_id": person.person_id,
            "name": person.name,
            "person_type": person.person_type,
            "department": person.department,
            "is_active": person.is_active,
            "enrollment_date": person.enrollment_date.isoformat(),
            # Student fields
            "admission_number": person.admission_number,
            "gender": person.gender,
            "grade": person.grade,
            "class_name": person.class_name,
            "section": person.section,
            "academic_session": person.academic_session,
            "status": person.status,
            "assigned_entrance_policy": person.assigned_entrance_policy,
            # Employee fields
            "employee_id": person.employee_id,
            "designation": person.designation,
            "shift": person.shift,
            "grace_period": person.grace_period,
            "joining_date": person.joining_date.isoformat() if person.joining_date else None,
            "embeddings": [
                {
                    "id": e.id,
                    "quality_score": e.quality_score,
                    "image_path": e.image_path,
                    "created_at": e.created_at.isoformat(),
                }
                for e in embeddings
            ],
        }
    finally:
        db.close()


from pydantic import BaseModel

class PersonUpdate(BaseModel):
    name: str = None
    person_type: str = None
    department: str = None
    is_active: bool = None
    # Student fields
    admission_number: str = None
    gender: str = None
    grade: str = None
    class_name: str = None
    section: str = None
    academic_session: str = None
    status: str = None
    assigned_entrance_policy: str = None
    # Employee fields
    employee_id: str = None
    designation: str = None
    shift: str = None
    grace_period: int = None
    joining_date: str = None

@router.put("/update/{person_id}")
async def update_person(person_id: str, data: PersonUpdate):
    """Update detailed information about a person."""
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.person_id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        
        if data.name is not None:
            person.name = data.name
        if data.person_type is not None:
            person.person_type = data.person_type
        if data.department is not None:
            person.department = data.department
        if data.is_active is not None:
            person.is_active = data.is_active
            
        # Student specific fields
        if data.admission_number is not None:
            person.admission_number = data.admission_number
        if data.gender is not None:
            person.gender = data.gender
        if data.grade is not None:
            person.grade = data.grade
        if data.class_name is not None:
            person.class_name = data.class_name
        if data.section is not None:
            person.section = data.section
        if data.academic_session is not None:
            person.academic_session = data.academic_session
        if data.status is not None:
            person.status = data.status
        if data.assigned_entrance_policy is not None:
            person.assigned_entrance_policy = data.assigned_entrance_policy
            
        # Employee specific fields
        if data.employee_id is not None:
            person.employee_id = data.employee_id
        if data.designation is not None:
            person.designation = data.designation
        if data.shift is not None:
            person.shift = data.shift
        if data.grace_period is not None:
            person.grace_period = data.grace_period
        if data.joining_date is not None:
            if data.joining_date == "":
                person.joining_date = None
            else:
                try:
                    person.joining_date = datetime.fromisoformat(data.joining_date)
                except ValueError:
                    pass
            
        db.commit()
        db.refresh(person)
        recognition_service.embedding_cache.refresh()
        
        return {
            "success": True,
            "person_id": person.person_id,
            "name": person.name,
            "person_type": person.person_type,
            "department": person.department,
            "is_active": person.is_active,
            "admission_number": person.admission_number,
            "gender": person.gender,
            "grade": person.grade,
            "class_name": person.class_name,
            "section": person.section,
            "academic_session": person.academic_session,
            "status": person.status,
            "assigned_entrance_policy": person.assigned_entrance_policy,
            "employee_id": person.employee_id,
            "designation": person.designation,
            "shift": person.shift,
            "grace_period": person.grace_period,
            "joining_date": person.joining_date.isoformat() if person.joining_date else None,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to update person: {str(e)}")
    finally:
        db.close()

@router.put("/toggle/{person_id}")
async def toggle_person_status(person_id: str, active: bool):
    """Toggle the active status of a person."""
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.person_id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        
        person.is_active = active
        db.commit()
        
        # Refresh the recognition cache so inactive people are not matched
        recognition_service.embedding_cache.refresh()
        
        return {
            "success": True,
            "person_id": person.person_id,
            "is_active": person.is_active
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to toggle status: {str(e)}")
    finally:
        db.close()

@router.delete("/delete/{person_id}")
async def delete_person(person_id: str):
    """Delete a person, their database embeddings, and their photos on disk."""
    db = SessionLocal()
    try:
        person = db.query(Person).filter(Person.person_id == person_id).first()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        
        # 1. Delete associated enrollment images on disk
        for e in person.embeddings:
            if e.image_path and os.path.exists(e.image_path):
                try:
                    os.remove(e.image_path)
                except Exception as ex:
                    print(f"Error removing image file {e.image_path}: {ex}")
        
        # Delete the folder if it's empty
        import re
        safe_id = re.sub(r'[^a-zA-Z0-9_\-]', '_', person_id)
        person_folder = os.path.join(ENROLLMENT_PHOTO_PATH, safe_id)
        if os.path.exists(person_folder):
            try:
                # Remove folder if empty
                if not os.listdir(person_folder):
                    os.rmdir(person_folder)
            except Exception as ex:
                print(f"Error removing folder {person_folder}: {ex}")

        # 2. Delete database records (cascaded manually if not configured in DB)
        # Delete embeddings
        db.query(FaceEmbedding).filter(FaceEmbedding.person_id == person.id).delete()
        # Nullify/Delete attendance logs and observations (or let DB handle it, or delete them to maintain foreign key integrity)
        # Note: Person is referenced in observations and attendances. Let's nullify them.
        db.query(Observation).filter(Observation.person_id == person.id).update({Observation.person_id: None})
        db.query(Attendance).filter(Attendance.person_id == person.id).update({Attendance.person_id: None})
        
        # Delete person
        db.delete(person)
        db.commit()
        
        # Refresh the embedding cache
        recognition_service.embedding_cache.refresh()
        
        return {
            "success": True,
            "message": f"Person '{person_id}' successfully deleted"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete person: {str(e)}")
    finally:
        db.close()

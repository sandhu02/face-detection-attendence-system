import cv2
import numpy as np

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from backend.database.session import SessionLocal
from backend.database.models import Person, FaceEmbedding
from backend.services.recognition import RecognitionService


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
    image: UploadFile = File(...),
):
    """
    Enroll a new person with a face image.
    
    Args:
        person_id: Unique ID (student number, employee ID, etc.)
        name: Full name
        person_type: Type (student/teacher/staff)
        department: Department/program
        image: JPEG/PNG image file with face
    
    Returns:
        Enrollment result with quality score and status
    """
    # Read uploaded image
    contents = await image.read()
    image_array = np.frombuffer(contents, dtype=np.uint8)
    frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if frame is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    result = recognition_service.enroll_person(
        person_id=person_id,
        name=name,
        image=frame,
        person_type=person_type,
        department=department,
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
        query = db.query(Person)
        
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
        person = db.query(Person).filter(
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
            
        db.commit()
        db.refresh(person)
        recognition_service.embedding_cache.refresh()
        
        return {
            "success": True,
            "person_id": person.person_id,
            "name": person.name,
            "person_type": person.person_type,
            "department": person.department,
            "is_active": person.is_active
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
        person_folder = os.path.join(ENROLLMENT_PHOTO_PATH, person_id)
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

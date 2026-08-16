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

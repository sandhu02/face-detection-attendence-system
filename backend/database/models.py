from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, 
    ForeignKey, Text, Enum
)
from sqlalchemy.orm import declarative_base, relationship
from pgvector.sqlalchemy import Vector
import enum

Base = declarative_base()


class PersonType(str, enum.Enum):
    """Person type enumeration."""
    STUDENT = "student"
    TEACHER = "teacher"
    STAFF = "staff"


class Person(Base):
    """Base person record for enrollment."""
    
    __tablename__ = "persons"

    id = Column(Integer, primary_key=True)
    
    person_id = Column(
        String(50),
        unique=True,
        nullable=False
    )
    
    name = Column(
        String(100),
        nullable=False
    )
    
    person_type = Column(
        String(20),
        default=PersonType.STUDENT,
        nullable=False
    )
    
    department = Column(
        String(100),
        nullable=True
    )
    
    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )
    
    enrollment_date = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Student specific fields
    admission_number = Column(String(50), nullable=True)
    gender = Column(String(20), nullable=True)
    grade = Column(String(50), nullable=True)
    class_name = Column(String(50), nullable=True)
    section = Column(String(50), nullable=True)
    academic_session = Column(String(50), nullable=True)
    status = Column(String(50), nullable=True)
    assigned_entrance_policy = Column(String(100), nullable=True)

    # Employee specific fields
    employee_id = Column(String(50), nullable=True)
    designation = Column(String(100), nullable=True)
    shift = Column(String(50), nullable=True)
    grace_period = Column(Integer, nullable=True)
    joining_date = Column(DateTime, nullable=True)
    
    # Relationships
    embeddings = relationship("FaceEmbedding", back_populates="person")
    observations = relationship("Observation", back_populates="person")
    attendances = relationship("Attendance", back_populates="person")


class FaceEmbedding(Base):
    """Face embedding for a person (one embedding per high-quality enrollment image)."""
    
    __tablename__ = "face_embeddings"

    id = Column(Integer, primary_key=True)
    
    person_id = Column(
        Integer,
        ForeignKey("persons.id"),
        nullable=False
    )
    
    embedding = Column(
        Vector(512),
        nullable=False
    )
    
    quality_score = Column(
        Float,
        nullable=True
    )
    
    image_path = Column(
        String(255),
        nullable=True
    )
    
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationship
    person = relationship("Person", back_populates="embeddings")


class CameraStream(Base):
    """Configuration for each camera stream."""
    
    __tablename__ = "camera_streams"

    id = Column(Integer, primary_key=True)
    
    camera_name = Column(
        String(50),
        unique=True,
        nullable=False
    )
    
    rtsp_url = Column(
        String(500),
        nullable=False
    )
    
    location = Column(
        String(200),
        nullable=False
    )
    
    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )
    
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    observations = relationship("Observation", back_populates="camera")
    attendances = relationship("Attendance", back_populates="camera")


class Observation(Base):
    """A face observation from a camera at a specific time."""
    
    __tablename__ = "observations"

    id = Column(Integer, primary_key=True)
    
    camera_id = Column(
        Integer,
        ForeignKey("camera_streams.id"),
        nullable=False
    )
    
    person_id = Column(
        Integer,
        ForeignKey("persons.id"),
        nullable=True  # NULL if person is unknown
    )
    
    embedding = Column(
        Vector(512),
        nullable=False
    )
    
    confidence = Column(
        Float,
        nullable=False
    )
    
    quality_score = Column(
        Float,
        nullable=True
    )
    
    snapshot_path = Column(
        String(255),
        nullable=True
    )
    
    is_unknown = Column(
        Boolean,
        default=False,
        nullable=False
    )
    
    observed_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
    
    # Relationships
    camera = relationship("CameraStream", back_populates="observations")
    person = relationship("Person", back_populates="observations")


class Attendance(Base):
    """Attendance record (deduped from observations)."""
    
    __tablename__ = "attendances"

    id = Column(Integer, primary_key=True)
    
    person_id = Column(
        Integer,
        ForeignKey("persons.id"),
        nullable=True  # NULL if manually recorded as unknown
    )
    
    camera_id = Column(
        Integer,
        ForeignKey("camera_streams.id"),
        nullable=False
    )
    
    first_observation_id = Column(
        Integer,
        ForeignKey("observations.id"),
        nullable=True
    )
    
    first_entry_time = Column(
        DateTime,
        nullable=False,
        index=True
    )
    
    is_confirmed = Column(
        Boolean,
        default=False,
        nullable=False
    )
    
    notes = Column(
        Text,
        nullable=True
    )
    
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    # Relationships
    person = relationship("Person", back_populates="attendances")
    camera = relationship("CameraStream", back_populates="attendances")


# Legacy aliases for backward compatibility
Student = Person
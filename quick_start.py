#!/usr/bin/env python
"""
Quick start script for enrollment and face detection testing.

Usage:
    python quick_start.py [--help] [--enroll PATH_TO_IMAGE] [--recognize PATH_TO_IMAGE] [--camera]

Examples:
    # 1. Setup PostgreSQL with pgvector
    psql -U postgres -d attendance -c "CREATE EXTENSION vector;"

    # 2. Create .env file
    cp .env.example .env
    # Edit with your database URL and camera RTSP URLs

    # 3. Initialize system
    python init.py
    # Creates directories, initializes database

    # 4. Start API server
    uvicorn backend.main:app --reload
    # API at http://localhost:8000

    # 5. Test enrollment and recognition
    python quick_start.py --check        # System check
    python quick_start.py --enroll image.jpg  # Test enrollment
    python quick_start.py --recognize image.jpg  # Test recognition
    python quick_start.py --camera       # Test live camera    
"""

import sys
import argparse
import cv2
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file (check root and backend/)
root_dir = Path(__file__).resolve().parent
load_dotenv(dotenv_path=root_dir / ".env")
load_dotenv(dotenv_path=root_dir / "backend" / ".env")


def test_database():
    """Test database connection."""
    print("\n📊 Testing Database Connection...")
    try:
        from backend.database.session import SessionLocal
        from sqlalchemy import text
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        print("✓ Database connected successfully")
        return True
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return False

def test_api():
    """Test API server."""
    print("\n🔌 Testing API Server...")
    try:
        response = requests.get("http://localhost:8000/health", timeout=2)
        if response.status_code == 200:
            print("✓ API server is running")
            return True
    except Exception:
        pass
    print("✗ API server not running. Start with: uvicorn backend.main:app --reload")
    return False


def enroll_face(image_paths, person_id: str, name: str):
    """Enroll a person with multiple face images (minimum 4, maximum 7)."""
    print(f"\n👤 Enrolling person: {name} ({person_id})...")
    
    # Handle single path or list of paths
    if isinstance(image_paths, str):
        p = Path(image_paths)
        if p.is_dir():
            # If folder is provided, collect all jpg/png images
            valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
            found = [str(f) for f in p.iterdir() if f.suffix.lower() in valid_exts]
            image_paths = sorted(found)[:7]
        else:
            image_paths = [image_paths]
    
    # Validate file existence
    valid_paths = []
    for ip in image_paths:
        if not Path(ip).exists():
            print(f"✗ Image file not found: {ip}")
        else:
            valid_paths.append(ip)
            
    if len(valid_paths) < 4:
        print(f"✗ Multi-photo enrollment requires at least 4 photos (found {len(valid_paths)}).")
        print("  Please provide 4-7 photos covering frontal, left turn, right turn, chin down, etc.")
        return False
    if len(valid_paths) > 7:
        print(f"⚠ More than 7 photos provided. Using the first 7 photos.")
        valid_paths = valid_paths[:7]
    
    print(f"  Uploading {len(valid_paths)} photos for quality assessment and embedding generation...")
    
    file_handles = []
    try:
        files = []
        for path in valid_paths:
            fh = open(path, "rb")
            file_handles.append(fh)
            files.append(("images", (Path(path).name, fh, "image/jpeg")))
            
        data = {
            "person_id": person_id,
            "name": name,
            "person_type": "student",
        }
        response = requests.post(
            "http://localhost:8000/people/enroll",
            files=files,
            data=data,
            timeout=45,
        )
        
        # Check HTTP status code
        if response.status_code != 200:
            print(f"✗ HTTP Error {response.status_code}")
            print(f"  Response: {response.text}")
            return False
        
        result = response.json()
        if result.get("success"):
            print(f"✓ Enrollment successful!")
            print(f"  Enrolled Embeddings: {result.get('num_embeddings', len(valid_paths))}")
            if "quality_scores" in result:
                print(f"  Quality Scores: {result['quality_scores']}")
            if "diagnostics" in result:
                print("\n  Per-Photo Assessment:")
                for d in result["diagnostics"]:
                    status = "✓ OK" if d.get("success") else f"✗ FAIL ({d.get('error', 'Issue')})"
                    q_str = f" [Quality: {d['quality_score']:.2f}]" if "quality_score" in d else ""
                    print(f"    - {d.get('label', f'Photo {d.get(\"index\")}')}: {status}{q_str}")
            return True
        else:
            print(f"✗ Enrollment failed: {result.get('message', 'Unknown error')}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"✗ Cannot connect to API server at http://localhost:8000")
        print(f"  Make sure to run: uvicorn backend.main:app --reload")
        return False
    except requests.exceptions.Timeout:
        print(f"✗ API request timed out (45 seconds)")
        return False
    except Exception as e:
        print(f"✗ Enrollment error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        for fh in file_handles:
            try:
                fh.close()
            except Exception:
                pass


def recognize_face(image_path: str):
    """Recognize a person from an image."""
    print(f"\n🔍 Recognizing face from: {image_path}...")
    
    if not Path(image_path).exists():
        print(f"✗ Image file not found: {image_path}")
        return False
    
    try:
        with open(image_path, "rb") as f:
            files = {"image": f}
            response = requests.post(
                "http://localhost:8000/people/recognize",
                files=files,
            )
        
        result = response.json()
        if result.get("success"):
            if result.get("is_unknown"):
                print(f"⚠ Face recognized but person is UNKNOWN")
                print(f"  Detection confidence: {result.get('confidence', 0):.2f}")
            else:
                print(f"✓ Face recognized!")
                print(f"  Person ID: {result.get('person_id', 'N/A')}")
                print(f"  Name: {result.get('name', 'N/A')}")
                print(f"  Confidence: {result.get('confidence', 0):.2f}")
            print(f"  Detections: {result.get('detections', 0)}")
            return True
        else:
            print(f"✗ Recognition failed: {result.get('message', 'Unknown error')}")
            return False
    except Exception as e:
        print(f"✗ Recognition error: {e}")
        return False


def test_camera():
    """Test live camera detection."""
    print("\n📹 Testing Live Camera Detection...")
    print("Press 'q' to quit\n")
    
    try:
        from vision.detector import FaceDetector
        from vision.quality import FaceQualityAssessor
        from config.URLs import CAMERA_CONFIGS, MIN_FACE_CONFIDENCE, FRAME_SKIP_INTERVAL
        
        if not CAMERA_CONFIGS:
            print("✗ No cameras configured. Check .env file for CAMERA_CONFIGS")
            return False
        
        rtsp_url = CAMERA_CONFIGS[0].get("rtsp_url")
        
        detector = FaceDetector()
        quality_assessor = FaceQualityAssessor()
        
        cap = cv2.VideoCapture(rtsp_url)
        
        if not cap.isOpened():
            print("✗ Could not connect to camera")
            return False
        
        print(f"✓ Camera connected (processing every {FRAME_SKIP_INTERVAL} frames)")
        
        frame_count = 0
        processed_count = 0
        detected_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("\n✗ Failed to read frame")
                break
            
            frame_count += 1
            
            if frame_count % FRAME_SKIP_INTERVAL != 0:
                cv2.imshow("Face Detection", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
                continue
            
            processed_count += 1
            
            detections = detector.detect(frame)
            detections = detector.filter_by_confidence(
                detections,
                min_confidence=MIN_FACE_CONFIDENCE
            )
            
            if detections:
                detected_count += 1
                quality_result = quality_assessor.filter_faces(frame, detections)
                good_faces = len(quality_result["good_faces"])
                
                print(
                    f"Frame {frame_count} (processed {processed_count}): "
                    f"{len(detections)} faces, {good_faces} high quality",
                    end="\r"
                )
            
            for detection in detections:
                x1, y1, x2, y2 = [int(v) for v in detection["bbox"]]
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            cv2.imshow("Face Detection", frame)
            
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"\n✓ Camera test complete")
        print(f"  Frames captured: {frame_count}")
        print(f"  Frames processed: {processed_count}")
        print(f"  Frames with detections: {detected_count}")
        return True
        
    except Exception as e:
        print(f"✗ Camera test error: {e}")
        return False


def list_people():
    """List enrolled people."""
    print("\n📋 Enrolled People:\n")
    
    try:
        response = requests.get("http://localhost:8000/people/list")
        people = response.json()
        
        if not people:
            print("No people enrolled yet")
            return True
        
        for p in people:
            print(
                f"  {p['person_id']:15} | {p['name']:30} | "
                f"Type: {p['person_type']:10} | Embeddings: {p['num_embeddings']}"
            )
        
        print(f"\nTotal: {len(people)} people enrolled")
        return True
    except Exception as e:
        print(f"✗ Error listing people: {e}")
        return False


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Quick start script for face recognition enrollment and detection"
    )
    parser.add_argument("--check", action="store_true", help="Check system setup")
    parser.add_argument("--list", action="store_true", help="List enrolled people")
    parser.add_argument("--enroll", nargs="+", metavar="IMAGE", help="Enroll a person from 4 to 7 images or image folder")
    parser.add_argument("--enroll-id", metavar="ID", default="STU001", help="Person ID")
    parser.add_argument("--enroll-name", metavar="NAME", default="Test Person", help="Person name")
    parser.add_argument("--recognize", metavar="IMAGE", help="Recognize person from image")
    parser.add_argument("--camera", action="store_true", help="Test live camera detection")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("Face Recognition System — Quick Start")
    print("=" * 60)
    
    # Check system setup
    if args.check or not any([args.enroll, args.recognize, args.camera, args.list]):
        test_database()
        test_api()
        print("\n✓ Setup check complete")
        if args.check or not any([args.enroll, args.recognize, args.camera, args.list]):
            print("\nNext steps:")
            print("  python quick_start.py --list                             (List enrolled people)")
            print("  python quick_start.py --enroll p1.jpg p2.jpg p3.jpg p4.jpg (Enroll with 4-7 photos)")
            print("  python quick_start.py --enroll ./photos_folder/          (Enroll from folder)")
            print("  python quick_start.py --recognize IMG.jpg                (Test recognition)")
            print("  python quick_start.py --camera                           (Test camera detection)")
            return
    
    # List people
    if args.list:
        list_people()
    
    # Enroll person
    if args.enroll:
        enroll_face(args.enroll, args.enroll_id, args.enroll_name)
    
    # Recognize person
    if args.recognize:
        recognize_face(args.recognize)
    
    # Test camera
    if args.camera:
        test_camera()
    
    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()

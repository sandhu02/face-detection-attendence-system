

import os
import cv2
from insightface.app import FaceAnalysis
from config.URLs import RTSP_URL


# Force RTSP over TCP
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"


# Load InsightFace
app = FaceAnalysis(name="buffalo_l")

# CPU
app.prepare(
    ctx_id=-1,
    det_size=(640, 640)
)


# Open CCTV using FFmpeg
cap = cv2.VideoCapture(
    RTSP_URL,
    cv2.CAP_FFMPEG
)

if not cap.isOpened():
    raise RuntimeError("Could not connect to camera")

print("✓ Camera connected")

cv2.namedWindow("Face Recognition", cv2.WINDOW_NORMAL)
cv2.resizeWindow("Face Recognition", 1280, 720)

while True:

    ret, frame = cap.read()

    if not ret:
        print("Failed to read frame")
        break

    # Detect faces
    faces = app.get(frame)

    for face in faces:

        x1, y1, x2, y2 = map(int, face.bbox)

        # Draw bounding box
        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        # Face embedding
        embedding = face.normed_embedding

        print(
            "Face embedding shape:",
            embedding.shape
        )

    
    display_frame = cv2.resize(
        frame,
        (1280, 720)
    )

    cv2.imshow(
        "Face Recognition",
        display_frame
    )



    if cv2.waitKey(1) & 0xFF == ord("q"):
        break


cap.release()
cv2.destroyAllWindows()


# import cv2
# from insightface.app import FaceAnalysis
# from config.URLs import RTSP_URL

# # Load InsightFace
# app = FaceAnalysis(name="buffalo_l")

# # CPU
# app.prepare(ctx_id=-1, det_size=(640, 640))

# # Open CCTV
# cap = cv2.VideoCapture(RTSP_URL)

# if not cap.isOpened():
#     raise RuntimeError("Could not connect to camera")

# while True:
#     ret, frame = cap.read()

#     if not ret:
#         print("Failed to read frame")
#         break

#     # Detect faces
#     faces = app.get(frame)

#     for face in faces:
#         x1, y1, x2, y2 = map(int, face.bbox)

#         # Draw bounding box
#         cv2.rectangle(
#             frame,
#             (x1, y1),
#             (x2, y2),
#             (0, 255, 0),
#             2
#         )

#         # Face embedding
#         embedding = face.normed_embedding

#         print("Face embedding shape:", embedding.shape)

#     cv2.imshow("Face Recognition", frame)

#     if cv2.waitKey(1) & 0xFF == ord("q"):
#         break

# cap.release()
# cv2.destroyAllWindows()
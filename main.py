import cv2

RTSP_URL = "rtsp://admin:Punjab70@192.168.10.232:554/live3.sdp"

cap = cv2.VideoCapture(RTSP_URL)

if not cap.isOpened():
    print("Could not connect to camera")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        print("Failed to read frame")
        break

    cv2.imshow("Tiandy Camera", frame)

    # if cv2.waitKey(1) & 0xFF == ord("q"):
    #     break

cap.release()
cv2.destroyAllWindows()
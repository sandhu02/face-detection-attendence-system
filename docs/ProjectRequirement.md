# Campus Face Recognition Attendance System — Project Requirements

**Status:** Initial Requirements Baseline  
**Target:** Realistic campus deployment / one-month implementation  
**Processing:** Local / offline-first  
**Primary language:** Python

## 1. Purpose

The system automatically records entrance attendance for students and teachers/staff using 4–5 networked CCTV cameras installed at campus entrances.

People pass through narrow entrances facing the cameras. The system detects all visible faces, tracks people across frames, recognizes registered people using a pretrained face-recognition model, and records the first valid entrance event of the attendance period.

The system must also retain camera observations, handle unknown faces, prevent duplicate attendance caused by multiple cameras, and provide an administrator web dashboard.

## 2. Goals

- Automatically identify registered students and teachers/staff.
- Process 4–5 cameras simultaneously.
- Detect approximately 7–10 people in a camera scene at once.
- Work entirely on the local campus network.
- Prefer local/offline computation; no cloud AI dependency.
- Minimize false recognitions and manual correction.
- Record entrance time and camera/source information.
- Retain every relevant recognition observation while deduplicating attendance.
- Allow administrators to enroll new people and manage face data.
- Provide live camera/recognition status where practical.
- Provide attendance history, unknown-face review, reports, and CSV export.
- Continue operating without an Internet connection.

## 3. Non-goals

The first release will not:

- Train a custom face-recognition model.
- Provide classroom-level attendance.
- Determine whether a person is physically inside campus after entry.
- Require cloud-based recognition.
- Depend on an NVR for AI processing.
- Attempt unrestricted person identification from arbitrary campus CCTV footage.
- Implement complex distributed infrastructure such as Kubernetes/Kafka.

## 4. Users

### Administrator

Can:

- Sign in securely.
- Add, edit, deactivate, and search students and teachers/staff.
- Upload enrollment photos.
- Review face-enrollment quality.
- View attendance.
- Review unknown faces.
- Resolve an unknown face to a person.
- View camera health.
- View live camera feeds where available.
- View live recognition events.
- Export reports to CSV.
- Review system/audit activity.

### Viewer (optional future role)

Can view attendance and dashboard information but cannot modify enrollment or system configuration.

## 5. Camera Requirements

The system shall support 4–5 IP CCTV cameras.

Recommended deployment:

- Wired Ethernet rather than Wi-Fi.
- PoE cameras connected to a Gigabit PoE switch.
- RTSP stream support.
- ONVIF support, preferably Profile T.
- Approximately 4 MP resolution.
- H.264/H.265 support.
- Good WDR.
- Good low-light performance.
- Approximately 20–30 FPS.
- Appropriate lens/FOV for the entrance.
- Camera positioned so faces are predominantly frontal and sufficiently large.

The system shall not depend on the camera's built-in face-recognition AI.

## 6. Network Requirements

Recommended topology:

```text
IP Cameras
    |
    v
Gigabit PoE Switch
    |
    +---- AI Server
    |
    +---- Local Network / Admin PCs
```

Recommended security:

- Cameras use unique strong credentials.
- Cameras are not exposed directly to the public Internet.
- Prefer a dedicated camera VLAN/network.
- Only required traffic is allowed between camera and AI-server networks.
- Camera IP addresses should be static or DHCP-reserved.
- RTSP credentials must not be committed to source control.

## 7. AI Pipeline

For every camera:

```text
RTSP stream
    -> frame acquisition
    -> frame sampling
    -> face detection
    -> multi-object/face tracking
    -> face quality filtering
    -> face alignment
    -> face embedding
    -> vector similarity search
    -> temporal verification
    -> recognition result
    -> observation
    -> attendance decision
```

The implementation shall use a pretrained face-recognition model.

Recommended initial stack:

- InsightFace
- SCRFD for face detection
- ArcFace-based recognition
- ONNX Runtime with NVIDIA GPU acceleration where supported
- OpenCV for video/frame processing
- ByteTrack or an equivalent lightweight tracker

The recognition layer must be isolated behind an interface so the pretrained model can be replaced later without rewriting attendance/business logic.

## 8. Multi-face Detection

Every frame may contain multiple faces.

The system shall:

- Detect all usable faces in the frame.
- Create/maintain independent tracks.
- Avoid treating consecutive frames of the same person as new attendance events.
- Recognize tracked faces periodically rather than unnecessarily running recognition on every frame.
- Maintain independent confidence/quality information for each tracked person.

## 9. Face Quality

Before accepting a face for recognition, the system should evaluate:

- Face detection confidence.
- Face size.
- Blur/sharpness.
- Exposure/brightness.
- Pose/angle.
- Tracking stability.

Poor-quality frames should be rejected rather than used to produce unreliable identity decisions.

## 10. Temporal Recognition

Identity must not normally be accepted from one weak frame.

The system should accumulate recognition evidence over multiple frames for a tracked person.

Example:

```text
Track 101
  0.91 -> Person A
  0.93 -> Person A
  0.89 -> Person A
  0.94 -> Person A

=> identity confirmed
```

Recognition thresholds and minimum evidence must be configurable and calibrated using real entrance footage.

## 11. Enrollment

An administrator shall be able to register a person with:

- Full name.
- Institutional/student/staff ID.
- Person type: Student or Teacher/Staff.
- Department/program where applicable.
- Optional email/contact metadata.
- Active/inactive status.
- Multiple face photographs.

Recommended enrollment: 5–10 usable photographs per person, preferably with modest variation in angle, lighting, and glasses where relevant.

Enrollment pipeline:

```text
Uploaded photos
    -> face detection
    -> quality validation
    -> alignment
    -> embedding generation
    -> embedding validation/storage
```

Invalid photos should be reported to the administrator.

## 12. Identity Data Storage

The system should retain:

- Original enrollment images, protected from general access.
- Face embeddings.
- Person metadata.

Recognition should use embeddings rather than repeatedly processing original enrollment photos.

Attendance/event snapshots may be retained according to configured retention policy. Unknown-face snapshots should be retained for administrator review.

## 13. Attendance Rules

Primary workflow:

```text
Person enters
    -> recognized
    -> identity confirmed
    -> observation stored
    -> if not already present for attendance period:
           attendance created
```

The attendance record shall contain at minimum:

- Person.
- Date.
- First valid entrance time.
- Attendance status.
- Source camera.
- Confidence/evidence information where appropriate.

The system only needs entrance attendance for the first release.

## 14. Observations vs Attendance

These are separate concepts.

### Observation

Every meaningful recognition event can be recorded with:

- Person.
- Camera.
- Timestamp.
- Confidence.
- Track ID.
- Optional snapshot.

### Attendance

A person's attendance is deduplicated for the configured attendance period.

Example:

```text
Camera 1 -> Muhammad -> 08:01:05
Camera 2 -> Muhammad -> 08:01:12
Camera 3 -> Muhammad -> 08:01:19

Observations: 3
Attendance: 1
First entry: 08:01:05
```

## 15. Unknown Faces

When no identity passes the configured recognition threshold:

```text
Unknown
    -> save observation
    -> save review snapshot
    -> expose to admin
```

The administrator shall be able to associate an unknown event with an existing person.

After resolution, the system should preserve the original unknown event and record who resolved it.

## 16. Camera Failure

The system shall detect:

- Stream disconnected.
- No frames received.
- Abnormally low frame rate.
- Reconnection attempts.

The dashboard shall display camera status.

A failed camera must not stop the processing of other cameras.

## 17. Live Dashboard

The dashboard should provide:

### Dashboard

- Present count.
- Unknown count.
- Camera status.
- Current recognition events.
- Current date/time.

### Live Cameras

- Camera name.
- Live stream where technically supported.
- Online/offline status.

### Live Recognition

- Person name.
- Student/teacher type.
- Camera.
- Timestamp.
- Recognition confidence.
- Optional event snapshot.

### People

- Search.
- Add person.
- Edit person.
- Deactivate person.
- Enrollment images.
- Enrollment/embedding status.

### Attendance

- Today's attendance.
- Historical attendance.
- Search/filter.
- Person type.
- Camera.
- Date/time.

### Unknown Faces

- Snapshot.
- Camera.
- Timestamp.
- Recognition information.
- Resolve action.

### Cameras

- Online/offline.
- Last frame.
- Stream information.
- Camera name/location.

### Reports

- Date range.
- Student/staff filtering.
- CSV export.

## 18. Backend

Recommended:

- Python.
- FastAPI.
- Uvicorn.
- Pydantic.
- SQLAlchemy.
- PostgreSQL.
- pgvector.

REST API areas:

```text
/auth
/persons
/enrollment
/cameras
/observations
/attendance
/unknown
/reports
/system
```

WebSockets may be used for real-time recognition and camera-status updates.

## 19. Database

Recommended database: PostgreSQL.

Recommended extension: pgvector for face embeddings.

Core entities:

```text
admins
persons
face_embeddings
cameras
observations
attendance
unknown_events
audit_logs
```

Important relationship:

```text
Person
  -> many Face Embeddings
  -> many Observations
  -> many Attendance Records

Camera
  -> many Observations
  -> many Unknown Events
```

## 20. Live Video

RTSP should be consumed by the server-side AI pipeline.

For browser viewing, a media server such as MediaMTX may expose the camera streams through browser-compatible protocols such as WebRTC/HLS.

The live-view path must not interfere with the AI pipeline.

## 21. Hardware

Recommended initial AI server target:

- Intel Core i7-class CPU 8th gen.
- NVIDIA GPU with approximately 8 GB VRAM, 
- 16 GB RAM.
- 512 GB SSD.
- Additional 2–4 TB storage if retaining snapshots/video.
- Gigabit Ethernet.
- Good-quality PSU.

The actual model/hardware combination shall be benchmarked with all 4–5 streams before final deployment.

## 22. Security

The system shall:

- Require authenticated admin access.
- Hash passwords using Argon2id or bcrypt.
- Use authorization/role checks.
- Validate all API inputs.
- Avoid exposing RTSP directly to the Internet.
- Store secrets outside source code.
- Maintain audit logs for sensitive admin actions.
- Restrict access to enrollment images and face data.
- Use HTTPS for the web dashboard where practical.
- Apply rate limiting to authentication endpoints.
- Use least-privilege database credentials.
- Maintain database backups.
- Protect the server operating system and firewall.

## 23. Reliability

The system shall:

- Process cameras independently.
- Automatically reconnect failed camera streams.
- Recover from application restart.
- Avoid duplicate attendance.
- Preserve observations across transient UI failures.
- Clearly report camera/server/database status.

## 24. Offline Operation

Normal recognition and attendance must work without Internet access.

External Internet services shall not be required for:

- Face detection.
- Face recognition.
- Database.
- Attendance.
- Dashboard.
- Camera streams.

## 25. Performance Targets

Initial target:

- 4–5 simultaneous camera streams.
- Approximately 7–10 visible people per camera.
- Real-time or near-real-time recognition.
- Low false-positive rate.
- Minimal manual correction.
- Recognition should tolerate moderate glasses, lighting variation, small pose variation, and normal walking speed.

Exact FPS, latency, GPU utilization, and recognition threshold targets shall be established during benchmarking.

## 26. Privacy/Data Retention

Although project-specific consent requirements are outside the current scope, the implementation shall still protect biometric information.

Retention periods for:

- enrollment images,
- unknown snapshots,
- attendance observations,
- audit logs

should be configurable.

## 27. Acceptance Criteria

The first deployable release is acceptable when:

1. Five cameras can connect simultaneously.
2. All cameras can be monitored independently.
3. Multiple faces can be detected in one frame.
4. Registered people can be enrolled by an admin.
5. Registered people can be recognized using the pretrained model.
6. Recognition requires sufficient evidence rather than one poor frame.
7. Attendance is created once per configured attendance period.
8. Multiple camera observations do not create duplicate attendance.
9. Unknown faces are stored and reviewable.
10. Admins can resolve unknown faces.
11. Camera failures do not stop other cameras.
12. Dashboard shows attendance, people, unknowns, camera status, and reports.
13. CSV export works.
14. The system works on the local network without Internet access.
15. Credentials and biometric data are protected.
16. The complete system can be restarted and recover normal operation.

## 28. Initial Technology Baseline

```text
Language:          Python
AI:                InsightFace / pretrained ArcFace-compatible model
Detection:         SCRFD
Tracking:          ByteTrack or equivalent
Vision:            OpenCV
Inference:         ONNX Runtime GPU
Backend:           FastAPI
Database:          PostgreSQL + pgvector
Frontend:          React + TypeScript + Vite
Live video:        MediaMTX (if required)
Network:           Gigabit Ethernet + PoE
Camera protocol:   RTSP + ONVIF
GPU:               NVIDIA, ~8 GB VRAM target
Deployment:        Local campus server
```

## 29. Development Priority

Because the implementation window is approximately one month:

1. Single-camera recognition prototype.
2. Enrollment + database.
3. Attendance/observation logic.
4. Real IP camera.
5. Multi-camera processing.
6. Unknown-face workflow.
7. Dashboard.
8. Live video.
9. Security/hardening.
10. Load and field testing.

The recognition pipeline and attendance correctness have priority over visual dashboard polish.

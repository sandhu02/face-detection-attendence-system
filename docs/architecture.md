                ┌─────────────────────┐
                │  5 × 4MP PoE CCTV   │
                │      Cameras        │
                └──────────┬──────────┘
                           │
                         RTSP
                           │
                           ▼
                 ┌─────────────────────┐
                 │    Gigabit PoE      │
                 │       Switch        │
                 └──────────┬──────────┘
                            │
                            ▼
┌───────────────────────────────────────────────────────┐
│                    AI SERVER                           │
│                                                       │
│  RTSP Manager                                         │
│       ↓                                               │
│  Frame Sampling                                       │
│       ↓                                               │
│  SCRFD Face Detector                                  │
│       ↓                                               │
│  ByteTrack                                            │
│       ↓                                               │
│  Face Quality Filter                                  │
│       ↓                                               │
│  ArcFace Embedding                                    │
│       ↓                                               │
│  pgvector Similarity Search                           │
│       ↓                                               │
│  Temporal Verification                                │
│       ↓                                               │
│  Recognition Engine                                   │
│       ↓                                               │
│  Attendance / Observation Engine                      │
│       ↓                                               │
│  PostgreSQL                                           │
│                                                       │
│  FastAPI ─────────── WebSocket ────────┐             │
│                                        │             │
│  MediaMTX ─────────── Live Video ─────┤             │
└────────────────────────────────────────┼─────────────┘
                                         │
                                         ▼
                              ┌────────────────────┐
                              │   React Dashboard  │
                              │                    │
                              │ Login              │
                              │ Live cameras       │
                              │ Live recognition   │
                              │ Attendance         │
                              │ People             │
                              │ Unknown faces      │
                              │ Camera status      │
                              │ Reports            │
                              └────────────────────┘
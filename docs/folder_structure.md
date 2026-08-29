attendance-system/
|
├── .venv/
│
├── backend/
│   ├── main.py
│   ├── api/
│   │   ├── auth.py
│   │   ├── people.py
│   │   ├── attendance.py
│   │   ├── cameras.py
│   │   └── reports.py
│   │
│   ├── database/
│   │   ├── models.py
│   │   ├── session.py
│   │   └── migrations/
│   │
│   └── services/
│       ├── attendance.py
│       └── recognition.py
│
├── vision/
│   ├── detector.py
│   ├── recognizer.py
│   ├── tracker.py
│   ├── quality.py
│   └── camera.py
│
├── models/
│   └── face_models/
│
├── storage/
│   ├── enrollment/
│   ├── unknown/
│   └── attendance/
│
├── frontend/
│   └── ...
│
├── config/
│   └── cameras.yaml
│
├──requirements.txt
├── .gitignore
├── docker-compose.yml
└── README.md
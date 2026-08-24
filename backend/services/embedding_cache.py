"""
In-memory cache of enrolled face embeddings for fast vectorized recognition.

Avoids per-frame database queries by loading embeddings once and refreshing
periodically or after enrollment changes.
"""

import logging
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy.orm import Session

from backend.database.models import FaceEmbedding, Person
from backend.database.session import SessionLocal
from config.URLs import EMBEDDING_CACHE_TTL_SECONDS, RECOGNITION_THRESHOLD

logger = logging.getLogger(__name__)


@dataclass
class CachedPerson:
    db_id: int
    person_id: str
    name: str


class EmbeddingCache:
    """Thread-safe cache of normalized face embeddings for batch similarity search."""

    def __init__(self, ttl_seconds: int = EMBEDDING_CACHE_TTL_SECONDS):
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._embeddings: Optional[np.ndarray] = None  # (N, 512)
        self._people: List[CachedPerson] = []
        self._loaded_at: float = 0.0

    def refresh(self, db: Optional[Session] = None) -> int:
        """Load or reload all active embeddings from the database."""
        own_session = db is None
        if own_session:
            db = SessionLocal()

        try:
            rows = (
                db.query(FaceEmbedding, Person)
                .join(Person, FaceEmbedding.person_id == Person.id)
                .filter(Person.is_active.is_(True))
                .all()
            )

            if not rows:
                with self._lock:
                    self._embeddings = None
                    self._people = []
                    self._loaded_at = time.monotonic()
                return 0

            people: List[CachedPerson] = []
            vectors: List[np.ndarray] = []
            for face_emb, person in rows:
                vec = np.asarray(face_emb.embedding, dtype=np.float32)
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec = vec / norm
                vectors.append(vec)
                people.append(
                    CachedPerson(
                        db_id=person.id,
                        person_id=person.person_id,
                        name=person.name,
                    )
                )

            matrix = np.stack(vectors, axis=0)
            with self._lock:
                self._embeddings = matrix
                self._people = people
                self._loaded_at = time.monotonic()

            logger.info("Embedding cache loaded: %d faces", len(people))
            return len(people)
        finally:
            if own_session:
                db.close()

    def _ensure_loaded(self) -> None:
        with self._lock:
            stale = (time.monotonic() - self._loaded_at) > self.ttl_seconds
            empty = self._embeddings is None

        if empty or stale:
            self.refresh()

    def match(
        self,
        embedding: np.ndarray,
        threshold: Optional[float] = None,
    ) -> Dict:
        """
        Find the best matching enrolled person for an embedding.

        Uses vectorized cosine similarity (dot product on normalized vectors).
        """
        threshold = threshold if threshold is not None else RECOGNITION_THRESHOLD
        self._ensure_loaded()

        with self._lock:
            matrix = self._embeddings
            people = self._people

        if matrix is None or len(people) == 0:
            return {
                "person_db_id": None,
                "person_id": None,
                "name": "Unknown",
                "confidence": 0.0,
                "is_recognized": False,
            }

        query = np.asarray(embedding, dtype=np.float32).reshape(-1)
        norm = np.linalg.norm(query)
        if norm > 0:
            query = query / norm

        similarities = matrix @ query
        best_idx = int(np.argmax(similarities))
        best_similarity = float(similarities[best_idx])

        if best_similarity >= threshold:
            person = people[best_idx]
            return {
                "person_db_id": person.db_id,
                "person_id": person.person_id,
                "name": person.name,
                "confidence": best_similarity,
                "is_recognized": True,
            }

        return {
            "person_db_id": None,
            "person_id": None,
            "name": "Unknown",
            "confidence": best_similarity,
            "is_recognized": False,
        }

    def match_batch(
        self,
        embeddings: np.ndarray,
        threshold: Optional[float] = None,
    ) -> List[Dict]:
        """Match multiple embeddings in one vectorized operation."""
        threshold = threshold if threshold is not None else RECOGNITION_THRESHOLD
        self._ensure_loaded()

        with self._lock:
            matrix = self._embeddings
            people = self._people

        if matrix is None or len(people) == 0:
            return [
                {
                    "person_db_id": None,
                    "person_id": None,
                    "name": "Unknown",
                    "confidence": 0.0,
                    "is_recognized": False,
                }
                for _ in range(len(embeddings))
            ]

        queries = np.asarray(embeddings, dtype=np.float32)
        norms = np.linalg.norm(queries, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        queries = queries / norms

        similarities = queries @ matrix.T  # (M, N)
        best_indices = np.argmax(similarities, axis=1)
        best_scores = similarities[np.arange(len(embeddings)), best_indices]

        results = []
        for idx, score in zip(best_indices, best_scores):
            score = float(score)
            if score >= threshold:
                person = people[int(idx)]
                results.append(
                    {
                        "person_db_id": person.db_id,
                        "person_id": person.person_id,
                        "name": person.name,
                        "confidence": score,
                        "is_recognized": True,
                    }
                )
            else:
                results.append(
                    {
                        "person_db_id": None,
                        "person_id": None,
                        "name": "Unknown",
                        "confidence": score,
                        "is_recognized": False,
                    }
                )
        return results

    def invalidate(self) -> None:
        """Force a reload on the next match."""
        with self._lock:
            self._loaded_at = 0.0


# Shared singleton used by camera pipeline and API service
embedding_cache = EmbeddingCache()

"""
Benchmark Script: Vector Embedding & Cache Scale Test
======================================================
Tests database-to-RAM cache loading times, RAM memory overhead, 
and matching latency across N = 100, 500, 1,000, 5,000, 10,000 enrolled persons.
"""

import os
import sys
import time
from pathlib import Path
import numpy as np

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    import tracemalloc
    tracemalloc.start()

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.session import SessionLocal
from backend.database.models import Person, FaceEmbedding, PersonType
from backend.services.embedding_cache import EmbeddingCache


def get_process_memory_mb() -> float:
    """Returns current process RAM usage in Megabytes (MB)."""
    if HAS_PSUTIL:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)
    else:
        current, _ = tracemalloc.get_traced_memory()
        return current / (1024 * 1024)



def generate_normalized_embedding() -> np.ndarray:
    """Generates a random 512-dimensional unit-norm float32 embedding vector."""
    vec = np.random.randn(512).astype(np.float32)
    norm = np.linalg.norm(vec)
    return vec / (norm if norm > 0 else 1.0)


def seed_synthetic_persons(db, count: int = 500, embeddings_per_person: int = 2):
    """Seed synthetic persons into the database with quality_score = 0.999 for easy cleanup."""
    print(f"\n[Seeding] Cleaning up old benchmark records and creating {count} fresh test persons...")
    
    # Pre-clean stale benchmark data to prevent unique constraint conflicts
    try:
        stale_pids = [p.id for p in db.query(Person.id).filter(Person.department == "ScaleBenchmark").all()]
        if stale_pids:
            db.query(FaceEmbedding).filter(FaceEmbedding.person_id.in_(stale_pids)).delete(synchronize_session=False)
            db.query(Person).filter(Person.id.in_(stale_pids)).delete(synchronize_session=False)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"[Seeding Warning] Pre-cleanup non-fatal issue: {e}")

    t0 = time.time()
    persons = []
    embeddings = []
    
    # Use timestamp suffix to guarantee uniqueness across runs
    run_id = int(time.time()) % 100000
    
    for i in range(1, count + 1):
        pid = f"BENCH_{run_id}_{i:06d}"
        person = Person(
            person_id=pid,
            name=f"Bench Person {i}",
            person_type=PersonType.STUDENT.value,
            department="ScaleBenchmark",
            is_active=True
        )
        db.add(person)
        db.flush()
        
        for _ in range(embeddings_per_person):
            vec = generate_normalized_embedding()
            embeddings.append(
                FaceEmbedding(
                    person_id=person.id,
                    embedding=vec.tolist(),
                    quality_score=0.999  # Marker for cleanup
                )
            )
            
    db.bulk_save_objects(embeddings)
    db.commit()
    elapsed = time.time() - t0
    print(f"[Seeding Complete] Seeded {count} persons ({count * embeddings_per_person} embeddings) in {elapsed:.2f}s")



def benchmark_scale(counts=[100, 500, 1000, 2500], query_batch_size=100):
    """Run benchmark across different database sizes."""
    print("\n" + "=" * 70)
    print("      FACE EMBEDDING RECOGNITION SCALE & LATENCY BENCHMARK      ")
    print("=" * 70)
    
    db = SessionLocal()
    cache = EmbeddingCache()
    
    initial_mem = get_process_memory_mb()
    print(f"Base RAM Usage: {initial_mem:.2f} MB")
    
    try:
        current_seeded = 0
        for target_count in counts:
            needed = target_count - current_seeded
            if needed > 0:
                seed_synthetic_persons(db, count=needed, embeddings_per_person=2)
                current_seeded = target_count
                
            # Test Cache Refresh (DB -> RAM)
            cache.invalidate()
            t0 = time.time()
            total_loaded = cache.refresh(db=db)
            db_load_ms = (time.time() - t0) * 1000
            
            current_mem = get_process_memory_mb()
            mem_diff = current_mem - initial_mem
            
            # Generate Test Queries
            queries = np.stack([generate_normalized_embedding() for _ in range(query_batch_size)])
            
            # Single Matching Latency (Sequential)
            t0 = time.time()
            for q in queries:
                cache.match(q, threshold=0.50)
            single_match_total_ms = (time.time() - t0) * 1000
            single_match_avg_ms = single_match_total_ms / query_batch_size
            
            # Batch Matching Latency (Matrix Product)
            t0 = time.time()
            cache.match_batch(queries, threshold=0.50)
            batch_match_total_ms = (time.time() - t0) * 1000
            batch_match_avg_ms = batch_match_total_ms / query_batch_size
            
            # Print Scaled Metrics
            print(f"\n------------------------------------------------------------")
            print(f"Scale Test: Enrolled Persons = {target_count} ({total_loaded} Total Embeddings)")
            print(f"------------------------------------------------------------")
            print(f"  - DB Cache Load Time:       {db_load_ms:.2f} ms")
            print(f"  - RAM Footprint Overhead:   +{mem_diff:.2f} MB ({mem_diff / max(1, target_count) * 1024:.2f} KB/person)")
            print(f"  - Single Face Match Speed:  {single_match_avg_ms:.4f} ms / face ({1000 / max(0.001, single_match_avg_ms):,.0f} matches/sec)")
            print(f"  - Batch Face Match Speed:   {batch_match_avg_ms:.4f} ms / face ({1000 / max(0.001, batch_match_avg_ms):,.0f} matches/sec)")
            print(f"  - {query_batch_size}-Face Frame Latency:  {batch_match_total_ms:.2f} ms total")

            
    finally:
        cleanup_benchmarks(db)
        db.close()


def cleanup_benchmarks(db):
    """Remove benchmark test records."""
    print("\n[Cleanup] Cleaning benchmark records from database...")
    try:
        db.query(FaceEmbedding).filter(FaceEmbedding.quality_score == 0.999).delete()
        db.query(Person).filter(Person.department == "ScaleBenchmark").delete()
        db.commit()
        print("[Cleanup Complete] Cleaned benchmark test data successfully.")
    except Exception as e:
        print(f"[Cleanup Error] {e}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run embedding cache scale benchmark.")
    parser.add_argument("--scales", nargs="+", type=int, default=[100, 500, 1000, 2500], help="Target person scale counts")
    parser.add_argument("--batch-size", type=int, default=100, help="Number of query faces per test run")
    args = parser.parse_args()
    
    benchmark_scale(counts=args.scales, query_batch_size=args.batch_size)

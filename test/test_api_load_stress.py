"""
API Concurrency & Load Stress Test Script
=========================================
Simulates high-concurrency requests from active cameras and dashboard clients 
hitting FastAPI backend endpoints. Measures Requests/sec (RPS), Latency P95/P99, 
and HTTP error rates.
"""

import sys
import time
import argparse
import statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.request
import urllib.error
import json

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.URLs import API_HOST, API_PORT

BASE_URL = f"http://{API_HOST if API_HOST != '0.0.0.0' else '127.0.0.1'}:{API_PORT}"

ENDPOINTS = [
    ("/health", "GET", None),
    ("/people/list", "GET", None),
    ("/attendance/today", "GET", None),
    ("/cameras/list", "GET", None),
    ("/reports/summary", "GET", None),
]




def make_request(endpoint: str, method: str = "GET", payload: dict = None):
    """Sends a single HTTP request to the API and measures latency."""
    url = f"{BASE_URL}{endpoint}"
    t0 = time.time()
    
    try:
        data = json.dumps(payload).encode("utf-8") if payload else None
        req = urllib.request.Request(
            url, 
            data=data, 
            headers={"Content-Type": "application/json"} if payload else {},
            method=method
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            status = response.status
            _ = response.read()
            elapsed_ms = (time.time() - t0) * 1000
            return status, elapsed_ms, None
    except urllib.error.HTTPError as e:
        elapsed_ms = (time.time() - t0) * 1000
        return e.code, elapsed_ms, str(e)
    except Exception as e:
        elapsed_ms = (time.time() - t0) * 1000
        return 500, elapsed_ms, str(e)


def run_load_stress_test(concurrency: int = 20, total_requests: int = 500):
    """Executes a multi-threaded load test against the API backend."""
    print("\n" + "=" * 70)
    print(f"       FASTAPI API LOAD & STRESS TEST (Concurrency={concurrency})       ")
    print("=" * 70)
    print(f"Target Base URL: {BASE_URL}")
    print(f"Total Requests:  {total_requests}")
    print(f"Workers:         {concurrency}\n")

    # Check backend availability first
    status, lat, err = make_request("/health")
    if status != 200:
        print(f"[!] Warning: Backend API server is not running or unreachable at {BASE_URL}.")
        print("    Please start the backend services (`python run_services.py`) before running load test.")
        return

    print("[+] Backend API is reachable. Starting stress test...\n")

    latencies = []
    statuses = {}
    errors = []

    t_start = time.time()

    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = []
        for i in range(total_requests):
            endpoint, method, payload = ENDPOINTS[i % len(ENDPOINTS)]
            futures.append(executor.submit(make_request, endpoint, method, payload))

        for future in as_completed(futures):
            code, lat_ms, err_msg = future.result()
            latencies.append(lat_ms)
            statuses[code] = statuses.get(code, 0) + 1
            if err_msg:
                errors.append(err_msg)

    total_duration = time.time() - t_start
    rps = total_requests / max(0.001, total_duration)

    latencies.sort()
    avg_lat = statistics.mean(latencies)
    p50_lat = statistics.median(latencies)
    p95_idx = int(len(latencies) * 0.95)
    p99_idx = int(len(latencies) * 0.99)
    p95_lat = latencies[p95_idx] if p95_idx < len(latencies) else latencies[-1]
    p99_lat = latencies[p99_idx] if p99_idx < len(latencies) else latencies[-1]

    success_count = statuses.get(200, 0)
    error_rate = ((total_requests - success_count) / total_requests) * 100

    print("------------------------------------------------------------")
    print("                      TEST RESULTS                          ")
    print("------------------------------------------------------------")
    print(f"  - Total Duration:        {total_duration:.2f} seconds")
    print(f"  - Throughput (RPS):      {rps:.2f} Requests/sec")
    print(f"  - Error Rate:            {error_rate:.2f}% ({total_requests - success_count} failed)")
    print(f"  - HTTP Status Breakdown: {dict(statuses)}")
    print(f"  - Min Latency:           {latencies[0]:.2f} ms")
    print(f"  - Median (P50) Latency:  {p50_lat:.2f} ms")
    print(f"  - Average Latency:       {avg_lat:.2f} ms")
    print(f"  - P95 Latency:           {p95_lat:.2f} ms")
    print(f"  - P99 Latency:           {p99_lat:.2f} ms")
    print("------------------------------------------------------------")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="API Concurrency and Load Stress Test.")
    parser.add_argument("--concurrency", "-c", type=int, default=20, help="Number of concurrent worker threads")
    parser.add_argument("--requests", "-n", type=int, default=500, help="Total number of requests to execute")
    args = parser.parse_args()

    run_load_stress_test(concurrency=args.concurrency, total_requests=args.requests)

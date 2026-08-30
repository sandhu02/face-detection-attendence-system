"""
Master Test Runner: Scale, Concurrency & Stress Suite
=====================================================
Unified CLI launcher to execute any or all performance benchmarks.

Examples:
  # Run all test suites
  python test/run_all_tests.py --all

  # Run vector cache scale benchmark with 1000 persons
  python test/run_all_tests.py --scale --scales 100 500 1000

  # Run API load test with 50 concurrent threads
  python test/run_all_tests.py --api-load --concurrency 50 --requests 1000

  # Run FAR/FRR accuracy threshold test
  python test/run_all_tests.py --accuracy --persons 500
"""

import sys
import argparse
import subprocess
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def run_command(cmd_args, title):
    """Executes a subprocess python script and displays formatted output."""
    print("\n" + "#" * 70)
    print(f"  RUNNING: {title}")
    print("#" * 70 + "\n")
    try:
        res = subprocess.run([sys.executable] + cmd_args, cwd=str(PROJECT_ROOT))
        return res.returncode == 0
    except Exception as e:
        print(f"❌ Execution failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description="Master Scale & Stress Test Suite Runner.")
    parser.add_argument("--all", action="store_true", help="Run all test suites sequentially")
    parser.add_argument("--scale", action="store_true", help="Run vector embedding recognition scale test")
    parser.add_argument("--api-load", action="store_true", help="Run HTTP API concurrency load stress test")
    parser.add_argument("--accuracy", action="store_true", help="Run FAR/FRR accuracy & threshold stress test")
    
    # Custom parameters
    parser.add_argument("--scales", nargs="+", type=int, default=[100, 500, 1000, 2500], help="Person scales for cache benchmark")
    parser.add_argument("--concurrency", "-c", type=int, default=20, help="Concurrency level for API load test")
    parser.add_argument("--requests", "-n", type=int, default=500, help="Total requests for API load test")
    parser.add_argument("--persons", type=int, default=500, help="Persons count for FAR/FRR test")

    args = parser.parse_args()

    # If no flags passed, default to --all
    if not (args.all or args.scale or args.api_load or args.accuracy):
        args.all = True

    print("\n" + "=" * 70)
    print("      CAMPUS ATTENDANCE SYSTEM - SCALE & STRESS TEST SUITE      ")
    print("=" * 70)

    success = True

    if args.all or args.scale:
        scales_str = [str(s) for s in args.scales]
        ok = run_command(
            ["test/test_benchmark_cache_scale.py", "--scales"] + scales_str,
            "1. Vector Embedding Recognition Scale Benchmark"
        )
        success = success and ok

    if args.all or args.accuracy:
        ok = run_command(
            ["test/test_accuracy_far_frr.py", "--persons", str(args.persons)],
            "2. Recognition Accuracy & FAR / FRR Threshold Test"
        )
        success = success and ok

    if args.all or args.api_load:
        ok = run_command(
            [
                "test/test_api_load_stress.py", 
                "--concurrency", str(args.concurrency),
                "--requests", str(args.requests)
            ],
            "3. FastAPI Backend API Concurrency & Load Stress Test"
        )
        success = success and ok

    print("\n" + "=" * 70)
    if success:
        print("[SUCCESS] ALL STRESS & SCALE BENCHMARKS COMPLETED SUCCESSFULLY!")
    else:
        print("[WARNING] SOME BENCHMARKS ENCOUNTERED ERRORS OR WARNINGS.")
    print("=" * 70 + "\n")



if __name__ == "__main__":
    main()

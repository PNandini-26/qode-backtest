"""
Runs the full data ingestion pipeline in order:
  1. Create tables (if not exist)
  2. Seed companies + fetch prices + fetch benchmark
  3. Fetch fundamentals + compute metrics

Usage (from backend/ directory, with venv active and .env configured):
    python -m app.scripts.run_all_ingestion
"""
import subprocess
import sys


def run(module):
    print(f"\n{'='*60}\nRunning: {module}\n{'='*60}")
    result = subprocess.run([sys.executable, "-m", module])
    if result.returncode != 0:
        print(f"WARNING: {module} exited with code {result.returncode}. Continuing...")


if __name__ == "__main__":
    run("app.scripts.fetch_prices")
    run("app.scripts.fetch_fundamentals")
    print("\nAll done! Your database is now populated.")
    print("Start the API with: uvicorn app.main:app --reload --port 8000")

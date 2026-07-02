# run_worker.py  (project root)
"""
Start this as a separate process alongside uvicorn:
    python run_worker.py

The report worker listens to the Redis 'report_queue',
processes reports, generates PDFs, and marks them ready.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.workers.report_worker import start_worker

if __name__ == "__main__":
    start_worker()

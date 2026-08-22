#!/bin/bash

echo "Running database migrations..."
alembic upgrade head


echo "Starting EchoLoop Background Worker..."
python -m app.workers.worker &
WORKER_PID=$!

echo "Starting EchoLoop FastAPI Backend..."
uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} &
UVICORN_PID=$!

# Wait for the first process to exit
wait -n

# If we get here, one of the processes died
echo "A core process exited unexpectedly. Terminating container..."
kill $WORKER_PID $UVICORN_PID 2>/dev/null || true
exit 1

#!/bin/sh
set -e

echo "Running Alembic migrations..."
.venv/bin/alembic upgrade head

echo "Starting FastAPI server..."
exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

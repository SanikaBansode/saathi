#!/usr/bin/env bash
# Start MindCare locally: FastAPI on 127.0.0.1:8000 and Vite on 127.0.0.1:5173.
# Run from the repo root:  bash scripts/run_dev.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Pick the backend virtualenv interpreter if it exists.
if [ -x "backend/.venv/Scripts/python.exe" ]; then
  PY="$ROOT/backend/.venv/Scripts/python.exe"
elif [ -x "backend/.venv/bin/python" ]; then
  PY="$ROOT/backend/.venv/bin/python"
else
  PY="$(command -v python || command -v python3 || true)"
fi
if [ -z "$PY" ]; then
  echo "Python 3.11+ was not found. Install Python and create backend/.venv first."
  exit 1
fi

if [ ! -d "backend/.venv" ]; then
  echo "Tip: create the virtualenv and install dependencies first:"
  echo "  python -m venv backend/.venv"
  echo "  backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt   # Windows"
  echo "  backend/.venv/bin/python -m pip install -r backend/requirements.txt           # Linux/macOS"
fi

if [ ! -f ".env" ]; then
  echo "Creating .env with fresh secrets..."
  "$PY" scripts/generate_env.py
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm (Node.js 18+) was not found. Install Node.js to run the frontend."
  exit 1
fi

if [ ! -d "frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  (cd frontend && npm install --no-audit --no-fund)
fi

echo "Seeding database (safe to repeat)..."
"$PY" scripts/seed_data.py

echo "Starting backend on http://127.0.0.1:8000 ..."
(cd backend && "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "Starting frontend on http://127.0.0.1:5173 ..."
(cd frontend && npm run dev) &
FRONT_PID=$!

cleanup() {
  echo
  echo "Stopping MindCare dev servers..."
  kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

wait "$FRONT_PID"

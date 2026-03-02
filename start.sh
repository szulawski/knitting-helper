#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"

# --------------------------------------------------------------------------
# Colors
# --------------------------------------------------------------------------
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
NC="\033[0m"

log() { echo -e "${GREEN}[start]${NC} $*"; }
warn() { echo -e "${YELLOW}[warn]${NC} $*"; }

# --------------------------------------------------------------------------
# Cleanup on Ctrl+C
# --------------------------------------------------------------------------
cleanup() {
  echo ""
  log "Stopping servers..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  exit 0
}
trap cleanup INT TERM

# --------------------------------------------------------------------------
# Kill anything already on ports 8000 / 3000
# --------------------------------------------------------------------------
free_port() {
  local port=$1
  local pids
  pids=$(lsof -ti :"$port" 2>/dev/null || true)
  if [ -n "$pids" ]; then
    warn "Port $port in use (PIDs: $pids) — killing..."
    echo "$pids" | xargs kill -9 2>/dev/null || true
    sleep 0.5
  fi
}

free_port 8000
free_port 3000

# --------------------------------------------------------------------------
# Backend
# --------------------------------------------------------------------------
log "Starting backend (FastAPI)..."

BACKEND_DIR="$ROOT/backend"

# Check for .env
if [ ! -f "$BACKEND_DIR/.env" ]; then
  warn "Missing $BACKEND_DIR/.env – copy .env.example and fill in GEMINI_API_KEY"
fi

cd "$BACKEND_DIR"
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
log "Backend PID=$BACKEND_PID → http://localhost:8000"

# --------------------------------------------------------------------------
# Frontend
# --------------------------------------------------------------------------
log "Starting frontend (Next.js)..."

FRONTEND_DIR="$ROOT/frontend"

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  warn "node_modules not found – installing dependencies..."
  cd "$FRONTEND_DIR" && npm install
fi

cd "$FRONTEND_DIR"
npm run dev &
FRONTEND_PID=$!
log "Frontend PID=$FRONTEND_PID → http://localhost:3000"

# --------------------------------------------------------------------------
# Wait
# --------------------------------------------------------------------------
echo ""
log "Both servers are running. Press Ctrl+C to stop."
wait

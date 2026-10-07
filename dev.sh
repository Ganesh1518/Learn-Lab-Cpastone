#!/bin/bash
# Starts backend + frontend dev servers and opens the UI in the browser.
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_LOG="/tmp/learnlab-backend.log"
FRONTEND_LOG="/tmp/learnlab-frontend.log"

cleanup() {
    echo ""
    echo "Stopping servers..."
    [ -n "$BACKEND_PID" ] && kill "$BACKEND_PID" 2>/dev/null || true
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Starting backend..."
cd "$ROOT_DIR/backend"
uv run uvicorn src.main:app --port 8000 > "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!

echo "Starting frontend..."
cd "$ROOT_DIR/frontend"
npm run dev > "$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!

echo "Waiting for servers to be ready..."
for i in $(seq 1 30); do
    if curl -s -o /dev/null http://localhost:8000/docs && curl -s -o /dev/null http://localhost:3000/; then
        break
    fi
    sleep 1
done

if ! curl -s -o /dev/null http://localhost:8000/docs; then
    echo "Backend failed to start. Check $BACKEND_LOG"
    exit 1
fi
if ! curl -s -o /dev/null http://localhost:3000/; then
    echo "Frontend failed to start. Check $FRONTEND_LOG"
    exit 1
fi

echo "Backend:  http://localhost:8000 (docs at /docs)"
echo "Frontend: http://localhost:3000"

if command -v open > /dev/null 2>&1; then
    open "http://localhost:3000"
fi

echo "Press Ctrl+C to stop both servers."
wait

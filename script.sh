#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Load .env so DATABASE_URL and friends are available to this script.
if [ -f "$ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

echo "==> Family Money Manager launcher"

# 1. Ensure databases exist (ignore errors if they already do or the role
#    lacks CREATEDB — in that case create them once as a superuser).
echo "==> Ensuring PostgreSQL databases exist"
createdb moneymgmt 2>/dev/null || echo "   moneymgmt: already exists or must be created by a superuser (ok)"
createdb moneymgmt_test 2>/dev/null || echo "   moneymgmt_test: already exists or must be created by a superuser (ok)"

# 2. Backend setup
echo "==> Setting up backend"
cd "$ROOT/backend"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q -r requirements.txt
echo "==> Running migrations"
alembic upgrade head

# 3. Start backend in background
echo "==> Starting backend on http://192.168.1.145:8000"
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# 4. Frontend setup + start
echo "==> Setting up frontend"
cd "$ROOT/frontend"
if [ ! -d "node_modules" ]; then
  npm install
fi
echo "==> Starting frontend on http://192.168.1.145:3000"
npm run dev &
FRONTEND_PID=$!

# 5. Clean shutdown on Ctrl-C
trap 'echo "==> Stopping..."; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true; exit 0' INT TERM

echo "==> Both services running. Press Ctrl-C to stop."
wait

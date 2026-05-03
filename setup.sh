#!/usr/bin/env bash
# One-shot setup for local dev. Idempotent.
set -euo pipefail
cd "$(dirname "$0")"

echo "==> Backend: python venv + pip install"
cd backend
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
deactivate || true
cd ..

echo "==> Frontend: npm install"
cd frontend
npm install --silent
cd ..

echo ""
echo "Done. To run BotSphere AI:"
echo "  Terminal 1:   cd backend && source .venv/bin/activate && BOTSPHERE_USE_MOCK_DB=1 uvicorn main:app --reload"
echo "  Terminal 2:   cd frontend && npm run dev"

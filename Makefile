.PHONY: dev backend frontend test build clean install install-dev lint typecheck

install:
	cd backend && python -m venv .venv && . .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt
	cd frontend && npm install

install-dev: install
	cd backend && . .venv/bin/activate && pip install -r requirements-dev.txt

backend:
	cd backend && . .venv/bin/activate && BOTSPHERE_USE_MOCK_DB=1 uvicorn main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

dev:
	@echo ">> Starting backend (port 8000) and frontend (port 5173) — Ctrl-C to stop"
	@(cd backend && . .venv/bin/activate && BOTSPHERE_USE_MOCK_DB=1 uvicorn main:app --reload --port 8000 &) && \
	 (cd frontend && npm run dev)

test:
	cd backend && . .venv/bin/activate && pip install -q -r requirements-dev.txt && BOTSPHERE_USE_MOCK_DB=1 pytest -q

lint typecheck:
	cd frontend && npm run lint

build:
	cd frontend && npm run build

clean:
	rm -rf backend/.venv backend/__pycache__ frontend/node_modules frontend/dist

"""Pytest fixtures for BotSphere AI smoke tests.

We boot the FastAPI app in mongomock dev mode and expose a synchronous
TestClient so individual tests can hit any of the 134+ routes without
spinning up a real Mongo or scheduler.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Make `backend/` importable as a top-level package directory.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

# Force mongomock + dev-mode auth before any imports that read env vars.
os.environ.setdefault("BOTSPHERE_USE_MOCK_DB", "1")
os.environ.pop("ADMIN_TOKEN", None)


@pytest.fixture(scope="session")
def app():
    from main import app as fastapi_app  # noqa: WPS433
    return fastapi_app


@pytest.fixture()
def client(app):
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c

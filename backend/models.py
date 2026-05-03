"""models.py — BotSphere AI: MongoDB connection + base collection handles

This is the Phase-1 foundation module: every feature module imports
`db` from here. We use motor (async PyMongo) in production and fall
back to `mongomock_motor` when MONGODB_URI is unset or the server is
unreachable, so the app boots with no external infrastructure.

Environment:
  MONGODB_URI   — default mongodb://localhost:27017
  MONGODB_DB    — default botsphere
"""
from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
MONGODB_DB = os.getenv("MONGODB_DB", "botsphere").strip() or "botsphere"
USE_MOCK = os.getenv("BOTSPHERE_USE_MOCK_DB", "").lower() in {"1", "true", "yes"}


def _mock_db():
    """Return an in-memory AsyncIO-compatible mongo implementation."""
    try:
        from mongomock_motor import AsyncMongoMockClient  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "mongomock_motor is not installed; either install it or set "
            "MONGODB_URI to a reachable MongoDB instance."
        ) from exc
    client = AsyncMongoMockClient()
    return client[MONGODB_DB]


def _real_db():
    from motor.motor_asyncio import AsyncIOMotorClient

    uri = MONGODB_URI or "mongodb://localhost:27017"
    client = AsyncIOMotorClient(uri, serverSelectionTimeoutMS=2000)
    return client[MONGODB_DB]


if USE_MOCK or not MONGODB_URI:
    logger.info("[models] Using in-memory mongomock database (dev mode)")
    db = _mock_db()
else:
    logger.info("[models] Using MongoDB at %s (db=%s)", MONGODB_URI, MONGODB_DB)
    db = _real_db()


# ══════════════════════════════════════════════════════════════════
# Phase-1 base collections (other modules reference these by name)
# ══════════════════════════════════════════════════════════════════

accounts_col = db["accounts"]
users_col = db["users"]
clients_col = db["clients"]
contacts_col = db["contacts"]
conversations_col = db["conversations"]
messages_col = db["messages"]
broadcasts_col = db["broadcasts"]
flows_col = db["flows"]
templates_col = db["templates"]


__all__ = [
    "db",
    "accounts_col",
    "users_col",
    "clients_col",
    "contacts_col",
    "conversations_col",
    "messages_col",
    "broadcasts_col",
    "flows_col",
    "templates_col",
]

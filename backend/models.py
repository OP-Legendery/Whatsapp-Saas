"""
Database configuration and models for the WhatsApp Business API backend.
Uses MongoDB/Motor for async operations with mongomock_motor fallback for local development.
"""

import os
from datetime import datetime
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pydantic import BaseModel

USE_MOCK_DB = os.getenv("USE_MOCK_DB", "false").lower() == "true"

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


def get_database() -> AsyncIOMotorDatabase:
    """Get the database instance. Initializes connection if needed."""
    global _client, _db
    if _db is not None:
        return _db

    if USE_MOCK_DB:
        import mongomock_motor
        _client = mongomock_motor.MongoClient()
    else:
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
        _client = AsyncIOMotorClient(mongo_uri)

    _db = _client.get_database()
    return _db


async def init_collections():
    """Initialize collections and indexes."""
    db = get_database()

    collections = [
        "organizations",
        "users",
        "contacts",
        "messages",
        "webhooks",
        "automation_sequences",
        "automation_runs",
        "short_links",
        "ai_suggestions",
        "webhook_rules",
        "payments",
        "subscriptions",
        "bookings",
    ]

    existing = await db.list_collection_names()
    for coll in collections:
        if coll not in existing:
            await db.create_collection(coll)

    await db.organizations.create_index("org_id", unique=True)
    await db.users.create_index([("org_id", 1), ("user_id", 1)], unique=True)
    await db.contacts.create_index([("org_id", 1), ("contact_id", 1)], unique=True)
    await db.messages.create_index([("org_id", 1), ("message_id", 1)], unique=True)
    await db.automation_runs.create_index([("org_id", 1), ("run_id", 1)], unique=True)
    await db.automation_runs.create_index("status")
    await db.short_links.create_index([("org_id", 1), ("link_id", 1)], unique=True)
    await db.short_links.create_index("short_code", unique=True)
    await db.payments.create_index("session_id", unique=True)
    await db.subscriptions.create_index([("org_id", 1)], unique=True)
    await db.bookings.create_index([("org_id", 1), ("booking_id", 1)], unique=True)


def get_collections():
    """Return collection handles for convenience access."""
    db = get_database()
    return {
        "organizations": db.organizations,
        "users": db.users,
        "contacts": db.contacts,
        "messages": db.messages,
        "webhooks": db.webhooks,
        "automation_sequences": db.automation_sequences,
        "automation_runs": db.automation_runs,
        "short_links": db.short_links,
        "ai_suggestions": db.ai_suggestions,
        "webhook_rules": db.webhook_rules,
        "payments": db.payments,
        "subscriptions": db.subscriptions,
        "bookings": db.bookings,
    }


class OrganizationModel(BaseModel):
    org_id: str
    name: str
    plan: str = "free"
    created_at: datetime = None
    settings: dict = {}


class ContactModel(BaseModel):
    org_id: str
    contact_id: str
    phone: str
    name: Optional[str] = None
    score: int = 0
    tags: list[str] = []
    custom_fields: dict = {}
    opted_in: bool = False
    created_at: datetime = None
    updated_at: datetime = None


class MessageModel(BaseModel):
    org_id: str
    message_id: str
    from_phone: str
    to_phone: str
    direction: str
    message_type: str = "text"
    content: str
    media_url: Optional[str] = None
    status: str = "received"
    created_at: datetime = None


class AutomationSequenceModel(BaseModel):
    org_id: str
    sequence_id: str
    name: str
    trigger_type: str
    trigger_value: Optional[str] = None
    steps: list[dict]
    is_active: bool = True
    created_at: datetime = None


class AutomationRunModel(BaseModel):
    org_id: str
    run_id: str
    sequence_id: str
    contact_id: str
    status: str = "pending"
    current_step: int = 0
    step_data: dict = {}
    scheduled_resume: Optional[datetime] = None
    started_at: datetime = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

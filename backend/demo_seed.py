"""demo_seed.py — Populate the in-memory mock DB with realistic demo data.

Runs only when BOTSPHERE_USE_MOCK_DB=1 (or no MONGODB_URI configured),
so production databases are never touched. This is what makes the
Dashboard / RealAnalytics / MetaCompliance pages look alive in demo
mode instead of showing an empty state.
"""
from __future__ import annotations

import logging
import os
import random
from datetime import datetime, timedelta, timezone
from typing import List

import bcrypt

from models import db

logger = logging.getLogger(__name__)

DEMO_PHONE_ID = "demo_phone_001"
DEMO_WABA_ID = "demo_waba_001"
DEMO_SERVICE = "BotSphere Demo"
DEMO_ORG_ID = "demo-org"
DEMO_ORG_SLUG = "botsphere-demo"
DEMO_USER_ID = "demo-user"


def _is_demo_mode() -> bool:
    if os.getenv("BOTSPHERE_USE_MOCK_DB", "").lower() in {"1", "true", "yes"}:
        return True
    return not os.getenv("MONGODB_URI", "").strip()


async def seed_demo_data() -> None:
    """Idempotently seed the mock DB with demo clients, contacts, messages,
    payments, bookings and templates so the demo dashboard renders."""
    if not _is_demo_mode():
        return

    clients_col = db["clients"]
    existing = await clients_col.find_one({"phone_number_id": DEMO_PHONE_ID})
    if existing:
        return  # already seeded

    now = datetime.now(timezone.utc)

    # ── 1. Demo workspace + client ───────────────────────────────
    await db["organisations"].update_one(
        {"org_id": DEMO_ORG_ID},
        {"$set": {
            "org_id": DEMO_ORG_ID,
            "name": "BotSphere Demo",
            "slug": DEMO_ORG_SLUG,
            "owner_user_id": DEMO_USER_ID,
            "plan": "free-forever",
            "public_welcome": "Hi! BotSphere Demo is online. Ask about bookings, payments, automations or AI support.",
            "brand_colour": "#3b82f6",
            "created_at": now - timedelta(days=120),
        }},
        upsert=True,
    )
    await db["users"].update_one(
        {"user_id": DEMO_USER_ID},
        {"$set": {
            "user_id": DEMO_USER_ID,
            "org_id": DEMO_ORG_ID,
            "email": "demo@botsphere.local",
            "password_hash": bcrypt.hashpw(b"botsphere-demo", bcrypt.gensalt(rounds=4)).decode(),
            "role": "owner",
            "name": "Demo Owner",
            "created_at": now - timedelta(days=120),
            "last_login_at": now,
        }},
        upsert=True,
    )

    await clients_col.insert_one({
        "phone_number_id": DEMO_PHONE_ID,
        "waba_id": DEMO_WABA_ID,
        "display_number": "+91 98765 00000",
        "service_name": DEMO_SERVICE,
        "status": "active",
        "created_at": now - timedelta(days=120),
    })

    # ── 2. Contacts ──────────────────────────────────────────────
    first_names = ["Rahul", "Priya", "Amit", "Sneha", "Vikram", "Anita",
                   "Karan", "Diya", "Rohan", "Neha", "Aditya", "Meera",
                   "Arjun", "Kavya", "Sanjay", "Ishita", "Dev", "Tara"]
    last_names = ["Sharma", "Patel", "Kumar", "Joshi", "Nair", "Singh",
                  "Verma", "Reddy", "Iyer", "Mehta", "Desai", "Kapoor"]
    contact_docs = []
    for i in range(240):
        created = now - timedelta(days=random.randint(0, 90),
                                  hours=random.randint(0, 23))
        contact_docs.append({
            "phone_number_id": DEMO_PHONE_ID,
            "user_phone": f"+9198{random.randint(10000000, 99999999)}",
            "name": f"{random.choice(first_names)} {random.choice(last_names)}",
            "email": f"user{i}@example.com",
            "tags": random.sample(["lead", "customer", "vip", "cold", "hot"],
                                  k=random.randint(1, 2)),
            "lead_score": random.randint(20, 95),
            "created_at": created,
            "last_seen": created + timedelta(hours=random.randint(1, 48)),
        })
    await db["contacts"].insert_many(contact_docs)

    # ── 3. Messages ──────────────────────────────────────────────
    directions = ["in", "out"]
    statuses = ["sent", "delivered", "read", "replied"]
    message_docs = []
    for _ in range(2400):
        created = now - timedelta(days=random.randint(0, 30),
                                  hours=random.randint(0, 23),
                                  minutes=random.randint(0, 59))
        direction = random.choices(directions, weights=[0.35, 0.65])[0]
        message_docs.append({
            "phone_number_id": DEMO_PHONE_ID,
            "direction": direction,
            "user_phone": f"+9198{random.randint(10000000, 99999999)}",
            "text": random.choice([
                "Hi, I want to know more",
                "Thanks for the info!",
                "Please send the catalog",
                "When will my order arrive?",
                "Payment done.",
                "Book me a slot for tomorrow",
            ]),
            "status": random.choice(statuses) if direction == "out" else "received",
            "created_at": created,
        })
    await db["messages"].insert_many(message_docs)

    # ── 4. Payment ledger (successful orders) ────────────────────
    ledger_docs = []
    for _ in range(48):
        created = now - timedelta(days=random.randint(0, 30))
        amount = random.choice([49900, 99900, 149900, 199900, 299900, 499900])
        ledger_docs.append({
            "phone_number_id": DEMO_PHONE_ID,
            "amount_paise": amount,
            "purpose": random.choice(["product", "subscription", "booking", "service"]),
            "status": "paid",
            "created_at": created,
        })
    await db["payment_ledger"].insert_many(ledger_docs)

    # ── 5. Bookings ──────────────────────────────────────────────
    # Seed a synthetic calendar so bookings satisfy the
    # (calendar_id, slot_start_iso) unique index in booking_engine.
    demo_calendar_id = "demo_cal_001"
    await db["calendars"].insert_one({
        "_id": demo_calendar_id,
        "calendar_id": demo_calendar_id,
        "phone_number_id": DEMO_PHONE_ID,
        "name": "Demo Consultation Calendar",
        "slot_minutes": 30,
        "buffer_minutes": 0,
        "timezone": "Asia/Kolkata",
        "created_at": now - timedelta(days=60),
    })
    booking_docs = []
    used_slots: set[str] = set()
    for i in range(23):
        # Deterministic, unique slot per booking — avoids duplicate-key
        # collisions on (calendar_id, slot_start_iso).
        slot_start = (now + timedelta(days=1 + (i // 3), hours=9 + (i % 6),
                                      minutes=(i * 10) % 60)).replace(microsecond=0)
        slot_iso = slot_start.isoformat()
        if slot_iso in used_slots:
            continue
        used_slots.add(slot_iso)
        created = now - timedelta(days=random.randint(0, 30))
        booking_docs.append({
            "calendar_id": demo_calendar_id,
            "phone_number_id": DEMO_PHONE_ID,
            "user_phone": f"+9198{random.randint(10000000, 99999999)}",
            "customer_name": f"{random.choice(first_names)} {random.choice(last_names)}",
            "slot_start": slot_start,
            "slot_start_iso": slot_iso,
            "status": random.choice(["confirmed", "confirmed", "pending"]),
            "created_at": created,
        })
    if booking_docs:
        await db["bookings"].insert_many(booking_docs)

    # ── 6. Templates ─────────────────────────────────────────────
    template_docs: List[dict] = []
    for name, status in [
        ("welcome_message", "APPROVED"),
        ("order_confirmation", "APPROVED"),
        ("payment_reminder", "APPROVED"),
        ("appointment_reminder", "APPROVED"),
        ("flash_sale_offer", "PENDING"),
        ("win_back_30d", "REJECTED"),
    ]:
        template_docs.append({
            "phone_number_id": DEMO_PHONE_ID,
            "waba_id": DEMO_WABA_ID,
            "name": name,
            "language": "en_US",
            "category": "MARKETING",
            "status": status,
            "components": [{"type": "BODY", "text": f"Hi {{{{1}}}}, this is a {name}."}],
            "updated_at": now - timedelta(days=random.randint(0, 7)),
        })
    await db["templates"].insert_many(template_docs)

    logger.info("[demo_seed] seeded demo data for %s", DEMO_PHONE_ID)

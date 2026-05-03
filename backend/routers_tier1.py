"""
Tier 1 Router: Core business features including Meta compliance, onboarding, 
payments, booking, subscriptions, and basic analytics.
"""

import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel

from auth import UserContext, get_current_user, create_access_token, decode_token
from models import get_database
from utils import require_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Tier 1 - Core Features"])


class OrganizationCreate(BaseModel):
    name: str
    email: str
    plan: str = "free"


class WebhookVerifyRequest(BaseModel):
    hub_mode: str
    hub_verify_token: str
    hub_challenge: str


@router.get("/meta/webhook")
async def verify_webhook(
    mode: str = Query(...),
    token: str = Query(...),
    challenge: str = Query(...),
):
    """Meta webhook verification endpoint."""
    verify_token = os.getenv("META_VERIFY_TOKEN", "whatsapp_secret_token")
    if token != verify_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid verification token")
    return int(challenge)


@router.post("/meta/webhook")
async def receive_webhook(request: Request, user: UserContext = Depends(get_current_user)):
    """Receive and process incoming Meta webhook events."""
    payload = await request.json()

    from whatsapp_client import parse_webhook_event
    event = parse_webhook_event(payload)

    if event.get("direction") == "inbound" and event.get("from_phone"):
        contact_id = event["from_phone"]

        await _upsert_contact_from_webhook(user.org_id, contact_id, event)

        from orchestrator import get_orchestrator
        orchestrator = get_orchestrator()

        event["org_id"] = user.org_id
        event["contact_id"] = contact_id

        result = await orchestrator.process_event(event)

        if result.get("action") == "reply" and result.get("message"):
            from whatsapp_client import send_whatsapp_message
            await send_whatsapp_message(user.org_id, contact_id, result["message"])

        return {"status": "processed"}

    return {"status": "ignored"}


async def _upsert_contact_from_webhook(org_id: str, contact_id: str, event: dict):
    """Upsert contact from webhook event."""
    db = get_database()
    contacts = db.contacts

    existing = await contacts.find_one({"org_id": org_id, "contact_id": contact_id})

    if existing:
        await contacts.update_one(
            {"org_id": org_id, "contact_id": contact_id},
            {"$set": {"updated_at": datetime.now(timezone.utc)}},
        )
    else:
        doc = {
            "org_id": org_id,
            "contact_id": contact_id,
            "phone": contact_id,
            "name": event.get("contact_name"),
            "score": 0,
            "tags": [],
            "custom_fields": {},
            "opted_in": False,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        await contacts.insert_one(doc)


@router.post("/onboarding/organization")
async def create_organization(
    data: OrganizationCreate,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a new organization."""
    db = get_database()

    existing = await db.organizations.find_one({"org_id": user.org_id})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Organization already exists")

    org_doc = {
        "org_id": user.org_id,
        "name": data.name,
        "email": data.email,
        "plan": data.plan,
        "created_at": datetime.now(timezone.utc),
        "settings": {},
    }

    await db.organizations.insert_one(org_doc)
    return {"org_id": user.org_id, "created": True}


@router.get("/onboarding/status")
async def get_onboarding_status(user: UserContext = Depends(get_current_user)) -> dict:
    """Get onboarding completion status."""
    db = get_database()

    org = await db.organizations.find_one({"org_id": user.org_id})

    steps = {
        "organization": bool(org),
        "phone_connected": bool(os.getenv("WHATSAPP_PHONE_NUMBER_ID")),
        "webhook_configured": bool(os.getenv("WHATSAPP_ACCESS_TOKEN")),
        "ai_enabled": bool(os.getenv("LLM_PROVIDER")),
    }

    return {
        "completed": all(steps.values()),
        "steps": steps,
        "next_step": "webhook_configured" if org else "organization",
    }


@router.post("/payments/checkout")
async def create_checkout_session(
    amount: int,
    currency: str = "USD",
    description: str = "WhatsApp Business Plan",
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a payment checkout session."""
    import secrets

    session_id = secrets.token_urlsafe(32)

    db = get_database()
    session_doc = {
        "session_id": session_id,
        "org_id": user.org_id,
        "amount": amount,
        "currency": currency,
        "description": description,
        "status": "pending",
        "created_at": datetime.now(timezone.utc),
    }
    await db.payments.insert_one(session_doc)

    stripe_key = os.getenv("STRIPE_SECRET_KEY", "")
    if stripe_key:
        from stripe import CheckoutSession
        pass

    return {
        "session_id": session_id,
        "amount": amount,
        "currency": currency,
        "checkout_url": f"/payments/session/{session_id}",
    }


@router.get("/payments/sessions/{session_id}")
async def get_payment_session(
    session_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get payment session details."""
    db = get_database()
    session = await db.payments.find_one(
        {"session_id": session_id, "org_id": user.org_id}
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    session.pop("_id", None)
    return session


@router.post("/payments/webhook")
async def payment_webhook(request: Request):
    """Handle payment provider webhooks."""
    payload = await request.json()

    session_id = payload.get("session_id")
    status = payload.get("status")

    if session_id and status:
        db = get_database()
        await db.payments.update_one(
            {"session_id": session_id},
            {
                "$set": {
                    "status": status,
                    "completed_at": datetime.now(timezone.utc),
                }
            },
        )

        if status == "completed":
            await db.organizations.update_one(
                {"org_id": payload.get("org_id")},
                {"$set": {"plan": "premium"}},
            )

    return {"received": True}


@router.post("/subscriptions")
async def create_subscription(
    plan: str,
    billing_cycle: str = "monthly",
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a new subscription."""
    db = get_database()

    existing = await db.subscriptions.find_one(
        {"org_id": user.org_id, "status": "active"}
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Active subscription exists")

    subscription_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    if billing_cycle == "monthly":
        next_billing = now + timedelta(days=30)
    else:
        next_billing = now + timedelta(days=365)

    sub_doc = {
        "subscription_id": subscription_id,
        "org_id": user.org_id,
        "plan": plan,
        "billing_cycle": billing_cycle,
        "status": "active",
        "started_at": now,
        "next_billing_date": next_billing,
    }

    await db.subscriptions.insert_one(sub_doc)

    return {
        "subscription_id": subscription_id,
        "plan": plan,
        "status": "active",
        "next_billing_date": next_billing.isoformat(),
    }


@router.get("/subscriptions/current")
async def get_current_subscription(user: UserContext = Depends(get_current_user)) -> dict:
    """Get the current active subscription."""
    db = get_database()
    sub = await db.subscriptions.find_one(
        {"org_id": user.org_id, "status": "active"}
    )
    if not sub:
        return {"subscription_id": None, "plan": "free", "status": "none"}

    sub.pop("_id", None)
    return sub


@router.post("/subscriptions/cancel")
async def cancel_subscription(user: UserContext = Depends(get_current_user)) -> dict:
    """Cancel the current subscription."""
    db = get_database()
    result = await db.subscriptions.update_one(
        {"org_id": user.org_id, "status": "active"},
        {
            "$set": {
                "status": "cancelled",
                "cancelled_at": datetime.now(timezone.utc),
            }
        },
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active subscription")

    return {"cancelled": True}


@router.post("/bookings")
async def create_booking(
    contact_id: str,
    service: str,
    scheduled_time: datetime,
    duration_minutes: int = 30,
    notes: Optional[str] = None,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a new booking appointment."""
    db = get_database()
    booking_id = str(uuid.uuid4())

    booking_doc = {
        "booking_id": booking_id,
        "org_id": user.org_id,
        "contact_id": contact_id,
        "service": service,
        "scheduled_time": scheduled_time,
        "duration_minutes": duration_minutes,
        "notes": notes,
        "status": "confirmed",
        "created_at": datetime.now(timezone.utc),
    }

    await db.bookings.insert_one(booking_doc)

    return {
        "booking_id": booking_id,
        "status": "confirmed",
        "scheduled_time": scheduled_time.isoformat(),
    }


@router.get("/bookings")
async def list_bookings(
    status: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """List bookings with optional filters."""
    db = get_database()
    query = {"org_id": user.org_id}

    if status:
        query["status"] = status
    if date_from or date_to:
        query["scheduled_time"] = {}
        if date_from:
            query["scheduled_time"]["$gte"] = date_from
        if date_to:
            query["scheduled_time"]["$lte"] = date_to

    cursor = db.bookings.find(query).sort("scheduled_time", 1).limit(100)
    bookings = await cursor.to_list(length=100)

    for b in bookings:
        b.pop("_id", None)
    return bookings


@router.patch("/bookings/{booking_id}")
async def update_booking(
    booking_id: str,
    status: Optional[str] = None,
    scheduled_time: Optional[datetime] = None,
    notes: Optional[str] = None,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Update a booking."""
    db = get_database()

    updates = {}
    if status:
        updates["status"] = status
    if scheduled_time:
        updates["scheduled_time"] = scheduled_time
    if notes is not None:
        updates["notes"] = notes

    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)

    result = await db.bookings.update_one(
        {"booking_id": booking_id, "org_id": user.org_id},
        {"$set": updates},
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    return {"booking_id": booking_id, "updated": True}


@router.delete("/bookings/{booking_id}")
async def cancel_booking(
    booking_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Cancel a booking."""
    db = get_database()
    result = await db.bookings.update_one(
        {"booking_id": booking_id, "org_id": user.org_id},
        {
            "$set": {
                "status": "cancelled",
                "cancelled_at": datetime.now(timezone.utc),
            }
        },
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    return {"booking_id": booking_id, "cancelled": True}


@router.get("/analytics/overview")
async def get_analytics_overview(
    days: int = 7,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get high-level analytics overview."""
    from datetime import timedelta

    days = min(days, 90)
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    db = get_database()

    total_messages = await db.messages.count_documents(
        {"org_id": user.org_id, "created_at": {"$gte": start_date}}
    )

    inbound_count = await db.messages.count_documents(
        {"org_id": user.org_id, "direction": "inbound", "created_at": {"$gte": start_date}}
    )

    new_contacts = await db.contacts.count_documents(
        {"org_id": user.org_id, "created_at": {"$gte": start_date}}
    )

    active_sequences = await db.automation_sequences.count_documents(
        {"org_id": user.org_id, "is_active": True}
    )

    completed_runs = await db.automation_runs.count_documents(
        {"org_id": user.org_id, "status": "completed", "started_at": {"$gte": start_date}}
    )

    return {
        "period_days": days,
        "start_date": start_date.isoformat(),
        "total_messages": total_messages,
        "inbound_messages": inbound_count,
        "new_contacts": new_contacts,
        "active_sequences": active_sequences,
        "completed_automation_runs": completed_runs,
    }


@router.get("/analytics/messages")
async def get_message_analytics(
    days: int = 30,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get detailed message analytics."""
    from datetime import timedelta

    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    db = get_database()

    pipeline = [
        {
            "$match": {
                "org_id": user.org_id,
                "created_at": {"$gte": start_date},
            }
        },
        {
            "$group": {
                "_id": {
                    "date": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                    "direction": "$direction",
                },
                "count": {"$sum": 1},
            }
        },
        {"$sort": {"_id.date": 1}},
    ]

    cursor = db.messages.aggregate(pipeline)
    results = await cursor.to_list(length=days * 2)

    daily_data = {}
    for r in results:
        date = r["_id"]["date"]
        direction = r["_id"]["direction"]
        if date not in daily_data:
            daily_data[date] = {"inbound": 0, "outbound": 0}
        daily_data[date][direction] = r["count"]

    return {
        "period_days": days,
        "daily_breakdown": [{"date": k, **v} for k, v in sorted(daily_data.items())],
    }


@router.post("/short-links")
async def create_short_link(
    original_url: str,
    campaign: Optional[str] = None,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a short link for tracking."""
    import secrets

    db = get_database()
    link_id = str(uuid.uuid4())
    short_code = secrets.token_urlsafe(6)

    doc = {
        "link_id": link_id,
        "org_id": user.org_id,
        "short_code": short_code,
        "original_url": original_url,
        "campaign": campaign,
        "clicks": 0,
        "created_at": datetime.now(timezone.utc),
    }

    await db.short_links.insert_one(doc)

    base_url = os.getenv("BASE_URL", "https://wa.me")
    return {
        "link_id": link_id,
        "short_url": f"{base_url}/{short_code}",
        "original_url": original_url,
    }


@router.get("/short-links")
async def list_short_links(user: UserContext = Depends(get_current_user)) -> list[dict]:
    """List all short links for the organization."""
    db = get_database()
    cursor = db.short_links.find({"org_id": user.org_id}).sort("created_at", -1)
    links = await cursor.to_list(length=100)
    for link in links:
        link.pop("_id", None)
    return links


@router.get("/short-links/{link_id}/stats")
async def get_link_stats(
    link_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get statistics for a short link."""
    db = get_database()
    link = await db.short_links.find_one(
        {"link_id": link_id, "org_id": user.org_id}
    )
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")

    return {
        "link_id": link_id,
        "clicks": link.get("clicks", 0),
        "created_at": link.get("created_at"),
    }
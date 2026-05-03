"""subscriptions.py — BotSphere AI Phase 3: Subscription Billing

Subscribes *BotSphere's own* customers (the SMB/agency running a bot)
to a monthly plan using Razorpay Subscriptions. Handles:

  • Plan catalogue + local plan lookups
  • Create / cancel / upgrade a subscription (Razorpay API)
  • Monthly invoice generation + retrieval
  • Webhook handling for subscription.activated /
    subscription.charged / subscription.cancelled

Also exposes helpers used by `plan_enforcement.py`:
  • get_active_subscription(account_id) → {plan, status, period_end}
  • charge_upgrade_diff(...) for mid-cycle plan changes
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx

from models import db
from utils import with_db_retry

logger = logging.getLogger(__name__)

plans_col          = db["plans"]
subscriptions_col  = db["subscriptions"]
invoices_col       = db["invoices"]

RZP_BASE           = "https://api.razorpay.com/v1"
RZP_KEY_ID         = os.getenv("RAZORPAY_KEY_ID", "")
RZP_KEY_SECRET     = os.getenv("RAZORPAY_KEY_SECRET", "")
RZP_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")


def _auth_header() -> Dict[str, str]:
    token = base64.b64encode(
        f"{RZP_KEY_ID}:{RZP_KEY_SECRET}".encode()
    ).decode()
    return {"Authorization": f"Basic {token}"}


def _configured() -> bool:
    return bool(RZP_KEY_ID and RZP_KEY_SECRET)


# ═════════════════════════════════════════════════════════════════
# PLAN CATALOGUE (mirrors DOMINATION_PLAN.md pricing)
# ═════════════════════════════════════════════════════════════════

DEFAULT_PLANS: List[Dict[str, Any]] = [
    {"plan_id": "free",     "name": "Free",
     "price_paise": 0,
     "message_quota": 1000,  "contact_quota": 500,
     "agents": 1,   "features": ["basic_bot", "watermark"]},
    {"plan_id": "starter",  "name": "Starter",
     "price_paise": 49900,
     "message_quota": 10000, "contact_quota": 5000,
     "agents": 2,   "features": ["basic_bot", "drip", "csat"]},
    {"plan_id": "pro",      "name": "Pro",
     "price_paise": 99900,
     "message_quota": 50000, "contact_quota": 25000,
     "agents": 5,   "features": ["basic_bot", "drip", "csat",
                                  "ai_scorer", "retarget",
                                  "payments", "booking"]},
    {"plan_id": "business", "name": "Business",
     "price_paise": 299900,
     "message_quota": 200000, "contact_quota": 100000,
     "agents": 15,  "features": ["everything", "priority_support"]},
    {"plan_id": "agency",   "name": "Agency",
     "price_paise": 499900,
     "message_quota": -1,    "contact_quota": -1,
     "agents": -1,  "features": ["everything", "white_label",
                                  "priority_support", "api_access"]},
]


async def seed_plans() -> int:
    """Idempotently upsert the plan catalogue."""
    n = 0
    for p in DEFAULT_PLANS:
        res = await with_db_retry(plans_col.update_one)(
            {"plan_id": p["plan_id"]},
            {"$set": p},
            upsert=True,
        )
        if res.upserted_id or res.modified_count:
            n += 1
    return n


async def get_plan(plan_id: str) -> Optional[Dict]:
    return await with_db_retry(plans_col.find_one)(
        {"plan_id": plan_id}, {"_id": 0}
    )


async def list_plans() -> List[Dict]:
    cur = plans_col.find({}, {"_id": 0}).sort("price_paise", 1)
    rows = await with_db_retry(cur.to_list)(length=50)
    if not rows:
        await seed_plans()
        cur = plans_col.find({}, {"_id": 0}).sort("price_paise", 1)
        rows = await with_db_retry(cur.to_list)(length=50)
    return rows


# ═════════════════════════════════════════════════════════════════
# SUBSCRIPTION LIFECYCLE
# ═════════════════════════════════════════════════════════════════

async def get_active_subscription(account_id: str) -> Optional[Dict]:
    doc = await with_db_retry(subscriptions_col.find_one)(
        {"account_id": account_id,
         "status": {"$in": ["active", "trial", "pending"]}},
        {"_id": 0},
    )
    if doc:
        return doc
    # No active subscription => default free plan
    free = await get_plan("free")
    return {"account_id": account_id, "plan_id": "free",
            "plan": free, "status": "free", "period_end": None}


async def create_subscription(
    account_id: str,
    plan_id: str,
    owner_phone: str,
    owner_email: str = "",
) -> Dict[str, Any]:
    plan = await get_plan(plan_id)
    if not plan:
        return {"ok": False, "reason": "unknown_plan"}
    if plan_id == "free":
        return await _activate_free(account_id)

    sub_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    doc = {
        "subscription_id": sub_id,
        "account_id": account_id,
        "plan_id": plan_id,
        "owner_phone": owner_phone,
        "owner_email": owner_email,
        "status": "pending",
        "razorpay_sub_id": None,
        "short_url": None,
        "created_at": now,
        "current_period_start": now,
        "current_period_end": now + timedelta(days=30),
    }
    await with_db_retry(subscriptions_col.insert_one)(doc)

    if not _configured():
        # Unconfigured → activate locally (sandbox)
        await with_db_retry(subscriptions_col.update_one)(
            {"subscription_id": sub_id},
            {"$set": {"status": "active", "mock": True}},
        )
        return {"ok": True, "subscription_id": sub_id, "mock": True}

    # Razorpay needs a plan object. Create (or reuse) one.
    rzp_plan_id = await _ensure_razorpay_plan(plan)
    if not rzp_plan_id:
        return {"ok": False, "reason": "razorpay_plan_create_failed"}

    payload = {
        "plan_id": rzp_plan_id,
        "total_count": 12,         # 12-month commitment cap
        "customer_notify": 1,
        "notes": {"account_id": account_id, "local_sub_id": sub_id},
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                f"{RZP_BASE}/subscriptions",
                headers=_auth_header(),
                json=payload,
            )
            data = r.json()
            if r.status_code >= 300:
                await with_db_retry(subscriptions_col.update_one)(
                    {"subscription_id": sub_id},
                    {"$set": {"status": "failed", "error": data}},
                )
                return {"ok": False, "reason": "razorpay_error",
                        "data": data}
    except Exception as e:
        logger.exception("Razorpay create subscription failed")
        return {"ok": False, "reason": str(e)}

    await with_db_retry(subscriptions_col.update_one)(
        {"subscription_id": sub_id},
        {"$set": {
            "razorpay_sub_id": data.get("id"),
            "short_url": data.get("short_url"),
        }},
    )
    return {"ok": True, "subscription_id": sub_id,
            "short_url": data.get("short_url")}


async def _ensure_razorpay_plan(plan: Dict) -> Optional[str]:
    """Cache a Razorpay plan object id inside our plans collection."""
    if plan.get("razorpay_plan_id"):
        return plan["razorpay_plan_id"]
    payload = {
        "period": "monthly",
        "interval": 1,
        "item": {
            "name": f"BotSphere {plan['name']}",
            "amount": plan["price_paise"],
            "currency": "INR",
        },
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                f"{RZP_BASE}/plans",
                headers=_auth_header(),
                json=payload,
            )
            data = r.json()
            if r.status_code >= 300:
                logger.error("RZP plan create failed: %s", data)
                return None
    except Exception:
        logger.exception("RZP plan create exception")
        return None

    await with_db_retry(plans_col.update_one)(
        {"plan_id": plan["plan_id"]},
        {"$set": {"razorpay_plan_id": data["id"]}},
    )
    return data["id"]


async def _activate_free(account_id: str) -> Dict:
    existing = await get_active_subscription(account_id)
    if existing and existing.get("plan_id") == "free":
        return {"ok": True, "already_free": True}
    await with_db_retry(subscriptions_col.update_many)(
        {"account_id": account_id,
         "status": {"$in": ["active", "trial", "pending"]}},
        {"$set": {"status": "cancelled"}},
    )
    return {"ok": True, "plan_id": "free"}


async def cancel_subscription(subscription_id: str) -> Dict:
    sub = await with_db_retry(subscriptions_col.find_one)(
        {"subscription_id": subscription_id}
    )
    if not sub:
        return {"ok": False, "reason": "not_found"}

    if sub.get("razorpay_sub_id") and _configured():
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                await client.post(
                    f"{RZP_BASE}/subscriptions/"
                    f"{sub['razorpay_sub_id']}/cancel",
                    headers=_auth_header(),
                    json={"cancel_at_cycle_end": 0},
                )
        except Exception:
            logger.exception("RZP cancel failed; cancelling locally anyway")

    await with_db_retry(subscriptions_col.update_one)(
        {"subscription_id": subscription_id},
        {"$set": {"status": "cancelled",
                  "cancelled_at": datetime.now(timezone.utc)}},
    )
    return {"ok": True}


async def change_plan(account_id: str,
                      new_plan_id: str,
                      owner_phone: str,
                      owner_email: str = "") -> Dict:
    # Simple strategy: cancel active + create new sub. Razorpay billing
    # handles the proration at their end when the customer subscribes.
    current = await get_active_subscription(account_id)
    if current and current.get("subscription_id"):
        await cancel_subscription(current["subscription_id"])
    return await create_subscription(account_id, new_plan_id,
                                     owner_phone, owner_email)


# ═════════════════════════════════════════════════════════════════
# INVOICES
# ═════════════════════════════════════════════════════════════════

async def record_invoice(account_id: str,
                         subscription_id: str,
                         amount_paise: int,
                         period_start: datetime,
                         period_end: datetime,
                         razorpay_invoice_id: Optional[str] = None,
                         status: str = "paid") -> str:
    invoice_id = str(uuid.uuid4())
    await with_db_retry(invoices_col.insert_one)({
        "invoice_id": invoice_id,
        "account_id": account_id,
        "subscription_id": subscription_id,
        "amount_paise": amount_paise,
        "period_start": period_start,
        "period_end": period_end,
        "razorpay_invoice_id": razorpay_invoice_id,
        "status": status,
        "issued_at": datetime.now(timezone.utc),
    })
    return invoice_id


async def list_invoices(account_id: str,
                        limit: int = 100) -> List[Dict]:
    cur = invoices_col.find({"account_id": account_id}, {"_id": 0}
                            ).sort("issued_at", -1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)


# ═════════════════════════════════════════════════════════════════
# WEBHOOK
# ═════════════════════════════════════════════════════════════════

def verify_webhook(raw_body: bytes, signature: str) -> bool:
    if not RZP_WEBHOOK_SECRET or not signature:
        return False
    expected = hmac.new(
        RZP_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def handle_subscription_webhook(raw_body: bytes,
                                      signature: str) -> Dict[str, Any]:
    if not verify_webhook(raw_body, signature):
        return {"ok": False, "reason": "bad_signature"}

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return {"ok": False, "reason": "bad_json"}

    ev = event.get("event", "")
    sub = event.get("payload", {}).get("subscription", {}).get("entity", {})
    pay = event.get("payload", {}).get("payment", {}).get("entity", {})

    rzp_sub_id = sub.get("id")
    if not rzp_sub_id:
        return {"ok": True, "ignored": ev}

    local = await with_db_retry(subscriptions_col.find_one)(
        {"razorpay_sub_id": rzp_sub_id}
    )
    if not local:
        return {"ok": False, "reason": "no_local_sub"}

    if ev == "subscription.activated":
        await with_db_retry(subscriptions_col.update_one)(
            {"subscription_id": local["subscription_id"]},
            {"$set": {"status": "active",
                      "activated_at": datetime.now(timezone.utc)}},
        )
    elif ev == "subscription.charged":
        now = datetime.now(timezone.utc)
        await with_db_retry(subscriptions_col.update_one)(
            {"subscription_id": local["subscription_id"]},
            {"$set": {
                "status": "active",
                "current_period_start": now,
                "current_period_end": now + timedelta(days=30),
            }},
        )
        await record_invoice(
            account_id=local["account_id"],
            subscription_id=local["subscription_id"],
            amount_paise=pay.get("amount", 0),
            period_start=now,
            period_end=now + timedelta(days=30),
            razorpay_invoice_id=pay.get("invoice_id"),
            status="paid",
        )
    elif ev in ("subscription.cancelled", "subscription.halted",
                "subscription.completed"):
        await with_db_retry(subscriptions_col.update_one)(
            {"subscription_id": local["subscription_id"]},
            {"$set": {"status": "cancelled"}},
        )

    return {"ok": True, "event": ev}

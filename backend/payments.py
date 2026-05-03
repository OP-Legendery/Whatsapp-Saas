"""payments.py — BotSphere AI Phase 3: Razorpay / UPI Payment Backend

Handles *customer-facing* payment collection through WhatsApp flows:

  • Create a Razorpay Order
  • Generate a short-lived Razorpay Payment Link (or UPI intent URL)
  • Post the link back to the customer on WhatsApp
  • Verify the Razorpay payment webhook signature
  • Mark the order as paid and fire any post-payment handoff
    (booking confirmation, drip enrollment, etc.)

Razorpay was chosen because it is the default gateway for Indian SMBs
and supports UPI / Cards / Netbanking / Wallets out of the box.

Environment variables required:
  RAZORPAY_KEY_ID
  RAZORPAY_KEY_SECRET
  RAZORPAY_WEBHOOK_SECRET

Collections:
  payment_orders         — every initiated order
  payment_ledger         — successful payment events (for analytics)
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

import httpx

from models import db
from utils import with_db_retry, _send_whatsapp

logger = logging.getLogger(__name__)

payment_orders = db["payment_orders"]
payment_ledger = db["payment_ledger"]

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
# CREATE ORDER + PAYMENT LINK
# ═════════════════════════════════════════════════════════════════

async def create_payment_link(
    phone_number_id: str,
    user_phone: str,
    amount_paise: int,
    purpose: str,                 # "booking" | "product" | "fees" | "custom"
    description: str = "",
    metadata: Optional[Dict[str, Any]] = None,
    send_on_whatsapp: bool = True,
    access_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a Razorpay Payment Link and optionally WhatsApp it to the user."""
    if amount_paise < 100:
        return {"ok": False, "reason": "amount_below_minimum"}

    local_id = str(uuid.uuid4())

    order_doc = {
        "order_id": local_id,
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "amount_paise": amount_paise,
        "currency": "INR",
        "purpose": purpose,
        "description": description,
        "metadata": metadata or {},
        "status": "created",
        "razorpay_link_id": None,
        "short_url": None,
        "payment_id": None,
        "created_at": datetime.now(timezone.utc),
        "paid_at": None,
    }
    await with_db_retry(payment_orders.insert_one)(order_doc)

    if not _configured():
        # Sandbox / un-configured mode — return a local mock URL.
        short_url = f"https://botsphere.ai/pay/mock/{local_id}"
        await with_db_retry(payment_orders.update_one)(
            {"order_id": local_id},
            {"$set": {"short_url": short_url, "razorpay_link_id": "mock"}},
        )
        return {"ok": True, "order_id": local_id,
                "short_url": short_url, "mock": True}

    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "accept_partial": False,
        "reference_id": local_id,
        "description": description or purpose.title(),
        "customer": {"contact": "+" + user_phone.lstrip("+")},
        "notify": {"sms": False, "email": False},
        "reminder_enable": True,
        "notes": {
            "botsphere_order_id": local_id,
            "purpose": purpose,
            **{k: str(v) for k, v in (metadata or {}).items()},
        },
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                f"{RZP_BASE}/payment_links",
                headers=_auth_header(),
                json=payload,
            )
            data = r.json()
            if r.status_code >= 300:
                await with_db_retry(payment_orders.update_one)(
                    {"order_id": local_id},
                    {"$set": {"status": "failed_to_create",
                              "error": data}},
                )
                return {"ok": False, "reason": "razorpay_error", "data": data}
    except Exception as e:
        logger.exception("Razorpay create_payment_link failed")
        return {"ok": False, "reason": str(e)}

    short_url = data.get("short_url")
    link_id = data.get("id")
    await with_db_retry(payment_orders.update_one)(
        {"order_id": local_id},
        {"$set": {
            "razorpay_link_id": link_id,
            "short_url": short_url,
            "status": "awaiting_payment",
        }},
    )

    if send_on_whatsapp and access_token and short_url:
        try:
            await _send_whatsapp(
                phone_number_id=phone_number_id,
                access_token=access_token,
                to=user_phone,
                message_type="text",
                payload={"body":
                    f"💳 Please complete your payment of "
                    f"₹{amount_paise/100:.2f} here:\n{short_url}\n\n"
                    f"Powered by BotSphere AI"},
            )
        except Exception:
            logger.exception("WhatsApp send of payment link failed")

    return {"ok": True, "order_id": local_id,
            "razorpay_link_id": link_id, "short_url": short_url}


# ═════════════════════════════════════════════════════════════════
# UPI-ONLY INTENT (No gateway required, for very small businesses)
# ═════════════════════════════════════════════════════════════════

def build_upi_intent(vpa: str,
                     payee_name: str,
                     amount_paise: int,
                     note: str = "Payment") -> str:
    """Return a upi://pay?... intent URL the user can tap on WhatsApp."""
    from urllib.parse import quote
    amount = f"{amount_paise / 100:.2f}"
    return (
        f"upi://pay?pa={quote(vpa)}"
        f"&pn={quote(payee_name)}"
        f"&am={amount}"
        f"&cu=INR"
        f"&tn={quote(note)}"
    )


# ═════════════════════════════════════════════════════════════════
# WEBHOOK HANDLING
# ═════════════════════════════════════════════════════════════════

def verify_razorpay_webhook(raw_body: bytes,
                            header_signature: str) -> bool:
    if not RZP_WEBHOOK_SECRET or not header_signature:
        return False
    expected = hmac.new(
        RZP_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, header_signature)


OnPaidHook = Callable[[Dict[str, Any]], "Any"]
_on_paid_hooks: List[OnPaidHook] = []


def register_on_paid(hook: OnPaidHook) -> None:
    """Register a post-payment callback. e.g. booking_engine.confirm_on_paid."""
    _on_paid_hooks.append(hook)


async def handle_razorpay_webhook(raw_body: bytes,
                                  signature: str) -> Dict[str, Any]:
    if not verify_razorpay_webhook(raw_body, signature):
        return {"ok": False, "reason": "bad_signature"}

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except Exception:
        return {"ok": False, "reason": "bad_json"}

    event_type = event.get("event", "")
    payload = event.get("payload", {})

    if event_type in ("payment_link.paid", "payment.captured"):
        pl = payload.get("payment_link", {}).get("entity", {}) or {}
        pay = payload.get("payment", {}).get("entity", {}) or {}

        local_order_id = (pl.get("reference_id")
                          or pl.get("notes", {}).get("botsphere_order_id")
                          or pay.get("notes", {}).get("botsphere_order_id"))
        if not local_order_id:
            return {"ok": False, "reason": "order_ref_missing"}

        order = await with_db_retry(payment_orders.find_one)(
            {"order_id": local_order_id}
        )
        if not order:
            return {"ok": False, "reason": "order_not_found"}
        if order.get("status") == "paid":
            return {"ok": True, "duplicate": True}

        await with_db_retry(payment_orders.update_one)(
            {"order_id": local_order_id},
            {"$set": {
                "status": "paid",
                "payment_id": pay.get("id"),
                "paid_at": datetime.now(timezone.utc),
            }},
        )
        await with_db_retry(payment_ledger.insert_one)({
            "order_id": local_order_id,
            "payment_id": pay.get("id"),
            "amount_paise": order["amount_paise"],
            "phone_number_id": order["phone_number_id"],
            "user_phone": order["user_phone"],
            "purpose": order["purpose"],
            "created_at": datetime.now(timezone.utc),
        })

        fresh = await with_db_retry(payment_orders.find_one)(
            {"order_id": local_order_id}, {"_id": 0}
        )
        for hook in _on_paid_hooks:
            try:
                result = hook(fresh)
                if hasattr(result, "__await__"):
                    await result
            except Exception:
                logger.exception("payment on_paid hook failed")

        return {"ok": True, "order_id": local_order_id}

    return {"ok": True, "ignored": event_type}


# ═════════════════════════════════════════════════════════════════
# QUERIES
# ═════════════════════════════════════════════════════════════════

async def get_order(order_id: str) -> Optional[Dict]:
    return await with_db_retry(payment_orders.find_one)(
        {"order_id": order_id}, {"_id": 0}
    )


async def list_orders(phone_number_id: str,
                      limit: int = 100) -> List[Dict]:
    cursor = payment_orders.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("created_at", -1).limit(limit)
    return await with_db_retry(cursor.to_list)(length=limit)


async def get_revenue_summary(phone_number_id: str,
                              days: int = 30) -> Dict[str, Any]:
    from datetime import timedelta
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline = [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {
            "_id": "$status",
            "count": {"$sum": 1},
            "amount_paise": {"$sum": "$amount_paise"},
        }},
    ]
    cur = payment_ledger.aggregate([
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {
            "_id": None,
            "paid_count": {"$sum": 1},
            "paid_amount_paise": {"$sum": "$amount_paise"},
        }},
    ])
    ledger_rows = await with_db_retry(cur.to_list)(length=5)

    cur2 = payment_orders.aggregate(pipeline)
    status_rows = await with_db_retry(cur2.to_list)(length=20)

    by_status = {r["_id"]: {"count": r["count"],
                            "amount_paise": r["amount_paise"]}
                 for r in status_rows}
    paid_amount = (ledger_rows[0]["paid_amount_paise"]
                   if ledger_rows else 0)
    paid_count = (ledger_rows[0]["paid_count"]
                  if ledger_rows else 0)

    return {
        "days": days,
        "paid_amount_paise": paid_amount,
        "paid_count": paid_count,
        "by_status": by_status,
    }

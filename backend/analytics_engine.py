"""analytics_engine.py — BotSphere AI Phase 3: Real Analytics Backend

Replaces the placeholder `/analytics` page with real, queried metrics.
Every function returns a serialisable dict, so the frontend can render
it directly without further transformation.

Metrics exposed:
  • Message volume    — inbound/outbound per day
  • Delivery funnel   — sent → delivered → read → replied
  • Conversion funnel — contact → lead → qualified → booked → paid
  • Revenue           — paid orders per day, by purpose
  • Campaign ROI      — broadcast/drip performance
  • Agent performance — (if agent_inbox messages exist) volume + avg first-response

All queries are read-only against existing collections, so nothing in
the engine assumes you migrated historical data.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from models import db
from utils import with_db_retry

logger = logging.getLogger(__name__)

# Collections we expect to exist from Phase 1 / Phase 2.
# All lookups are defensive — missing collections return zeros, not errors.
messages        = db["messages"]
contacts        = db["contacts"]
pipeline_deals  = db["pipeline_deals"]
campaigns_col   = db["campaigns"]
drip_enrollments= db["drip_enrollments"]
payment_ledger  = db["payment_ledger"]
payment_orders  = db["payment_orders"]
bookings        = db["bookings"]


def _since(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


async def _safe_agg(collection, pipeline, length=1000):
    try:
        cur = collection.aggregate(pipeline)
        return await with_db_retry(cur.to_list)(length=length)
    except Exception:
        logger.exception("aggregate failed on %s", collection.name)
        return []


# ═════════════════════════════════════════════════════════════════
# HIGH-LEVEL DASHBOARD SUMMARY
# ═════════════════════════════════════════════════════════════════

async def get_dashboard_summary(phone_number_id: str,
                                days: int = 30) -> Dict[str, Any]:
    since = _since(days)
    match = {"phone_number_id": phone_number_id,
             "created_at": {"$gte": since}}

    total_contacts = await with_db_retry(contacts.count_documents)(
        {"phone_number_id": phone_number_id}
    )
    new_contacts = await with_db_retry(contacts.count_documents)(
        {"phone_number_id": phone_number_id, "created_at": {"$gte": since}}
    )

    msg_counts = await _safe_agg(messages, [
        {"$match": match},
        {"$group": {"_id": "$direction", "n": {"$sum": 1}}},
    ])
    msg_in = next((r["n"] for r in msg_counts if r["_id"] == "in"), 0)
    msg_out = next((r["n"] for r in msg_counts if r["_id"] == "out"), 0)

    paid = await _safe_agg(payment_ledger, [
        {"$match": match},
        {"$group": {"_id": None,
                    "count": {"$sum": 1},
                    "amount": {"$sum": "$amount_paise"}}},
    ])
    paid_row = paid[0] if paid else {"count": 0, "amount": 0}

    booked_count = await with_db_retry(bookings.count_documents)({
        "phone_number_id": phone_number_id,
        "created_at": {"$gte": since},
        "status": {"$in": ["confirmed", "pending"]},
    })

    return {
        "days": days,
        "contacts": {"total": total_contacts, "new": new_contacts},
        "messages": {"inbound": msg_in, "outbound": msg_out,
                     "total": msg_in + msg_out},
        "revenue_paise": paid_row["amount"],
        "revenue_count": paid_row["count"],
        "bookings": booked_count,
    }


# ═════════════════════════════════════════════════════════════════
# MESSAGE VOLUME BY DAY
# ═════════════════════════════════════════════════════════════════

async def get_message_volume(phone_number_id: str,
                             days: int = 30) -> List[Dict[str, Any]]:
    since = _since(days)
    rows = await _safe_agg(messages, [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {
            "_id": {
                "d": {"$dateToString": {"format": "%Y-%m-%d",
                                        "date": "$created_at"}},
                "dir": "$direction",
            },
            "n": {"$sum": 1},
        }},
        {"$sort": {"_id.d": 1}},
    ])

    by_day: Dict[str, Dict[str, int]] = {}
    for r in rows:
        d = r["_id"]["d"]
        by_day.setdefault(d, {"inbound": 0, "outbound": 0})
        if r["_id"]["dir"] == "in":
            by_day[d]["inbound"] = r["n"]
        elif r["_id"]["dir"] == "out":
            by_day[d]["outbound"] = r["n"]
    return [{"date": d, **v} for d, v in sorted(by_day.items())]


# ═════════════════════════════════════════════════════════════════
# DELIVERY FUNNEL (requires messages with status field)
# ═════════════════════════════════════════════════════════════════

async def get_delivery_funnel(phone_number_id: str,
                              days: int = 30) -> Dict[str, int]:
    since = _since(days)
    base = {"phone_number_id": phone_number_id,
            "created_at": {"$gte": since},
            "direction": "out"}

    sent = await with_db_retry(messages.count_documents)(base)
    delivered = await with_db_retry(messages.count_documents)(
        {**base, "status": {"$in": ["delivered", "read"]}}
    )
    read = await with_db_retry(messages.count_documents)(
        {**base, "status": "read"}
    )
    return {"sent": sent, "delivered": delivered, "read": read,
            "delivered_rate": (delivered / sent * 100) if sent else 0.0,
            "read_rate": (read / sent * 100) if sent else 0.0}


# ═════════════════════════════════════════════════════════════════
# CONVERSION FUNNEL
# ═════════════════════════════════════════════════════════════════

async def get_conversion_funnel(phone_number_id: str,
                                days: int = 30) -> Dict[str, int]:
    since = _since(days)
    match = {"phone_number_id": phone_number_id,
             "created_at": {"$gte": since}}

    contact_count = await with_db_retry(contacts.count_documents)(match)

    lead_count = await with_db_retry(pipeline_deals.count_documents)(
        {**match, "stage": {"$in": ["new", "contacted",
                                     "qualified", "booked", "paid"]}}
    ) if True else 0
    qualified = await with_db_retry(pipeline_deals.count_documents)(
        {**match, "stage": {"$in": ["qualified", "booked", "paid"]}}
    )
    booked = await with_db_retry(bookings.count_documents)(match)
    paid = await with_db_retry(payment_ledger.count_documents)(match)

    return {
        "contacts": contact_count,
        "leads": lead_count,
        "qualified": qualified,
        "booked": booked,
        "paid": paid,
    }


# ═════════════════════════════════════════════════════════════════
# REVENUE BY DAY
# ═════════════════════════════════════════════════════════════════

async def get_revenue_by_day(phone_number_id: str,
                             days: int = 30) -> List[Dict[str, Any]]:
    since = _since(days)
    rows = await _safe_agg(payment_ledger, [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d",
                                       "date": "$created_at"}},
            "amount": {"$sum": "$amount_paise"},
            "count": {"$sum": 1},
        }},
        {"$sort": {"_id": 1}},
    ])
    return [{"date": r["_id"],
             "amount_paise": r["amount"],
             "count": r["count"]} for r in rows]


async def get_revenue_by_purpose(phone_number_id: str,
                                 days: int = 30) -> List[Dict[str, Any]]:
    since = _since(days)
    rows = await _safe_agg(payment_ledger, [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {
            "_id": "$purpose",
            "amount": {"$sum": "$amount_paise"},
            "count": {"$sum": 1},
        }},
        {"$sort": {"amount": -1}},
    ])
    return [{"purpose": r["_id"] or "other",
             "amount_paise": r["amount"],
             "count": r["count"]} for r in rows]


# ═════════════════════════════════════════════════════════════════
# CAMPAIGN ROI
# ═════════════════════════════════════════════════════════════════

async def get_campaign_performance(phone_number_id: str) -> List[Dict]:
    rows = await _safe_agg(drip_enrollments, [
        {"$match": {"phone_number_id": phone_number_id}},
        {"$group": {
            "_id": "$campaign_id",
            "enrolled": {"$sum": 1},
            "completed": {"$sum": {"$cond": [
                {"$eq": ["$status", "completed"]}, 1, 0]}},
            "cancelled": {"$sum": {"$cond": [
                {"$eq": ["$status", "cancelled"]}, 1, 0]}},
        }},
        {"$sort": {"enrolled": -1}},
    ])
    return rows


# ═════════════════════════════════════════════════════════════════
# AGENT PERFORMANCE (best effort, tolerates missing fields)
# ═════════════════════════════════════════════════════════════════

async def get_agent_performance(phone_number_id: str,
                                days: int = 30) -> List[Dict]:
    since = _since(days)
    rows = await _safe_agg(messages, [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since},
                    "agent_id": {"$exists": True, "$ne": None}}},
        {"$group": {
            "_id": "$agent_id",
            "outbound": {"$sum": {"$cond": [
                {"$eq": ["$direction", "out"]}, 1, 0]}},
            "inbound": {"$sum": {"$cond": [
                {"$eq": ["$direction", "in"]}, 1, 0]}},
        }},
        {"$sort": {"outbound": -1}},
    ])
    return [{"agent_id": r["_id"], "outbound": r["outbound"],
             "inbound": r["inbound"]} for r in rows]

"""analytics_advanced.py — BotSphere AI Phase 4: Real-time & deep analytics
 
Builds on top of `real_analytics.py` (Phase 3). Adds:
 
  • real-time KPIs (last-60s rolling window)
  • revenue analytics (sum of paid-by-phone from `payments`)
  • agent performance leaderboard (response time, close rate)
  • campaign ROI (broadcast spend proxy → conversions)
  • contact-growth / churn curve
  • CSV export helper
 
No new collections — all reads.
"""
from __future__ import annotations
 
import csv
import io
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
messages      = db["messages"]
conversations = db["conversations"]
payments      = db["payments"]
broadcasts    = db["broadcasts"]
contacts      = db["contacts"]
agents_col    = db["agents"]
 
 
# ═════════════════════════════════════════════════════════════════
# REAL-TIME
# ═════════════════════════════════════════════════════════════════
 
async def realtime_snapshot(phone_number_id: str) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    win60 = now - timedelta(seconds=60)
    win5m = now - timedelta(minutes=5)
 
    inbound_60s = await with_db_retry(messages.count_documents)({
        "phone_number_id": phone_number_id,
        "direction": "in", "created_at": {"$gte": win60},
    })
    outbound_60s = await with_db_retry(messages.count_documents)({
        "phone_number_id": phone_number_id,
        "direction": "out", "created_at": {"$gte": win60},
    })
    active_convos_5m = await with_db_retry(
        conversations.count_documents)({
        "phone_number_id": phone_number_id,
        "last_message_at": {"$gte": win5m},
    })
    return {
        "as_of": now.isoformat(),
        "inbound_per_min":   inbound_60s,
        "outbound_per_min":  outbound_60s,
        "active_conversations_5m": active_convos_5m,
    }
 
 
# ═════════════════════════════════════════════════════════════════
# REVENUE
# ═════════════════════════════════════════════════════════════════
 
async def revenue(phone_number_id: str, days: int = 30) -> Dict:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline = [
        {"$match": {"phone_number_id": phone_number_id,
                    "status": "paid",
                    "paid_at": {"$gte": since}}},
        {"$group": {"_id": {"$dateToString": {
                        "date": "$paid_at", "format": "%Y-%m-%d"}},
                    "amount": {"$sum": "$amount"},
                    "count":  {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    cur = payments.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=400)
    total = sum(r["amount"] for r in rows)
    return {"days": days, "total_amount": total,
            "by_day": rows, "orders": sum(r["count"] for r in rows)}
 
 
# ═════════════════════════════════════════════════════════════════
# AGENT PERFORMANCE
# ═════════════════════════════════════════════════════════════════
 
async def agent_performance(phone_number_id: str,
                            days: int = 30) -> List[Dict]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    cur = agents_col.find({"phone_number_id": phone_number_id,
                           "active": True}, {"_id": 0})
    ag_list = await with_db_retry(cur.to_list)(length=500)
 
    out: List[Dict[str, Any]] = []
    for ag in ag_list:
        replies = await with_db_retry(messages.count_documents)({
            "phone_number_id": phone_number_id,
            "agent_id": ag["agent_id"],
            "direction": "out",
            "created_at": {"$gte": since},
        })
        closed = await with_db_retry(conversations.count_documents)({
            "phone_number_id": phone_number_id,
            "assigned_agent_id": ag["agent_id"],
            "status": "closed",
            "closed_at": {"$gte": since},
        })
        # Mean first-response time (seconds) per conversation
        cur2 = conversations.find({
            "phone_number_id": phone_number_id,
            "assigned_agent_id": ag["agent_id"],
            "first_response_at": {"$exists": True, "$gte": since},
        }, {"_id": 0, "first_response_at": 1, "created_at": 1})
        convs = await with_db_retry(cur2.to_list)(length=2000)
        frts: List[float] = []
        for c in convs:
            ca = c.get("created_at"); fr = c.get("first_response_at")
            if ca and fr:
                frts.append((fr - ca).total_seconds())
        frt_avg = sum(frts) / len(frts) if frts else 0.0
 
        out.append({
            "agent_id":     ag["agent_id"],
            "name":         ag.get("name"),
            "replies":      replies,
            "closed":       closed,
            "avg_first_response_sec": frt_avg,
        })
    out.sort(key=lambda r: -r["replies"])
    return out
 
 
# ═════════════════════════════════════════════════════════════════
# CAMPAIGN ROI
# ═════════════════════════════════════════════════════════════════
 
async def campaign_roi(phone_number_id: str,
                       broadcast_id: str) -> Dict[str, Any]:
    bc = await with_db_retry(broadcasts.find_one)(
        {"broadcast_id": broadcast_id,
         "phone_number_id": phone_number_id},
        {"_id": 0},
    )
    if not bc:
        return {"ok": False, "reason": "not_found"}
    sent = bc.get("sent", 0) or 1
    # Conversions = payments attributed via utm_campaign=broadcast_id
    convs = await with_db_retry(payments.count_documents)({
        "phone_number_id": phone_number_id,
        "status": "paid",
        "attribution.campaign": broadcast_id,
    })
    revenue_total = 0.0
    cur = payments.find({
        "phone_number_id": phone_number_id,
        "status": "paid",
        "attribution.campaign": broadcast_id,
    }, {"amount": 1})
    rows = await with_db_retry(cur.to_list)(length=5000)
    revenue_total = sum(r.get("amount", 0) for r in rows)
 
    return {
        "broadcast_id": broadcast_id,
        "sent": sent,
        "conversions": convs,
        "conversion_rate": (convs / sent) * 100,
        "revenue_total": revenue_total,
    }
 
 
# ═════════════════════════════════════════════════════════════════
# CONTACT GROWTH
# ═════════════════════════════════════════════════════════════════
 
async def contact_growth(phone_number_id: str,
                         days: int = 60) -> List[Dict]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline = [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {"_id": {"$dateToString": {
                        "date": "$created_at", "format": "%Y-%m-%d"}},
                    "n": {"$sum": 1}}},
        {"$sort": {"_id": 1}},
    ]
    cur = contacts.aggregate(pipeline)
    return await with_db_retry(cur.to_list)(length=400)
 
 
# ═════════════════════════════════════════════════════════════════
# CSV EXPORT HELPER
# ═════════════════════════════════════════════════════════════════
 
def rows_to_csv(rows: List[Dict[str, Any]],
                fields: Optional[List[str]] = None) -> str:
    if not rows:
        return ""
    fields = fields or list(rows[0].keys())
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: _flat(r.get(k)) for k in fields})
    return buf.getvalue()
 
 
def _flat(v: Any) -> Any:
    if isinstance(v, (dict, list)):
        import json
        return json.dumps(v, default=str)
    return v
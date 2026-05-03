"""ab_broadcast.py — BotSphere AI Phase 4: A/B test broadcasts
 
Splits a broadcast audience into two (or more) variants, sends each
variant its own copy, then measures the per-variant reply, click, and
conversion rates so the business owner can pick a winner.
 
Collections:
  ab_broadcasts    {ab_id, phone_number_id, name, variants: [{key,
                    body, share}], status, started_at, finished_at}
  ab_assignments   {ab_id, user_phone, variant, assigned_at}
  ab_outcomes      {ab_id, user_phone, variant, event, created_at}
"""
from __future__ import annotations
 
import hashlib
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
ab_col        = db["ab_broadcasts"]
assign_col    = db["ab_assignments"]
outcomes_col  = db["ab_outcomes"]
 
 
async def create_ab(phone_number_id: str,
                    name: str,
                    variants: List[Dict[str, Any]]) -> Dict:
    """variants = [{key: 'A', body: '...', share: 50}, ...]
    Shares must sum to 100."""
    total_share = sum(int(v.get("share", 0)) for v in variants)
    if total_share != 100 or len(variants) < 2:
        return {"ok": False, "reason": "bad_variants"}
    ab_id = str(uuid.uuid4())
    await with_db_retry(ab_col.insert_one)({
        "ab_id": ab_id,
        "phone_number_id": phone_number_id,
        "name": name,
        "variants": variants,
        "status": "draft",
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "ab_id": ab_id}
 
 
def _bucket(ab_id: str, phone: str,
            variants: List[Dict[str, Any]]) -> str:
    key = f"{ab_id}:{phone}".encode()
    h = int(hashlib.sha256(key).hexdigest()[:8], 16) % 100
    acc = 0
    for v in variants:
        acc += int(v.get("share", 0))
        if h < acc:
            return v["key"]
    return variants[-1]["key"]
 
 
async def assign(ab_id: str, user_phone: str) -> Dict:
    ab = await with_db_retry(ab_col.find_one)({"ab_id": ab_id})
    if not ab:
        return {"ok": False, "reason": "not_found"}
    existing = await with_db_retry(assign_col.find_one)(
        {"ab_id": ab_id, "user_phone": user_phone}
    )
    if existing:
        return {"ok": True, "variant": existing["variant"],
                "existed": True}
    variant = _bucket(ab_id, user_phone, ab["variants"])
    await with_db_retry(assign_col.insert_one)({
        "ab_id": ab_id,
        "user_phone": user_phone,
        "variant": variant,
        "assigned_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "variant": variant, "existed": False}
 
 
async def record_outcome(ab_id: str, user_phone: str,
                         event: str) -> Dict:
    """event ∈ {'sent', 'delivered', 'read', 'reply',
              'click', 'conversion'}"""
    row = await with_db_retry(assign_col.find_one)(
        {"ab_id": ab_id, "user_phone": user_phone}
    )
    if not row:
        return {"ok": False, "reason": "not_assigned"}
    await with_db_retry(outcomes_col.insert_one)({
        "ab_id": ab_id,
        "user_phone": user_phone,
        "variant": row["variant"],
        "event": event,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True}
 
 
async def results(ab_id: str) -> Dict[str, Any]:
    ab = await with_db_retry(ab_col.find_one)({"ab_id": ab_id},
                                              {"_id": 0})
    if not ab:
        return {"ok": False, "reason": "not_found"}
    pipeline = [
        {"$match": {"ab_id": ab_id}},
        {"$group": {
            "_id": {"variant": "$variant", "event": "$event"},
            "unique_users": {"$addToSet": "$user_phone"},
        }},
    ]
    cur = outcomes_col.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=500)
 
    sent_totals: Dict[str, int] = {}
    for v in ab["variants"]:
        n = await with_db_retry(assign_col.count_documents)(
            {"ab_id": ab_id, "variant": v["key"]}
        )
        sent_totals[v["key"]] = n
 
    stats: Dict[str, Dict[str, Any]] = {
        v["key"]: {"assigned": sent_totals.get(v["key"], 0)}
        for v in ab["variants"]
    }
    for r in rows:
        k = r["_id"]["variant"]
        e = r["_id"]["event"]
        stats.setdefault(k, {})[e] = len(r["unique_users"])
 
    for k, s in stats.items():
        assigned = s.get("assigned", 0) or 1
        s["reply_rate"]      = (s.get("reply", 0)      / assigned) * 100
        s["click_rate"]      = (s.get("click", 0)      / assigned) * 100
        s["conversion_rate"] = (s.get("conversion", 0) / assigned) * 100
 
    return {"ok": True, "ab_id": ab_id, "name": ab.get("name"),
            "variants": stats}
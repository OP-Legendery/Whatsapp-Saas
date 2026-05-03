"""flow_analytics.py — BotSphere AI Phase 4: Flow Completion & Drop-off
 
Tracks every node visit per flow, so the dashboard can show:
  • completion rate per flow
  • drop-off rate per node (where users abandon)
  • A/B test results per node
 
Collection:
  flow_events  {event_id, flow_id, node_id, phone_number_id,
                user_phone, event_type, variant?, created_at}
event_type ∈ {"entered", "advanced", "completed", "abandoned",
              "variant_shown", "variant_converted"}
"""
from __future__ import annotations
 
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
events_col = db["flow_events"]
 
 
async def record_event(flow_id: str,
                       node_id: str,
                       phone_number_id: str,
                       user_phone: str,
                       event_type: str,
                       variant: Optional[str] = None) -> None:
    await with_db_retry(events_col.insert_one)({
        "event_id": str(uuid.uuid4()),
        "flow_id": flow_id,
        "node_id": node_id,
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "event_type": event_type,
        "variant": variant,
        "created_at": datetime.now(timezone.utc),
    })
 
 
async def flow_summary(flow_id: str,
                       days: int = 30) -> Dict[str, Any]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"flow_id": flow_id,
                     "created_at": {"$gte": since}}},
        {"$group": {
            "_id": {"node": "$node_id", "event": "$event_type"},
            "n": {"$sum": 1},
            "unique": {"$addToSet": "$user_phone"},
        }},
    ]
    cur = events_col.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=5000)
 
    by_node: Dict[str, Dict[str, int]] = {}
    for r in rows:
        n = r["_id"]["node"]
        e = r["_id"]["event"]
        by_node.setdefault(n, {})[e] = r["n"]
        by_node[n][f"{e}_unique"] = len(r["unique"])
 
    nodes = [{"node_id": n, **counts} for n, counts in by_node.items()]
 
    entered = sum(v.get("entered_unique", 0) for v in by_node.values())
    completed = sum(v.get("completed_unique", 0)
                    for v in by_node.values())
    abandoned = sum(v.get("abandoned_unique", 0)
                    for v in by_node.values())
 
    return {
        "flow_id": flow_id,
        "days": days,
        "nodes": nodes,
        "totals": {
            "entered_users": entered,
            "completed_users": completed,
            "abandoned_users": abandoned,
            "completion_rate": (completed / entered * 100)
                                if entered else 0.0,
        },
    }
 
 
async def ab_results(flow_id: str, node_id: str,
                     days: int = 30) -> Dict[str, Any]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"flow_id": flow_id, "node_id": node_id,
                     "variant": {"$exists": True, "$ne": None},
                     "created_at": {"$gte": since}}},
        {"$group": {
            "_id": {"variant": "$variant", "event": "$event_type"},
            "unique": {"$addToSet": "$user_phone"},
        }},
    ]
    cur = events_col.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=500)
    by_variant: Dict[str, Dict[str, int]] = {}
    for r in rows:
        v = r["_id"]["variant"]
        e = r["_id"]["event"]
        by_variant.setdefault(v, {})[e] = len(r["unique"])
 
    out = []
    for v, counts in by_variant.items():
        shown = counts.get("variant_shown", 0)
        conv  = counts.get("variant_converted", 0)
        out.append({
            "variant": v,
            "shown": shown,
            "converted": conv,
            "rate": (conv / shown * 100) if shown else 0.0,
        })
 
    return {"flow_id": flow_id, "node_id": node_id,
            "days": days, "variants": out}
"""retry_queue.py — BotSphere AI Phase 4: Failed message retry
 
Works alongside `meta_compliance.outbound_queue`. When a send attempt
fails, the outbound_queue item is re-scheduled with exponential
backoff instead of being dropped. Also surfaces a "failed messages"
list for the dashboard so operators can diagnose or manually retry.
 
Back-off schedule (seconds): 30, 120, 600, 3600, 14400  (max 5 attempts)
 
Collections used:
  outbound_queue   (from meta_compliance)
  retry_audit      {attempt_id, message_id, attempt, ok, error,
                    created_at}
"""
from __future__ import annotations
 
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
outbound_queue = db["outbound_queue"]
retry_audit    = db["retry_audit"]
 
BACKOFF_SEC = [30, 120, 600, 3600, 14400]
MAX_ATTEMPTS = len(BACKOFF_SEC)
 
 
async def record_attempt(message_id: str,
                         attempt: int,
                         ok: bool,
                         error: str = "") -> None:
    await with_db_retry(retry_audit.insert_one)({
        "attempt_id": str(uuid.uuid4()),
        "message_id": message_id,
        "attempt": attempt,
        "ok": ok,
        "error": error[:500],
        "created_at": datetime.now(timezone.utc),
    })
 
 
async def schedule_retry(message_id: str, error: str = "") -> Dict:
    """Increment attempt counter; if we've passed MAX_ATTEMPTS, mark
    the queue item `failed`. Otherwise push `run_after` into the
    future according to the backoff table."""
    doc = await with_db_retry(outbound_queue.find_one)(
        {"message_id": message_id}
    )
    if not doc:
        return {"ok": False, "reason": "not_found"}
    attempt = int(doc.get("attempt", 0)) + 1
    if attempt > MAX_ATTEMPTS:
        await with_db_retry(outbound_queue.update_one)(
            {"_id": doc["_id"]},
            {"$set": {"status": "failed",
                      "failed_at": datetime.now(timezone.utc),
                      "last_error": error[:500]}},
        )
        await record_attempt(message_id, attempt, False, error)
        return {"ok": False, "reason": "max_attempts", "attempt": attempt}
 
    delay = BACKOFF_SEC[min(attempt - 1, MAX_ATTEMPTS - 1)]
    await with_db_retry(outbound_queue.update_one)(
        {"_id": doc["_id"]},
        {"$set": {
            "status": "queued",
            "run_after": datetime.now(timezone.utc) +
                         timedelta(seconds=delay),
            "attempt": attempt,
            "last_error": error[:500],
        }},
    )
    await record_attempt(message_id, attempt, False, error)
    return {"ok": True, "attempt": attempt, "next_delay_sec": delay}
 
 
async def mark_sent(message_id: str) -> Dict:
    await with_db_retry(outbound_queue.update_one)(
        {"message_id": message_id},
        {"$set": {"status": "sent",
                  "sent_at": datetime.now(timezone.utc)}},
    )
    await record_attempt(message_id, 0, True, "")
    return {"ok": True}
 
 
async def list_failed(phone_number_id: str, limit: int = 100) -> List[Dict]:
    cur = outbound_queue.find(
        {"phone_number_id": phone_number_id, "status": "failed"},
        {"_id": 0},
    ).sort("failed_at", -1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
 
 
async def manual_retry(message_id: str) -> Dict:
    """Reset a failed or dead message back to queued for immediate
    send. Does NOT reset the attempt counter — use with caution."""
    doc = await with_db_retry(outbound_queue.find_one)(
        {"message_id": message_id}
    )
    if not doc:
        return {"ok": False, "reason": "not_found"}
    await with_db_retry(outbound_queue.update_one)(
        {"_id": doc["_id"]},
        {"$set": {"status": "queued",
                  "run_after": datetime.now(timezone.utc)}},
    )
    return {"ok": True}
 
 
async def delivery_summary(phone_number_id: str,
                           days: int = 7) -> Dict[str, Any]:
    """High-level counts for the delivery dashboard."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    pipeline = [
        {"$match": {"phone_number_id": phone_number_id,
                    "created_at": {"$gte": since}}},
        {"$group": {"_id": "$status", "n": {"$sum": 1}}},
    ]
    cur = outbound_queue.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=100)
    counts = {r["_id"]: r["n"] for r in rows}
    total = sum(counts.values()) or 1
    return {
        "days": days,
        "total": total,
        "counts": counts,
        "rates": {
            "sent_pct":      counts.get("sent", 0)    / total * 100,
            "queued_pct":    counts.get("queued", 0)  / total * 100,
            "failed_pct":    counts.get("failed", 0)  / total * 100,
        },
    }
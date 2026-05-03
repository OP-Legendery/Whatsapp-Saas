"""meta_compliance.py — BotSphere AI Phase 3: WhatsApp & Meta Compliance

Implements the five Tier-1 blockers that Meta requires before a WABA
(WhatsApp Business Account) can safely send any outbound marketing or
utility messages at scale:

  1. Template submission + approval tracker
     Creates a local mirror of Meta's template registry so we never
     try to send an un-approved template. Submits new templates to
     Meta's Graph API, polls status, and enforces "approved-only"
     before send.

  2. Opt-in / consent ledger
     Stores per-contact consent records (source, channel, timestamp,
     IP, raw proof). Provides is_opted_in() checks used before any
     outbound broadcast / drip / retarget send.

  3. Webhook challenge verification
     Handles the `hub.mode=subscribe` GET challenge from Meta. Without
     this your webhook never activates and no messages arrive.

  4. Message rate limiter (token bucket)
     Tier-aware per-second limiter (80/s default, configurable per
     WABA). Uses a single Mongo document as the bucket state so it
     is safe across workers.

  5. Message queue
     Persistent queue of outbound sends with exponential retry. The
     scheduler tick drains the queue respecting the rate limiter.

Collections:
  meta_templates            — mirror of Meta template library
  opt_in_log                — consent ledger
  rate_limit_buckets        — per-WABA token bucket state
  outbound_queue            — queued outbound messages
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from models import db
from utils import with_db_retry, _send_whatsapp

logger = logging.getLogger(__name__)

meta_templates     = db["meta_templates"]
opt_in_log         = db["opt_in_log"]
rate_buckets       = db["rate_limit_buckets"]
outbound_queue     = db["outbound_queue"]

META_GRAPH_BASE    = os.getenv("META_GRAPH_BASE", "https://graph.facebook.com/v20.0")
WEBHOOK_VERIFY_TOKEN = os.getenv("META_WEBHOOK_VERIFY_TOKEN", "")
META_APP_SECRET    = os.getenv("META_APP_SECRET", "")

DEFAULT_TIER_RATE  = {
    "tier_250":     10,    # 10 msgs/sec
    "tier_1k":      20,
    "tier_10k":     40,
    "tier_100k":    80,    # Meta default
    "unlimited":    250,
}


# ═════════════════════════════════════════════════════════════════
# 1. TEMPLATE SUBMISSION + APPROVAL TRACKER
# ═════════════════════════════════════════════════════════════════

async def submit_template_to_meta(
    waba_id: str,
    access_token: str,
    template_name: str,
    language: str,
    category: str,                 # MARKETING | UTILITY | AUTHENTICATION
    components: List[Dict],        # Meta component spec
    phone_number_id: str,
) -> Dict[str, Any]:
    """Submit a message template to Meta for approval and mirror locally."""
    local_id = str(uuid.uuid4())

    payload = {
        "name": template_name.lower().replace(" ", "_"),
        "language": language,
        "category": category.upper(),
        "components": components,
    }
    headers = {"Authorization": f"Bearer {access_token}"}
    url = f"{META_GRAPH_BASE}/{waba_id}/message_templates"

    meta_id: Optional[str] = None
    status = "PENDING"
    reject_reason: Optional[str] = None
    raw_resp: Dict[str, Any] = {}

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(url, json=payload, headers=headers)
            raw_resp = r.json() if r.content else {}
            if r.status_code == 200:
                meta_id = raw_resp.get("id")
                status = raw_resp.get("status", "PENDING")
            else:
                status = "ERROR"
                reject_reason = raw_resp.get("error", {}).get("message", r.text)
    except Exception as e:
        status = "ERROR"
        reject_reason = str(e)
        logger.exception("Meta template submit failed")

    doc = {
        "local_id": local_id,
        "phone_number_id": phone_number_id,
        "waba_id": waba_id,
        "meta_template_id": meta_id,
        "name": payload["name"],
        "language": language,
        "category": payload["category"],
        "components": components,
        "status": status,
        "reject_reason": reject_reason,
        "submitted_at": datetime.now(timezone.utc),
        "last_synced_at": datetime.now(timezone.utc),
        "raw_response": raw_resp,
    }
    await with_db_retry(meta_templates.insert_one)(doc)
    return {"ok": status != "ERROR", "local_id": local_id,
            "status": status, "reject_reason": reject_reason}


async def sync_template_status(
    waba_id: str,
    access_token: str,
) -> Dict[str, int]:
    """Poll Meta for the current status of every locally mirrored template."""
    cursor = meta_templates.find({"waba_id": waba_id})
    tpls = await with_db_retry(cursor.to_list)(length=1000)

    updated = 0
    approved = 0
    rejected = 0
    headers = {"Authorization": f"Bearer {access_token}"}

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.get(
                f"{META_GRAPH_BASE}/{waba_id}/message_templates",
                headers=headers,
                params={"limit": 200},
            )
            data = r.json().get("data", []) if r.status_code == 200 else []
    except Exception:
        logger.exception("Meta template sync failed")
        data = []

    remote_by_name: Dict[Tuple[str, str], Dict] = {
        (t["name"], t.get("language", "")): t for t in data
    }

    for t in tpls:
        key = (t["name"], t["language"])
        remote = remote_by_name.get(key)
        if not remote:
            continue
        new_status = remote.get("status", t["status"])
        if new_status != t["status"]:
            updated += 1
        if new_status == "APPROVED":
            approved += 1
        elif new_status == "REJECTED":
            rejected += 1
        await with_db_retry(meta_templates.update_one)(
            {"local_id": t["local_id"]},
            {"$set": {
                "status": new_status,
                "meta_template_id": remote.get("id"),
                "reject_reason": remote.get("rejected_reason"),
                "last_synced_at": datetime.now(timezone.utc),
            }},
        )

    return {"updated": updated, "approved": approved, "rejected": rejected,
            "total": len(tpls)}


async def list_templates(phone_number_id: str,
                         status_filter: Optional[str] = None) -> List[Dict]:
    q: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if status_filter:
        q["status"] = status_filter.upper()
    cursor = meta_templates.find(q, {"_id": 0}).sort("submitted_at", -1)
    return await with_db_retry(cursor.to_list)(length=500)


async def get_template(local_id: str) -> Optional[Dict]:
    return await with_db_retry(meta_templates.find_one)(
        {"local_id": local_id}, {"_id": 0}
    )


async def require_approved_template(template_name: str,
                                    phone_number_id: str,
                                    language: str = "en_US") -> Tuple[bool, str]:
    """Guard: called before any outbound template send."""
    doc = await with_db_retry(meta_templates.find_one)({
        "phone_number_id": phone_number_id,
        "name": template_name.lower().replace(" ", "_"),
        "language": language,
    })
    if not doc:
        return False, "template_not_submitted"
    if doc["status"] != "APPROVED":
        return False, f"template_status_{doc['status'].lower()}"
    return True, "ok"


# ═════════════════════════════════════════════════════════════════
# 2. OPT-IN / CONSENT MANAGEMENT
# ═════════════════════════════════════════════════════════════════

async def record_opt_in(
    phone_number_id: str,
    user_phone: str,
    source: str,                   # "website_form" | "manual" | "qr_code" | "import_csv"
    channel: str = "whatsapp",
    proof: Optional[Dict] = None,  # arbitrary payload: form_id, ip, user_agent, etc
) -> Dict[str, Any]:
    doc = {
        "consent_id": str(uuid.uuid4()),
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "source": source,
        "channel": channel,
        "opted_in": True,
        "proof": proof or {},
        "recorded_at": datetime.now(timezone.utc),
    }
    await with_db_retry(opt_in_log.insert_one)(doc)
    return {"ok": True, "consent_id": doc["consent_id"]}


async def record_opt_out(
    phone_number_id: str,
    user_phone: str,
    reason: str = "user_request",
) -> Dict[str, Any]:
    doc = {
        "consent_id": str(uuid.uuid4()),
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "source": reason,
        "channel": "whatsapp",
        "opted_in": False,
        "proof": {"reason": reason},
        "recorded_at": datetime.now(timezone.utc),
    }
    await with_db_retry(opt_in_log.insert_one)(doc)
    return {"ok": True, "consent_id": doc["consent_id"]}


async def is_opted_in(phone_number_id: str, user_phone: str) -> bool:
    """Most recent record wins. No record = not opted in."""
    cursor = opt_in_log.find(
        {"phone_number_id": phone_number_id, "user_phone": user_phone},
    ).sort("recorded_at", -1).limit(1)
    docs = await with_db_retry(cursor.to_list)(length=1)
    if not docs:
        return False
    return bool(docs[0].get("opted_in"))


async def get_consent_history(phone_number_id: str,
                              user_phone: str) -> List[Dict]:
    cursor = opt_in_log.find(
        {"phone_number_id": phone_number_id, "user_phone": user_phone},
        {"_id": 0},
    ).sort("recorded_at", -1)
    return await with_db_retry(cursor.to_list)(length=100)


# ═════════════════════════════════════════════════════════════════
# 3. WEBHOOK CHALLENGE VERIFICATION
# ═════════════════════════════════════════════════════════════════

def verify_webhook_challenge(mode: str,
                             token: str,
                             challenge: str) -> Optional[str]:
    """Return the challenge string if valid, else None.

    FastAPI route wires this as:
        @app.get("/webhook/meta")
        def verify(hub_mode: str = Query(alias="hub.mode"), ...):
            result = verify_webhook_challenge(hub_mode, hub_verify_token, hub_challenge)
            return PlainTextResponse(result) if result else Response(status_code=403)
    """
    expected = WEBHOOK_VERIFY_TOKEN or os.getenv("META_WEBHOOK_VERIFY_TOKEN", "")
    if mode == "subscribe" and token and expected and token == expected:
        return challenge
    return None


def verify_webhook_signature(raw_body: bytes, header_signature: str) -> bool:
    """Verify X-Hub-Signature-256 on incoming webhook POSTs."""
    if not META_APP_SECRET or not header_signature:
        return False
    expected = "sha256=" + hmac.new(
        META_APP_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, header_signature)


# ═════════════════════════════════════════════════════════════════
# 4. RATE LIMITER (TOKEN BUCKET, Mongo-backed)
# ═════════════════════════════════════════════════════════════════

async def _get_or_create_bucket(phone_number_id: str,
                                capacity: int) -> Dict[str, Any]:
    now = time.time()
    doc = await with_db_retry(rate_buckets.find_one)(
        {"phone_number_id": phone_number_id}
    )
    if doc:
        return doc
    new_doc = {
        "phone_number_id": phone_number_id,
        "capacity": capacity,
        "refill_per_sec": capacity,
        "tokens": float(capacity),
        "last_refill_ts": now,
    }
    await with_db_retry(rate_buckets.insert_one)(new_doc)
    return new_doc


async def try_acquire_token(phone_number_id: str,
                            tier: str = "tier_100k") -> bool:
    """Atomic token-bucket acquire. Returns True if a token was granted."""
    capacity = DEFAULT_TIER_RATE.get(tier, 80)
    now = time.time()

    bucket = await _get_or_create_bucket(phone_number_id, capacity)
    elapsed = max(0.0, now - bucket["last_refill_ts"])
    new_tokens = min(
        float(bucket["capacity"]),
        float(bucket["tokens"]) + elapsed * float(bucket["refill_per_sec"]),
    )

    if new_tokens < 1.0:
        # refill but don't grant
        await with_db_retry(rate_buckets.update_one)(
            {"phone_number_id": phone_number_id},
            {"$set": {"tokens": new_tokens, "last_refill_ts": now}},
        )
        return False

    # grant one token
    res = await with_db_retry(rate_buckets.update_one)(
        {"phone_number_id": phone_number_id,
         "last_refill_ts": bucket["last_refill_ts"]},  # optimistic lock
        {"$set": {"tokens": new_tokens - 1.0, "last_refill_ts": now}},
    )
    if res.modified_count == 0:
        # another worker beat us — fall through and retry once
        return await try_acquire_token(phone_number_id, tier)
    return True


async def set_rate_tier(phone_number_id: str, tier: str) -> Dict:
    capacity = DEFAULT_TIER_RATE.get(tier)
    if not capacity:
        return {"ok": False, "reason": "unknown_tier"}
    await with_db_retry(rate_buckets.update_one)(
        {"phone_number_id": phone_number_id},
        {"$set": {"capacity": capacity, "refill_per_sec": capacity}},
        upsert=True,
    )
    return {"ok": True, "capacity": capacity}


# ═════════════════════════════════════════════════════════════════
# 5. OUTBOUND QUEUE
# ═════════════════════════════════════════════════════════════════

async def enqueue_message(
    phone_number_id: str,
    access_token: str,
    to: str,
    message_type: str,         # "text" | "template" | "interactive" | "media"
    payload: Dict[str, Any],
    priority: int = 5,         # 1 (highest) .. 9 (lowest)
    requires_consent: bool = True,
    template_name: Optional[str] = None,
    template_language: str = "en_US",
) -> Dict[str, Any]:
    """Enqueue an outbound message. Enforces opt-in + template approval."""
    if requires_consent and not await is_opted_in(phone_number_id, to):
        return {"ok": False, "reason": "not_opted_in"}

    if message_type == "template" and template_name:
        ok, reason = await require_approved_template(
            template_name, phone_number_id, template_language
        )
        if not ok:
            return {"ok": False, "reason": reason}

    msg_id = str(uuid.uuid4())
    doc = {
        "msg_id": msg_id,
        "phone_number_id": phone_number_id,
        "access_token": access_token,
        "to": to,
        "message_type": message_type,
        "payload": payload,
        "priority": priority,
        "status": "queued",
        "attempts": 0,
        "last_error": None,
        "enqueued_at": datetime.now(timezone.utc),
        "available_at": datetime.now(timezone.utc),
    }
    await with_db_retry(outbound_queue.insert_one)(doc)
    return {"ok": True, "msg_id": msg_id}


async def drain_queue(max_messages: int = 200,
                      tier: str = "tier_100k") -> Dict[str, int]:
    """APScheduler tick — called every ~10s. Drains respecting rate buckets."""
    now = datetime.now(timezone.utc)
    cursor = outbound_queue.find({
        "status": "queued",
        "available_at": {"$lte": now},
    }).sort([("priority", 1), ("enqueued_at", 1)])
    batch = await with_db_retry(cursor.to_list)(length=max_messages)

    sent = failed = skipped = 0
    for m in batch:
        granted = await try_acquire_token(m["phone_number_id"], tier)
        if not granted:
            skipped += 1
            continue
        try:
            await _send_whatsapp(
                phone_number_id=m["phone_number_id"],
                access_token=m["access_token"],
                to=m["to"],
                message_type=m["message_type"],
                payload=m["payload"],
            )
            await with_db_retry(outbound_queue.update_one)(
                {"msg_id": m["msg_id"]},
                {"$set": {
                    "status": "sent",
                    "sent_at": datetime.now(timezone.utc),
                }},
            )
            sent += 1
        except Exception as e:
            attempts = int(m.get("attempts", 0)) + 1
            backoff = min(60 * (2 ** attempts), 3600)  # cap 1h
            new_status = "queued" if attempts < 5 else "failed"
            await with_db_retry(outbound_queue.update_one)(
                {"msg_id": m["msg_id"]},
                {"$set": {
                    "attempts": attempts,
                    "last_error": str(e)[:500],
                    "status": new_status,
                    "available_at": datetime.now(timezone.utc) +
                                    timedelta(seconds=backoff),
                }},
            )
            failed += 1

    return {"sent": sent, "failed": failed, "skipped_rate": skipped,
            "batch": len(batch)}


async def get_queue_stats(phone_number_id: str) -> Dict[str, int]:
    pipeline = [
        {"$match": {"phone_number_id": phone_number_id}},
        {"$group": {"_id": "$status", "n": {"$sum": 1}}},
    ]
    cur = outbound_queue.aggregate(pipeline)
    rows = await with_db_retry(cur.to_list)(length=20)
    out: Dict[str, int] = {"queued": 0, "sent": 0, "failed": 0}
    for r in rows:
        out[r["_id"]] = r["n"]
    return out

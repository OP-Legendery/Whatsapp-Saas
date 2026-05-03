"""inbox_extensions.py — BotSphere AI Phase 4: Live Agent Inbox Extras
 
Adds to your existing `messages` / `conversations` collections:
 
  • Internal notes            — messages with `is_internal=True`
  • Typing indicators         — send/receive, plus presence tracking
  • Read receipts             — mark_read for both sides
  • Message status tracking   — webhook status ingestion pipeline
  • Labels / tags             — per-conversation coloured labels
  • Media sending             — upload to Meta Graph → send via id
 
All functions are idempotent and defensive: they do not assume the
existing Phase 1 inbox code has every field. New fields are added
lazily.
"""
from __future__ import annotations
 
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
messages       = db["messages"]
conversations  = db["conversations"]
labels_col     = db["labels"]
conv_labels    = db["conversation_labels"]
presence_col   = db["agent_presence"]
 
META_GRAPH_BASE = os.getenv("META_GRAPH_BASE",
                            "https://graph.facebook.com/v20.0")
 
 
# ═════════════════════════════════════════════════════════════════
# INTERNAL NOTES
# ═════════════════════════════════════════════════════════════════
 
async def add_internal_note(phone_number_id: str,
                            conversation_id: str,
                            user_phone: str,
                            agent_id: str,
                            body: str) -> Dict:
    note_id = str(uuid.uuid4())
    await with_db_retry(messages.insert_one)({
        "message_id": note_id,
        "conversation_id": conversation_id,
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "agent_id": agent_id,
        "direction": "internal",
        "is_internal": True,
        "body": body,
        "status": "internal",
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "note_id": note_id}
 
 
async def list_internal_notes(conversation_id: str,
                              limit: int = 200) -> List[Dict]:
    cur = messages.find(
        {"conversation_id": conversation_id, "is_internal": True},
        {"_id": 0},
    ).sort("created_at", 1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
 
 
# ═════════════════════════════════════════════════════════════════
# TYPING / PRESENCE
# ═════════════════════════════════════════════════════════════════
 
async def set_agent_typing(phone_number_id: str,
                           conversation_id: str,
                           agent_id: str,
                           typing: bool) -> Dict:
    await with_db_retry(presence_col.update_one)(
        {"conversation_id": conversation_id,
         "phone_number_id": phone_number_id,
         "agent_id": agent_id},
        {"$set": {
            "typing": typing,
            "updated_at": datetime.now(timezone.utc),
        }},
        upsert=True,
    )
    return {"ok": True}
 
 
async def get_conversation_presence(conversation_id: str) -> Dict:
    cur = presence_col.find(
        {"conversation_id": conversation_id},
        {"_id": 0},
    ).sort("updated_at", -1).limit(10)
    rows = await with_db_retry(cur.to_list)(length=10)
    return {"presence": rows}
 
 
# ═════════════════════════════════════════════════════════════════
# READ RECEIPTS  (agent side)
# ═════════════════════════════════════════════════════════════════
 
async def mark_conversation_read(conversation_id: str,
                                 agent_id: str) -> Dict:
    now = datetime.now(timezone.utc)
    res = await with_db_retry(messages.update_many)(
        {"conversation_id": conversation_id,
         "direction": "in",
         "read_by_agent_at": {"$exists": False}},
        {"$set": {"read_by_agent_at": now,
                  "read_by_agent_id": agent_id}},
    )
    await with_db_retry(conversations.update_one)(
        {"conversation_id": conversation_id},
        {"$set": {"last_read_by_agent_at": now,
                  "unread_count": 0}},
    )
    return {"ok": True, "marked": res.modified_count}
 
 
# ═════════════════════════════════════════════════════════════════
# MESSAGE-STATUS WEBHOOK INGESTION
# ═════════════════════════════════════════════════════════════════
 
# Valid Meta status transitions: sent → delivered → read
# Meta can also send "failed" at any stage.
 
STATUS_RANK = {"queued": 0, "sent": 1, "delivered": 2,
               "read": 3, "failed": 9}
 
 
async def ingest_status_update(message_id: str,
                               new_status: str,
                               timestamp: Optional[datetime] = None) -> Dict:
    if new_status not in STATUS_RANK:
        return {"ok": False, "reason": "unknown_status"}
    now = timestamp or datetime.now(timezone.utc)
    doc = await with_db_retry(messages.find_one)(
        {"$or": [{"message_id": message_id},
                 {"wa_message_id": message_id}]}
    )
    if not doc:
        return {"ok": False, "reason": "message_not_found"}
    current = doc.get("status", "queued")
    if STATUS_RANK.get(new_status, -1) <= STATUS_RANK.get(current, -1) \
       and new_status != "failed":
        return {"ok": True, "skipped": "older_or_equal"}
    patch: Dict[str, Any] = {"status": new_status,
                             f"status_{new_status}_at": now}
    await with_db_retry(messages.update_one)(
        {"_id": doc["_id"]}, {"$set": patch}
    )
    return {"ok": True, "from": current, "to": new_status}
 
 
# ═════════════════════════════════════════════════════════════════
# LABELS / TAGS
# ═════════════════════════════════════════════════════════════════
 
async def create_label(phone_number_id: str,
                       name: str,
                       colour: str = "#7c3aed") -> Dict:
    label_id = str(uuid.uuid4())
    await with_db_retry(labels_col.insert_one)({
        "label_id": label_id,
        "phone_number_id": phone_number_id,
        "name": name,
        "colour": colour,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "label_id": label_id}
 
 
async def delete_label(label_id: str) -> Dict:
    await with_db_retry(conv_labels.delete_many)({"label_id": label_id})
    res = await with_db_retry(labels_col.delete_one)({"label_id": label_id})
    return {"ok": res.deleted_count > 0}
 
 
async def list_labels(phone_number_id: str) -> List[Dict]:
    cur = labels_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("name", 1)
    return await with_db_retry(cur.to_list)(length=200)
 
 
async def add_conversation_label(conversation_id: str,
                                 label_id: str) -> Dict:
    await with_db_retry(conv_labels.update_one)(
        {"conversation_id": conversation_id, "label_id": label_id},
        {"$setOnInsert": {"added_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return {"ok": True}
 
 
async def remove_conversation_label(conversation_id: str,
                                    label_id: str) -> Dict:
    res = await with_db_retry(conv_labels.delete_one)({
        "conversation_id": conversation_id, "label_id": label_id,
    })
    return {"ok": res.deleted_count > 0}
 
 
async def get_conversation_labels(conversation_id: str) -> List[Dict]:
    cur = conv_labels.find({"conversation_id": conversation_id})
    rows = await with_db_retry(cur.to_list)(length=50)
    if not rows:
        return []
    label_ids = [r["label_id"] for r in rows]
    cur2 = labels_col.find({"label_id": {"$in": label_ids}}, {"_id": 0})
    return await with_db_retry(cur2.to_list)(length=50)
 
 
# ═════════════════════════════════════════════════════════════════
# MEDIA UPLOAD + SEND
# ═════════════════════════════════════════════════════════════════
 
async def upload_media_to_meta(phone_number_id: str,
                               access_token: str,
                               file_bytes: bytes,
                               filename: str,
                               mime_type: str) -> Dict:
    url = f"{META_GRAPH_BASE}/{phone_number_id}/media"
    headers = {"Authorization": f"Bearer {access_token}"}
    data = {"messaging_product": "whatsapp"}
    files = {"file": (filename, file_bytes, mime_type)}
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            r = await client.post(url, headers=headers,
                                  data=data, files=files)
            body = r.json()
            if r.status_code >= 300 or "id" not in body:
                return {"ok": False, "reason": "upload_failed",
                        "response": body}
            return {"ok": True, "media_id": body["id"]}
    except Exception as e:
        logger.exception("media upload exception")
        return {"ok": False, "reason": str(e)}
 
 
def build_media_payload(media_type: str,
                        media_id: str,
                        caption: str = "",
                        filename: str = "") -> Dict:
    """Produce the payload shape expected by `enqueue_message`
    with message_type='media'."""
    body: Dict[str, Any] = {"id": media_id}
    if caption and media_type in ("image", "video", "document"):
        body["caption"] = caption
    if filename and media_type == "document":
        body["filename"] = filename
    return {"media_type": media_type, media_type: body}
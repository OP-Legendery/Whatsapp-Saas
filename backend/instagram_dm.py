"""instagram_dm.py — BotSphere AI Phase 4: Instagram DM as a channel
 
Lets the unified inbox also speak Instagram Direct. Uses Meta's
Messenger Platform Graph API (same token, different endpoint).
 
Collections:
  ig_accounts   {ig_id, phone_number_id, page_id, ig_user_id,
                 access_token, active}
  ig_messages   {message_id, ig_id, user_ig_id, direction, body,
                 created_at}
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
acc_col = db["ig_accounts"]
msg_col = db["ig_messages"]
 
META_GRAPH_BASE = os.getenv("META_GRAPH_BASE",
                            "https://graph.facebook.com/v20.0")
 
 
async def link_instagram(phone_number_id: str,
                         page_id: str,
                         ig_user_id: str,
                         access_token: str) -> Dict:
    ig_id = str(uuid.uuid4())
    await with_db_retry(acc_col.insert_one)({
        "ig_id": ig_id,
        "phone_number_id": phone_number_id,
        "page_id": page_id,
        "ig_user_id": ig_user_id,
        "access_token": access_token,
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "ig_id": ig_id}
 
 
async def list_accounts(phone_number_id: str) -> List[Dict]:
    cur = acc_col.find(
        {"phone_number_id": phone_number_id},
        {"_id": 0, "access_token": 0},
    )
    return await with_db_retry(cur.to_list)(length=20)
 
 
async def unlink(ig_id: str) -> Dict:
    res = await with_db_retry(acc_col.update_one)(
        {"ig_id": ig_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
async def send_text(ig_id: str, user_ig_id: str, body: str) -> Dict:
    acc = await with_db_retry(acc_col.find_one)(
        {"ig_id": ig_id, "active": True}
    )
    if not acc:
        return {"ok": False, "reason": "no_account"}
    url = f"{META_GRAPH_BASE}/{acc['page_id']}/messages"
    payload = {
        "messaging_product": "instagram",
        "recipient": {"id": user_ig_id},
        "message": {"text": body[:1000]},
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                url,
                headers={"Authorization":
                         f"Bearer {acc['access_token']}"},
                json=payload,
            )
            ok = r.status_code < 300
            await with_db_retry(msg_col.insert_one)({
                "message_id": str(uuid.uuid4()),
                "ig_id": ig_id,
                "user_ig_id": user_ig_id,
                "direction": "out",
                "body": body,
                "ok": ok,
                "created_at": datetime.now(timezone.utc),
            })
            return {"ok": ok, "status": r.status_code,
                    "body": r.json() if r.text else {}}
    except Exception as e:
        return {"ok": False, "reason": str(e)}
 
 
async def ingest_webhook_messaging(entry_payload: Dict) -> Dict:
    """Pass Meta's `entry[i].messaging` array items here."""
    ingested = 0
    for event in entry_payload.get("messaging", []):
        sender = event.get("sender", {}).get("id")
        recip  = event.get("recipient", {}).get("id")
        msg    = event.get("message", {})
        text   = msg.get("text", "")
        if not sender or not recip:
            continue
        acc = await with_db_retry(acc_col.find_one)(
            {"page_id": recip, "active": True}
        )
        if not acc:
            continue
        await with_db_retry(msg_col.insert_one)({
            "message_id": msg.get("mid") or str(uuid.uuid4()),
            "ig_id": acc["ig_id"],
            "user_ig_id": sender,
            "direction": "in",
            "body": text,
            "created_at": datetime.now(timezone.utc),
        })
        ingested += 1
    return {"ok": True, "ingested": ingested}
"""canned_replies.py — BotSphere AI Phase 4: Saved Replies
 
Per-agent (or team-shared) quick replies. Agents type `/` in the
inbox and pick from the list; the selected reply's body is placed
into the composer with `{{name}}` placeholders resolved against the
contact.
 
Collection:
  canned_replies  {reply_id, phone_number_id, owner_type, owner_id,
                   shortcut, body, created_at, updated_at}
 
owner_type ∈ {"account", "team", "agent"}
"""
from __future__ import annotations
 
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
canned_col = db["canned_replies"]
 
 
async def create_reply(phone_number_id: str,
                       shortcut: str,
                       body: str,
                       owner_type: str = "account",
                       owner_id: str = "",
                       tags: Optional[List[str]] = None) -> Dict:
    if owner_type not in ("account", "team", "agent"):
        return {"ok": False, "reason": "bad_owner_type"}
    shortcut = shortcut.strip().lstrip("/")
    if not shortcut or not body:
        return {"ok": False, "reason": "empty_shortcut_or_body"}
    reply_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    await with_db_retry(canned_col.insert_one)({
        "reply_id": reply_id,
        "phone_number_id": phone_number_id,
        "owner_type": owner_type,
        "owner_id": owner_id,
        "shortcut": shortcut,
        "body": body,
        "tags": tags or [],
        "created_at": now,
        "updated_at": now,
    })
    return {"ok": True, "reply_id": reply_id}
 
 
async def update_reply(reply_id: str, updates: Dict[str, Any]) -> Dict:
    allowed = {"shortcut", "body", "tags"}
    patch = {k: v for k, v in updates.items() if k in allowed}
    if not patch:
        return {"ok": False, "reason": "no_valid_fields"}
    patch["updated_at"] = datetime.now(timezone.utc)
    res = await with_db_retry(canned_col.update_one)(
        {"reply_id": reply_id}, {"$set": patch}
    )
    return {"ok": res.matched_count > 0}
 
 
async def delete_reply(reply_id: str) -> Dict:
    res = await with_db_retry(canned_col.delete_one)({"reply_id": reply_id})
    return {"ok": res.deleted_count > 0}
 
 
async def list_replies(phone_number_id: str,
                       agent_id: Optional[str] = None,
                       team_id: Optional[str] = None,
                       search: Optional[str] = None) -> List[Dict]:
    """Return all replies visible to the agent: account-wide, their
    team's, and their personal ones. Optional fuzzy search on shortcut
    or body."""
    owner_q: List[Dict] = [{"owner_type": "account"}]
    if team_id:
        owner_q.append({"owner_type": "team", "owner_id": team_id})
    if agent_id:
        owner_q.append({"owner_type": "agent", "owner_id": agent_id})
 
    q: Dict[str, Any] = {"phone_number_id": phone_number_id,
                         "$or": owner_q}
    if search:
        rx = {"$regex": re.escape(search), "$options": "i"}
        q["$and"] = [{"$or": [{"shortcut": rx}, {"body": rx}]}]
 
    cur = canned_col.find(q, {"_id": 0}).sort("shortcut", 1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
def render_reply(body: str, variables: Dict[str, Any]) -> str:
    """Replace {{var}} tokens with values from the contact/deal."""
    def sub(m: re.Match) -> str:
        key = m.group(1).strip()
        return str(variables.get(key, m.group(0)))
    return re.sub(r"\{\{\s*([a-zA-Z0-9_\.]+)\s*\}\}", sub, body)
 
 
async def resolve_shortcut(phone_number_id: str,
                           shortcut: str,
                           variables: Dict[str, Any],
                           agent_id: Optional[str] = None,
                           team_id: Optional[str] = None) -> Dict:
    shortcut = shortcut.strip().lstrip("/")
    owner_q: List[Dict] = [{"owner_type": "account"}]
    if team_id:
        owner_q.append({"owner_type": "team", "owner_id": team_id})
    if agent_id:
        owner_q.append({"owner_type": "agent", "owner_id": agent_id})
    doc = await with_db_retry(canned_col.find_one)({
        "phone_number_id": phone_number_id,
        "shortcut": shortcut,
        "$or": owner_q,
    })
    if not doc:
        return {"ok": False, "reason": "not_found"}
    return {"ok": True,
            "rendered": render_reply(doc["body"], variables),
            "reply": {k: v for k, v in doc.items() if k != "_id"}}
"""referral_program.py — BotSphere AI Phase 4: Customer referrals
 
Each customer gets a unique referral code + wa.me link. When someone
messages the business using `REF <code>` as the first message (or
lands via a short link carrying ?ref=<code>), the referrer is
credited. Reward logic is pluggable: either send a template/message
or flip a flag the business owner can act on.
 
Collections:
  referrals         {code, phone_number_id, referrer_phone,
                     clicks, signups, conversions, reward_sent,
                     created_at}
  referral_events   {event_id, code, referred_phone, kind,
                     created_at}
"""
from __future__ import annotations
 
import logging
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
refs_col   = db["referrals"]
events_col = db["referral_events"]
 
 
def _new_code() -> str:
    return secrets.token_urlsafe(4).replace("_", "").replace("-", "").upper()[:8]
 
 
async def get_or_create_code(phone_number_id: str,
                             referrer_phone: str) -> Dict:
    existing = await with_db_retry(refs_col.find_one)(
        {"phone_number_id": phone_number_id,
         "referrer_phone": referrer_phone}
    )
    if existing:
        return {"ok": True, "code": existing["code"], "existed": True}
    for _ in range(6):
        code = _new_code()
        exists = await with_db_retry(refs_col.find_one)({"code": code})
        if not exists:
            break
    else:
        return {"ok": False, "reason": "collision"}
    await with_db_retry(refs_col.insert_one)({
        "code": code,
        "phone_number_id": phone_number_id,
        "referrer_phone": referrer_phone,
        "clicks": 0,
        "signups": 0,
        "conversions": 0,
        "reward_sent": False,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "code": code, "existed": False}
 
 
async def record_event(code: str, referred_phone: str,
                       kind: str) -> Dict:
    """kind ∈ {'click', 'signup', 'conversion'}"""
    doc = await with_db_retry(refs_col.find_one)({"code": code})
    if not doc:
        return {"ok": False, "reason": "unknown_code"}
    await with_db_retry(events_col.insert_one)({
        "event_id": str(uuid.uuid4()),
        "code": code,
        "referred_phone": referred_phone,
        "kind": kind,
        "created_at": datetime.now(timezone.utc),
    })
    inc_field = {"click": "clicks", "signup": "signups",
                 "conversion": "conversions"}.get(kind)
    if inc_field:
        await with_db_retry(refs_col.update_one)(
            {"code": code}, {"$inc": {inc_field: 1}}
        )
    return {"ok": True}
 
 
async def leaderboard(phone_number_id: str,
                      limit: int = 20) -> List[Dict]:
    cur = refs_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("conversions", -1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
 
 
async def parse_referral(phone_number_id: str,
                         inbound_text: str) -> Optional[str]:
    """If the inbound text begins with `REF <code>`, return the code."""
    tokens = (inbound_text or "").strip().split()
    if len(tokens) >= 2 and tokens[0].upper() == "REF":
        code = tokens[1].strip().upper()
        doc = await with_db_retry(refs_col.find_one)({
            "code": code,
            "phone_number_id": phone_number_id,
        })
        if doc:
            return code
    return None
 
 
async def mark_reward_sent(code: str) -> Dict:
    res = await with_db_retry(refs_col.update_one)(
        {"code": code}, {"$set": {"reward_sent": True,
                                  "reward_sent_at":
                                      datetime.now(timezone.utc)}}
    )
    return {"ok": res.matched_count > 0}
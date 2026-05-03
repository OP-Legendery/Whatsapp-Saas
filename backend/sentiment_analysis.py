"""sentiment_analysis.py — BotSphere AI Phase 4: Sentiment flags
 
Classifies an inbound message as positive / neutral / negative.
Uses a lexicon fallback when no LLM key is configured so the UI keeps
working in dev. Flags negative conversations for urgent attention.
 
Collections:
  sentiment_flags  {flag_id, phone_number_id, conversation_id,
                    message_id, score, label, priority, resolved,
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
flags_col = db["sentiment_flags"]
 
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL",
                            "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
 
POS_LEX = {"thanks", "thank", "great", "awesome", "love", "happy",
           "perfect", "good", "excellent", "satisfied", "👍", "❤️", "🙏"}
NEG_LEX = {"angry", "bad", "worst", "hate", "terrible", "awful",
           "scam", "refund", "cancel", "broken", "late", "delay",
           "useless", "disappointed", "fraud", "😡", "😠", "🤬", "👎"}
URGENT_LEX = {"urgent", "asap", "immediately", "now", "escalate",
              "manager", "lawyer", "court", "complaint"}
 
 
def _lexicon_score(text: str) -> float:
    t = (text or "").lower()
    pos = sum(1 for w in POS_LEX if w in t)
    neg = sum(1 for w in NEG_LEX if w in t)
    if pos + neg == 0:
        return 0.0
    return (pos - neg) / (pos + neg)
 
 
async def _llm_score(text: str) -> Optional[float]:
    if not OPENAI_API_KEY:
        return None
    body = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content":
             "You are a sentiment classifier for customer messages. "
             "Reply with exactly one number between -1.0 and 1.0 and "
             "nothing else."},
            {"role": "user", "content": text[:2000]},
        ],
        "temperature": 0,
        "max_tokens": 6,
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                f"{OPENAI_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                json=body,
            )
            data = r.json()
            raw = data["choices"][0]["message"]["content"].strip()
            return max(-1.0, min(1.0, float(raw)))
    except Exception:
        logger.exception("llm sentiment failed")
        return None
 
 
def _label_from_score(score: float) -> str:
    if score >= 0.3:
        return "positive"
    if score <= -0.3:
        return "negative"
    return "neutral"
 
 
async def analyse_message(phone_number_id: str,
                          conversation_id: str,
                          message_id: str,
                          body: str) -> Dict[str, Any]:
    score = await _llm_score(body)
    if score is None:
        score = _lexicon_score(body)
    label = _label_from_score(score)
    urgent = any(w in (body or "").lower() for w in URGENT_LEX)
    priority = "high" if (label == "negative" or urgent) else "low"
 
    if label == "negative" or urgent:
        await with_db_retry(flags_col.insert_one)({
            "flag_id": str(uuid.uuid4()),
            "phone_number_id": phone_number_id,
            "conversation_id": conversation_id,
            "message_id": message_id,
            "score": score,
            "label": label,
            "priority": priority,
            "resolved": False,
            "created_at": datetime.now(timezone.utc),
        })
    return {"ok": True, "score": score, "label": label,
            "priority": priority, "urgent": urgent}
 
 
async def list_flags(phone_number_id: str,
                     unresolved_only: bool = True,
                     limit: int = 200) -> List[Dict]:
    q: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if unresolved_only:
        q["resolved"] = False
    cur = flags_col.find(q, {"_id": 0}).sort("created_at", -1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
 
 
async def resolve_flag(flag_id: str) -> Dict:
    res = await with_db_retry(flags_col.update_one)(
        {"flag_id": flag_id},
        {"$set": {"resolved": True,
                  "resolved_at": datetime.now(timezone.utc)}},
    )
    return {"ok": res.matched_count > 0}
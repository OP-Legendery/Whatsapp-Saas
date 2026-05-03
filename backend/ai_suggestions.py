"""ai_suggestions.py — BotSphere AI Phase 4: AI Reply Suggestions,
Conversation Summary, Broadcast Copy Generator.
 
Three capabilities, all fronted by the same OpenAI-compatible LLM
client so you can swap providers via env vars:
 
  OPENAI_API_KEY
  OPENAI_BASE_URL   (defaults to api.openai.com)
  OPENAI_MODEL      (default: gpt-4o-mini)
 
Functions:
 
  suggest_replies(conversation_id, n=3)
  summarise_conversation(conversation_id, lines=2)
  draft_broadcast(prompt, tone="friendly", max_chars=320)
 
All three fail open — if OPENAI_API_KEY is unset they return
deterministic heuristic fallbacks so the UI keeps working in dev.
"""
from __future__ import annotations
 
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
messages = db["messages"]
suggestion_log = db["ai_suggestions_log"]
 
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL",
                            "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
 
 
async def _llm(prompt: str,
               system: str = "",
               temperature: float = 0.4,
               max_tokens: int = 400) -> Optional[str]:
    if not OPENAI_API_KEY:
        return None
    url = f"{OPENAI_BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}",
               "Content-Type": "application/json"}
    body = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system or
             "You are a helpful WhatsApp business assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, headers=headers, json=body)
            data = r.json()
            if r.status_code >= 300:
                logger.warning("llm non-2xx %s %s", r.status_code, data)
                return None
            return data["choices"][0]["message"]["content"].strip()
    except Exception:
        logger.exception("llm call failed")
        return None
 
 
async def _get_recent(conversation_id: str, limit: int = 20) -> List[Dict]:
    cur = messages.find(
        {"conversation_id": conversation_id,
         "is_internal": {"$ne": True}},
        {"_id": 0, "direction": 1, "body": 1, "created_at": 1},
    ).sort("created_at", -1).limit(limit)
    rows = await with_db_retry(cur.to_list)(length=limit)
    return list(reversed(rows))
 
 
def _format_transcript(msgs: List[Dict]) -> str:
    out = []
    for m in msgs:
        who = "Customer" if m.get("direction") == "in" else "Agent"
        body = (m.get("body") or "").strip().replace("\n", " ")[:500]
        if body:
            out.append(f"{who}: {body}")
    return "\n".join(out) or "(no messages yet)"
 
 
# ═════════════════════════════════════════════════════════════════
# REPLY SUGGESTIONS
# ═════════════════════════════════════════════════════════════════
 
async def suggest_replies(conversation_id: str, n: int = 3) -> Dict[str, Any]:
    recent = await _get_recent(conversation_id, 12)
    transcript = _format_transcript(recent)
    prompt = (
        f"Here is the latest WhatsApp conversation between a customer "
        f"and a business agent:\n\n{transcript}\n\n"
        f"Draft {n} short, friendly reply options the agent could send "
        f"next. Return one reply per line, no numbering, no quotes."
    )
    out = await _llm(prompt, temperature=0.6, max_tokens=300)
    if out:
        suggestions = [s.strip(" -•\t").strip() for s in out.splitlines()
                       if s.strip()][:n]
    else:
        suggestions = _fallback_suggestions(recent, n)
    await with_db_retry(suggestion_log.insert_one)({
        "conversation_id": conversation_id,
        "suggestions": suggestions,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "suggestions": suggestions}
 
 
def _fallback_suggestions(recent: List[Dict], n: int) -> List[str]:
    last_in = next((m for m in reversed(recent)
                    if m.get("direction") == "in"), None)
    base = (last_in or {}).get("body", "").lower()
    candidates = [
        "Thanks for reaching out! How can I help?",
        "Could you share a bit more detail so I can assist?",
        "I'll check and get back to you shortly.",
        "Sure, I can help with that!",
        "Let me connect you with the right team.",
    ]
    if "price" in base or "cost" in base:
        candidates = [
            "Our pricing starts at ₹X. Would you like a full breakdown?",
            "Pricing depends on your plan — can you share more about your use case?",
            "I can send you a quote; may I know the number of users?",
        ]
    elif "book" in base or "slot" in base:
        candidates = [
            "Sure — what day and time works best for you?",
            "I have open slots this week; would morning or afternoon suit you?",
            "Let me send you the booking link right away.",
        ]
    return candidates[:n]
 
 
# ═════════════════════════════════════════════════════════════════
# SUMMARY
# ═════════════════════════════════════════════════════════════════
 
async def summarise_conversation(conversation_id: str,
                                 lines: int = 2) -> Dict[str, Any]:
    recent = await _get_recent(conversation_id, 80)
    transcript = _format_transcript(recent)
    prompt = (
        "Summarise the following customer–agent conversation in "
        f"{lines} short bullet lines (customer intent + current "
        "status). Be concise.\n\n" + transcript
    )
    out = await _llm(prompt, temperature=0.2, max_tokens=200)
    if out:
        return {"ok": True, "summary": out}
    # Fallback
    if not recent:
        return {"ok": True, "summary": "(no messages)"}
    first_in = next((m for m in recent
                     if m.get("direction") == "in"), {})
    last = recent[-1]
    return {
        "ok": True,
        "summary": (
            f"• First message: {(first_in.get('body') or '').strip()[:140]}\n"
            f"• Last message: {(last.get('body') or '').strip()[:140]}"
        ),
    }
 
 
# ═════════════════════════════════════════════════════════════════
# BROADCAST COPY GENERATOR
# ═════════════════════════════════════════════════════════════════
 
TONE_MAP = {
    "friendly":   "warm, friendly, conversational",
    "urgent":     "urgent, direct, creates FOMO",
    "formal":     "formal, professional",
    "celebratory": "celebratory, upbeat, uses one emoji",
}
 
 
async def draft_broadcast(instruction: str,
                          tone: str = "friendly",
                          max_chars: int = 320) -> Dict[str, Any]:
    style = TONE_MAP.get(tone, TONE_MAP["friendly"])
    prompt = (
        f"Write a WhatsApp broadcast message. Tone: {style}. "
        f"Keep it under {max_chars} characters. Include one clear call "
        "to action at the end. No hashtags.\n\n"
        f"Instruction from the business owner: {instruction}"
    )
    out = await _llm(prompt, temperature=0.7, max_tokens=280)
    if out:
        text = out.strip().strip('"').strip()
        return {"ok": True, "body": text[:max_chars]}
    # Fallback
    return {
        "ok": True,
        "body": (instruction.strip() +
                 "\n\nReply YES to know more.")[:max_chars],
    }
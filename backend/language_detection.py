"""language_detection.py — BotSphere AI Phase 4: Auto language routing
 
Detects the language of an inbound message and lets the flow runtime
route it to the correct localised flow / agent. Uses script-based
heuristics (Devanagari, Tamil, Bengali, Telugu, Kannada, Malayalam,
Gujarati, Gurmukhi, Urdu / Arabic) plus a small keyword vocabulary
for common Indian languages written in Roman script ("Hinglish").
 
Collections:
  language_routes  {phone_number_id, lang → target_flow_id/agent_id}
"""
from __future__ import annotations
 
import logging
import re
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
routes_col = db["language_routes"]
 
SCRIPT_RANGES = [
    ("hi",  (0x0900, 0x097F)),   # Devanagari (Hindi/Marathi)
    ("bn",  (0x0980, 0x09FF)),   # Bengali
    ("pa",  (0x0A00, 0x0A7F)),   # Gurmukhi (Punjabi)
    ("gu",  (0x0A80, 0x0AFF)),   # Gujarati
    ("ta",  (0x0B80, 0x0BFF)),   # Tamil
    ("te",  (0x0C00, 0x0C7F)),   # Telugu
    ("kn",  (0x0C80, 0x0CFF)),   # Kannada
    ("ml",  (0x0D00, 0x0D7F)),   # Malayalam
    ("ur",  (0x0600, 0x06FF)),   # Arabic (Urdu shares)
]
 
HINGLISH_MARKERS = {
    "hi": {"kya", "haan", "nahi", "nahin", "kaise", "kahan", "accha",
           "theek", "bhai", "bhaiya", "didi", "ji", "namaste"},
    "ta": {"enna", "vanakkam", "aama", "illai", "seri", "nanri"},
    "te": {"ela", "ledu", "avunu", "chala", "bagundi", "namaskaram"},
    "bn": {"ki", "hae", "amar", "tumar", "valo", "nomoshkar"},
    "mr": {"kai", "kasa", "bara", "majha", "tuzha", "namaskar"},
    "gu": {"kem", "chho", "maaro", "tamaro", "saras", "namaste"},
    "pa": {"ki", "haal", "changa", "satsriakaal", "mera", "tera"},
}
 
 
def detect_language(text: str) -> str:
    """Return ISO-639-1 code or 'en' when uncertain."""
    if not text:
        return "en"
    counts: Dict[str, int] = {}
    for ch in text:
        code = ord(ch)
        for lang, (lo, hi) in SCRIPT_RANGES:
            if lo <= code <= hi:
                counts[lang] = counts.get(lang, 0) + 1
                break
    if counts:
        return max(counts.items(), key=lambda kv: kv[1])[0]
 
    # All ASCII — check Hinglish/romanised markers
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    best_lang, best_score = "en", 0
    for lang, markers in HINGLISH_MARKERS.items():
        score = len(tokens & markers)
        if score > best_score:
            best_lang, best_score = lang, score
    return best_lang if best_score >= 1 else "en"
 
 
# ═════════════════════════════════════════════════════════════════
# ROUTING CONFIG
# ═════════════════════════════════════════════════════════════════
 
async def set_language_route(phone_number_id: str,
                             lang: str,
                             flow_id: Optional[str] = None,
                             agent_id: Optional[str] = None) -> Dict:
    await with_db_retry(routes_col.update_one)(
        {"phone_number_id": phone_number_id, "lang": lang},
        {"$set": {"flow_id": flow_id, "agent_id": agent_id}},
        upsert=True,
    )
    return {"ok": True}
 
 
async def list_language_routes(phone_number_id: str) -> List[Dict]:
    cur = routes_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("lang", 1)
    return await with_db_retry(cur.to_list)(length=50)
 
 
async def resolve_route(phone_number_id: str,
                        text: str) -> Dict[str, Any]:
    lang = detect_language(text)
    doc = await with_db_retry(routes_col.find_one)(
        {"phone_number_id": phone_number_id, "lang": lang}, {"_id": 0}
    )
    if not doc:
        # fallback to 'en' route
        doc = await with_db_retry(routes_col.find_one)(
            {"phone_number_id": phone_number_id, "lang": "en"}, {"_id": 0}
        )
    return {"ok": True, "lang": lang,
            "flow_id": (doc or {}).get("flow_id"),
            "agent_id": (doc or {}).get("agent_id")}
"""
AI Pipeline for intent detection, message processing, and response generation.
Integrates with the LLM bridge for multi-provider AI inference.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Optional

from models import get_database, get_collections

logger = logging.getLogger(__name__)

INTENT_PATTERNS = {
    "greeting": [r"\b(hi|hello|hey|good\s*morning|good\s*evening)\b"],
    "support": [r"\b(help|support|issue|problem|broken|not\s*working)\b"],
    "pricing": [r"\b(price|cost|how\s*much|pricing|plan|bill|pay)\b"],
    "order": [r"\b(order|buy|purchase|checkout|cart)\b"],
    "complaint": [r"\b(bad|terrible|awful|worst|angry|frustrated)\b"],
    "compliment": [r"\b(great|awesome|amazing|love|excellent|best)\b"],
    "unsubscribe": [r"\b(unsubscribe|stop|cancel\s*subscription)\b"],
    "reservation": [r"\b(book|reserve|reservation|appointment|schedule)\b"],
}


def extract_intent_patterns(message: str) -> Optional[dict]:
    """Simple rule-based intent detection using regex patterns."""
    message_lower = message.lower()
    matched_intents = []

    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, message_lower, re.IGNORECASE):
                matched_intents.append(intent)
                break

    if matched_intents:
        return {"primary_intent": matched_intents[0], "all_intents": matched_intents, "confidence": 0.9}

    return None


async def detect_intent(
    org_id: str,
    contact_id: str,
    message: str,
    conversation_history: Optional[list[dict]] = None,
) -> dict:
    """
    Detect user intent from a message.
    Uses pattern matching as a fast-path, with LLM fallback for ambiguous cases.
    """
    pattern_result = extract_intent_patterns(message)
    if pattern_result and len(pattern_result.get("all_intents", [])) == 1:
        return pattern_result

    db = get_database()
    contacts = db.contacts
    contact = await contacts.find_one({"org_id": org_id, "contact_id": contact_id})

    score = contact.get("score", 0) if contact else 0
    tags = contact.get("tags", []) if contact else []

    from llm_bridge import generate_text

    history_text = ""
    if conversation_history:
        history_text = "\n".join([f"{'User' if m.get('direction') == 'inbound' else 'Bot'}: {m.get('content', '')}" for m in conversation_history[-5:]])

    prompt = f"""Analyze this WhatsApp message and classify the intent.

Contact Score: {score}
Tags: {', '.join(tags) if tags else 'None'}
History:
{history_text or 'No prior messages'}

Message: "{message}"

Classify into one of: greeting, support, pricing, order, complaint, compliment, unsubscribe, reservation, unknown

Respond with a JSON object: {{"intent": "...", "confidence": 0.0-1.0, "entities": {{}}}}"""

    try:
        result = await generate_text(prompt, max_tokens=200)
        import json
        parsed = json.loads(result)
        return {
            "primary_intent": parsed.get("intent", "unknown"),
            "confidence": parsed.get("confidence", 0.5),
            "all_intents": [parsed.get("intent", "unknown")],
            "entities": parsed.get("entities", {}),
        }
    except (json.JSONDecodeError, Exception) as e:
        logger.warning(f"LLM intent parsing failed: {e}, falling back to pattern matching")
        if pattern_result:
            return pattern_result
        return {"primary_intent": "unknown", "confidence": 0.0, "all_intents": [], "entities": {}}


async def generate_ai_response(
    org_id: str,
    contact_id: str,
    intent: dict,
    message: str,
    conversation_history: Optional[list[dict]] = None,
) -> str:
    """
    Generate an AI-powered response for a message.
    Uses the LLM bridge with conversation context.
    """
    from llm_bridge import generate_text

    db = get_database()
    contacts = db.contacts
    contact = await contacts.find_one({"org_id": org_id, "contact_id": contact_id})

    score = contact.get("score", 0) if contact else 0
    tags = contact.get("tags", []) if contact else []
    name = contact.get("name", "Customer")

    history_text = ""
    if conversation_history:
        history_text = "\n".join([f"{'User' if m.get('direction') == 'inbound' else 'Bot'}: {m.get('content', '')}" for m in conversation_history[-10:]])

    system_prompt = f"""You are a helpful WhatsApp business assistant for {name}.
- Keep responses concise (under 150 characters).
- Be friendly, professional, and helpful.
- If you cannot help, suggest contacting human support.
- Never ask for sensitive information like passwords."""

    prompt = f"""Conversation history:
{history_text or 'No prior messages'}

Contact: {name} (Score: {score}, Tags: {', '.join(tags) or 'None'})
Detected intent: {intent.get('primary_intent', 'unknown')} (confidence: {intent.get('confidence', 0)})

User message: "{message}"

Provide a natural, concise response (max 150 chars):"""

    response = await generate_text(prompt, system_prompt=system_prompt, max_tokens=150)
    return response[:500]


async def update_contact_from_interaction(
    org_id: str,
    contact_id: str,
    intent: dict,
    message: str,
):
    """
    Update contact score and tags based on interaction analysis.
    Persists changes to MongoDB.
    """
    db = get_database()
    contacts = db.contacts

    primary_intent = intent.get("primary_intent", "unknown")
    confidence = intent.get("confidence", 0)

    score_delta = 0
    tag_to_add = None

    if primary_intent in ("compliment", "order"):
        score_delta = 5
        tag_to_add = "engaged"
    elif primary_intent == "complaint":
        score_delta = -5
        tag_to_add = "at_risk"
    elif primary_intent == "support":
        score_delta = 1
    elif primary_intent == "unsubscribe":
        score_delta = -10
        tag_to_add = "unresponsive"
    elif confidence > 0.8:
        score_delta = 2

    updates = {}
    if score_delta != 0:
        from utils import update_contact_score
        new_score = await update_contact_score(org_id, contact_id, score_delta)
        updates["score"] = new_score

    if tag_to_add:
        from utils import update_contact_tag
        await update_contact_tag(org_id, contact_id, tag_to_add, action="add")
        updates["tag_added"] = tag_to_add

    if updates:
        logger.info(f"Contact {contact_id} updated: {updates}")

    return updates

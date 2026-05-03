"""
Advanced webhook processing with rule-based auto-replies and event parsing.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from models import get_database, get_collections

logger = logging.getLogger(__name__)


async def evaluate_webhook_rules(
    org_id: str,
    contact_id: str,
    message: str,
    event_type: str = "message",
) -> Optional[str]:
    """
    Evaluate webhook rules for auto-replies.
    Returns the auto-reply message if a rule matches, otherwise None.
    """
    db = get_database()
    rules_col = db.webhook_rules

    rules = await rules_col.find({"org_id": org_id, "is_active": True}).to_list(length=100)

    for rule in rules:
        if not _match_rule(rule, message, event_type):
            continue

        rule_type = rule.get("type", "auto_reply")
        action = rule.get("action", {})

        if rule_type == "auto_reply":
            return action.get("reply_message")
        elif rule_type == "tag":
            from utils import update_contact_tag
            tag = action.get("tag")
            if tag:
                await update_contact_tag(org_id, contact_id, tag, action="add")
        elif rule_type == "score":
            from utils import update_contact_score
            delta = action.get("score_delta", 0)
            if delta:
                await update_contact_score(org_id, contact_id, delta)
        elif rule_type == "route_to_agent":
            pass

    return None


def _match_rule(rule: dict, message: str, event_type: str) -> bool:
    """Check if a rule matches the given message or event."""
    match_conditions = rule.get("match", {})

    if match_conditions.get("event_type") and match_conditions["event_type"] != event_type:
        return False

    keyword = match_conditions.get("keyword", "")
    if keyword and keyword.lower() not in message.lower():
        return False

    intent = match_conditions.get("intent")
    if intent:
        from ai_pipeline import extract_intent_patterns
        patterns = extract_intent_patterns(message)
        if not patterns or intent not in patterns.get("all_intents", []):
            return False

    return True


async def create_webhook_rule(
    org_id: str,
    name: str,
    rule_type: str,
    match: dict,
    action: dict,
    is_active: bool = True,
) -> str:
    """Create a new webhook automation rule."""
    import uuid
    db = get_database()
    rules_col = db.webhook_rules

    rule_id = str(uuid.uuid4())
    rule_doc = {
        "org_id": org_id,
        "rule_id": rule_id,
        "name": name,
        "type": rule_type,
        "match": match,
        "action": action,
        "is_active": is_active,
        "created_at": datetime.now(timezone.utc),
    }

    await rules_col.insert_one(rule_doc)
    return rule_id


async def get_webhook_rules(org_id: str, active_only: bool = False) -> list[dict]:
    """Get webhook rules for an organization."""
    db = get_database()
    rules_col = db.webhook_rules

    query = {"org_id": org_id}
    if active_only:
        query["is_active"] = True

    cursor = rules_col.find(query)
    return await cursor.to_list(length=100)


async def delete_webhook_rule(org_id: str, rule_id: str) -> bool:
    """Delete a webhook rule."""
    db = get_database()
    rules_col = db.webhook_rules

    result = await rules_col.delete_one({"org_id": org_id, "rule_id": rule_id})
    return result.deleted_count > 0

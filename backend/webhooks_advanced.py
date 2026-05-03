"""webhooks_advanced.py — Advanced webhook processing for BotSphere AI

Handles:
- Incoming WhatsApp message events with full parsing
- Status update tracking (sent/delivered/read/failed)
- Button reply & list reply processing
- Location message handling
- Media message handling (image, doc, video, audio)
- Interactive flow completions
- Auto-reply trigger engine
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import time
from typing import Any, Dict, List, Optional

log = logging.getLogger("botsphere.webhooks")

# ── Message type parsers ─────────────────────────────────────────

def parse_whatsapp_event(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Parse a Meta Cloud API webhook payload into normalised event dicts."""
    events: List[Dict[str, Any]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            val = change.get("value", {})
            phone_number_id = val.get("metadata", {}).get("phone_number_id", "")

            # Inbound messages
            for msg in val.get("messages", []):
                event = _parse_message(msg, phone_number_id)
                if event:
                    events.append(event)

            # Status updates
            for status in val.get("statuses", []):
                events.append(_parse_status(status, phone_number_id))

    return events


def _parse_message(msg: Dict[str, Any], phone_number_id: str) -> Optional[Dict[str, Any]]:
    msg_type = msg.get("type", "unknown")
    from_number = msg.get("from", "")
    msg_id = msg.get("id", "")
    timestamp = int(msg.get("timestamp", time.time()))

    base = {
        "event_type": "message",
        "phone_number_id": phone_number_id,
        "from": from_number,
        "message_id": msg_id,
        "timestamp": timestamp,
        "type": msg_type,
    }

    if msg_type == "text":
        base["text"] = msg.get("text", {}).get("body", "")
    elif msg_type == "button":
        base["button_payload"] = msg.get("button", {}).get("payload", "")
        base["button_text"] = msg.get("button", {}).get("text", "")
    elif msg_type == "interactive":
        interactive = msg.get("interactive", {})
        itype = interactive.get("type", "")
        if itype == "button_reply":
            base["button_id"] = interactive.get("button_reply", {}).get("id", "")
            base["button_title"] = interactive.get("button_reply", {}).get("title", "")
        elif itype == "list_reply":
            base["list_id"] = interactive.get("list_reply", {}).get("id", "")
            base["list_title"] = interactive.get("list_reply", {}).get("title", "")
        base["interactive_type"] = itype
    elif msg_type == "image":
        base["media_id"] = msg.get("image", {}).get("id", "")
        base["mime_type"] = msg.get("image", {}).get("mime_type", "")
        base["caption"] = msg.get("image", {}).get("caption", "")
    elif msg_type == "document":
        base["media_id"] = msg.get("document", {}).get("id", "")
        base["filename"] = msg.get("document", {}).get("filename", "")
    elif msg_type == "location":
        loc = msg.get("location", {})
        base["latitude"] = loc.get("latitude")
        base["longitude"] = loc.get("longitude")
        base["location_name"] = loc.get("name", "")
    elif msg_type == "audio":
        base["media_id"] = msg.get("audio", {}).get("id", "")
        base["voice"] = msg.get("audio", {}).get("voice", False)
    elif msg_type == "order":
        order = msg.get("order", {})
        base["catalog_id"] = order.get("catalog_id", "")
        base["product_items"] = order.get("product_items", [])
    elif msg_type == "contacts":
        base["contacts"] = msg.get("contacts", [])

    # Contact profile
    profile = msg.get("from_name") or ""
    if not profile:
        contacts_list = msg.get("contacts", [])
        if contacts_list:
            profile = contacts_list[0].get("profile", {}).get("name", "")
    base["contact_name"] = profile

    return base


def _parse_status(status: Dict[str, Any], phone_number_id: str) -> Dict[str, Any]:
    return {
        "event_type": "status",
        "phone_number_id": phone_number_id,
        "message_id": status.get("id", ""),
        "status": status.get("status", ""),
        "timestamp": int(status.get("timestamp", time.time())),
        "recipient_id": status.get("recipient_id", ""),
        "errors": status.get("errors", []),
        "pricing": status.get("pricing", {}),
    }


# ── Auto-reply engine ────────────────────────────────────────────

class AutoReplyEngine:
    """Rule-based auto-reply trigger engine."""

    def __init__(self):
        self.rules: List[Dict[str, Any]] = []

    def add_rule(self, rule: Dict[str, Any]) -> None:
        self.rules.append(rule)

    def evaluate(self, message_text: str, contact: Dict[str, Any]) -> Optional[str]:
        text = message_text.lower().strip()
        for rule in sorted(self.rules, key=lambda r: r.get("priority", 5)):
            trigger = rule.get("trigger", "")
            rule_type = rule.get("type", "contains")
            if rule_type == "exact" and text == trigger.lower():
                return rule.get("response")
            elif rule_type == "contains" and trigger.lower() in text:
                return rule.get("response")
            elif rule_type == "starts_with" and text.startswith(trigger.lower()):
                return rule.get("response")
            elif rule_type == "regex":
                import re
                if re.search(trigger, text, re.IGNORECASE):
                    return rule.get("response")
        return None

    @classmethod
    def default_rules(cls) -> "AutoReplyEngine":
        engine = cls()
        engine.add_rule({"type": "exact", "trigger": "hi", "priority": 1,
                         "response": "👋 Hello! Welcome to BotSphere AI. How can I help you today?\n\n1️⃣ Order inquiry\n2️⃣ Track order\n3️⃣ Support\n4️⃣ Talk to agent"})
        engine.add_rule({"type": "exact", "trigger": "hello", "priority": 1,
                         "response": "👋 Hello! Welcome! How can I assist you today?"})
        engine.add_rule({"type": "exact", "trigger": "1", "priority": 2,
                         "response": "🛍️ I'll connect you to our sales team. Please share what you're looking for!"})
        engine.add_rule({"type": "contains", "trigger": "price", "priority": 3,
                         "response": "💰 Here are our pricing plans:\n• Starter: ₹999/mo\n• Pro: ₹2,499/mo\n• Enterprise: Custom\n\nReply with your plan of interest!"})
        engine.add_rule({"type": "contains", "trigger": "refund", "priority": 2,
                         "response": "🙏 I'm sorry about that! For refunds, please reply with your order ID and our team will process it within 24 hours."})
        engine.add_rule({"type": "exact", "trigger": "stop", "priority": 1,
                         "response": "You've been unsubscribed. Reply START to resubscribe. We're sorry to see you go! 💙"})
        engine.add_rule({"type": "exact", "trigger": "start", "priority": 1,
                         "response": "Welcome back! 🎉 You've been resubscribed. You'll receive our latest updates."})
        return engine


# ── Webhook signature verification ──────────────────────────────

def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not signature or not secret:
        return True  # dev mode
    expected = "sha256=" + hmac.new(
        secret.encode(), payload, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


# ── Rate-limit-aware message batch processor ─────────────────────

class BatchProcessor:
    """Processes outbound message batches respecting Meta rate limits."""

    TIER_LIMITS = {
        "tier_1k":   1_000,
        "tier_10k":  10_000,
        "tier_100k": 100_000,
        "tier_250k": 250_000,
        "unlimited": 10_000_000,
    }

    def __init__(self, tier: str = "tier_10k"):
        self.tier = tier
        self.daily_limit = self.TIER_LIMITS.get(tier, 10_000)
        self._sent_today = 0
        self._day = time.strftime("%Y-%m-%d")

    def _reset_if_new_day(self):
        today = time.strftime("%Y-%m-%d")
        if today != self._day:
            self._sent_today = 0
            self._day = today

    def can_send(self, count: int = 1) -> bool:
        self._reset_if_new_day()
        return (self._sent_today + count) <= self.daily_limit

    def record_sent(self, count: int = 1) -> None:
        self._sent_today += count

    def remaining_today(self) -> int:
        self._reset_if_new_day()
        return max(0, self.daily_limit - self._sent_today)

    def stats(self) -> Dict[str, Any]:
        return {
            "tier": self.tier,
            "daily_limit": self.daily_limit,
            "sent_today": self._sent_today,
            "remaining": self.remaining_today(),
            "utilization_pct": round((self._sent_today / self.daily_limit) * 100, 1),
        }

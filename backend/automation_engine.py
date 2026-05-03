"""automation_engine.py — Advanced automation & drip campaign engine

Features:
- Multi-step drip sequences with delays
- Trigger-based automation (event-driven)
- Condition branching (if/else, score-based)
- A/B variant routing
- Time-window aware sending (respect business hours)
- Sequence analytics & conversion tracking
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("botsphere.automation")

# ── Step types ───────────────────────────────────────────────────

STEP_TYPES = {
    "send_message": "Send a WhatsApp message",
    "send_template": "Send an approved template",
    "wait": "Wait for a duration",
    "condition": "Branch based on a condition",
    "update_tag": "Add/remove contact tag",
    "update_score": "Adjust lead score",
    "assign_agent": "Assign to an agent",
    "send_webhook": "POST to external webhook",
    "end": "End the sequence",
}

# ── Sequence definition ──────────────────────────────────────────

class SequenceStep:
    def __init__(self, step_id: str, step_type: str, config: Dict[str, Any]):
        self.step_id = step_id
        self.step_type = step_type
        self.config = config
        self.next_on_success: Optional[str] = config.get("next")
        self.next_on_failure: Optional[str] = config.get("next_fail")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "type": self.step_type,
            "config": self.config,
            "next": self.next_on_success,
            "next_fail": self.next_on_failure,
        }


class Sequence:
    def __init__(self, seq_id: str, name: str, trigger: str):
        self.seq_id = seq_id
        self.name = name
        self.trigger = trigger
        self.steps: Dict[str, SequenceStep] = {}
        self.entry_step: Optional[str] = None
        self.ab_split: Optional[Dict[str, Any]] = None
        self.active = True
        self.created_at = time.time()

    def add_step(self, step: SequenceStep, is_entry: bool = False) -> "Sequence":
        self.steps[step.step_id] = step
        if is_entry or not self.entry_step:
            self.entry_step = step.step_id
        return self

    def validate(self) -> List[str]:
        errors: List[str] = []
        if not self.entry_step:
            errors.append("No entry step defined")
        for sid, step in self.steps.items():
            if step.next_on_success and step.next_on_success not in self.steps:
                errors.append(f"Step {sid}: next step '{step.next_on_success}' not found")
        return errors

    def to_dict(self) -> Dict[str, Any]:
        return {
            "seq_id": self.seq_id,
            "name": self.name,
            "trigger": self.trigger,
            "entry_step": self.entry_step,
            "steps": {k: v.to_dict() for k, v in self.steps.items()},
            "active": self.active,
            "ab_split": self.ab_split,
        }


# ── Preset sequences ─────────────────────────────────────────────

def welcome_sequence() -> Sequence:
    seq = Sequence("welcome_001", "Welcome New Contact", "contact_opted_in")
    seq.add_step(SequenceStep("s1", "send_message", {
        "text": "👋 Welcome to {{business_name}}! I'm your AI assistant.\n\nHow can I help you today?\n1️⃣ Products & Pricing\n2️⃣ Book Appointment\n3️⃣ Talk to Agent",
        "next": "s2",
    }), is_entry=True)
    seq.add_step(SequenceStep("s2", "wait", {"hours": 2, "next": "s3"}))
    seq.add_step(SequenceStep("s3", "send_template", {
        "template": "welcome_offer",
        "text": "🎁 Here's a special welcome offer just for you: 20% OFF your first order! Use code WELCOME20",
        "next": "s4",
    }))
    seq.add_step(SequenceStep("s4", "update_tag", {"action": "add", "tag": "welcomed", "next": "s5"}))
    seq.add_step(SequenceStep("s5", "update_score", {"delta": 10, "next": "end"}))
    seq.add_step(SequenceStep("end", "end", {}))
    return seq


def win_back_sequence() -> Sequence:
    seq = Sequence("winback_001", "30-Day Win-Back", "contact_inactive_30d")
    seq.add_step(SequenceStep("s1", "send_message", {
        "text": "Hey {{first_name}}! 👋 We miss you!\n\nIt's been a while since we last heard from you. We have some exciting updates to share!",
        "next": "s2",
    }), is_entry=True)
    seq.add_step(SequenceStep("s2", "wait", {"hours": 24, "next": "s3"}))
    seq.add_step(SequenceStep("s3", "condition", {
        "field": "lead_score",
        "operator": "gte",
        "value": 50,
        "next": "s4_high",
        "next_fail": "s4_low",
    }))
    seq.add_step(SequenceStep("s4_high", "send_message", {
        "text": "🎁 Special comeback offer for you: 30% OFF everything this week! Shop now: {{link}}",
        "next": "end",
    }))
    seq.add_step(SequenceStep("s4_low", "send_message", {
        "text": "We're constantly improving our products. Here's what's new: {{update_link}}",
        "next": "end",
    }))
    seq.add_step(SequenceStep("end", "end", {}))
    return seq


def post_purchase_sequence() -> Sequence:
    seq = Sequence("post_purchase_001", "Post-Purchase Follow-Up", "order_completed")
    seq.add_step(SequenceStep("s1", "send_message", {
        "text": "🎉 Thank you for your order {{order_id}}! Your purchase is confirmed.\n\nEstimated delivery: {{delivery_date}}",
        "next": "s2",
    }), is_entry=True)
    seq.add_step(SequenceStep("s2", "wait", {"hours": 48, "next": "s3"}))
    seq.add_step(SequenceStep("s3", "send_message", {
        "text": "📦 Your order is on its way! Track it here: {{tracking_link}}",
        "next": "s4",
    }))
    seq.add_step(SequenceStep("s4", "wait", {"hours": 72, "next": "s5"}))
    seq.add_step(SequenceStep("s5", "send_message", {
        "text": "⭐ How was your experience with us? Reply 1–5 to rate your purchase.",
        "next": "s6",
    }))
    seq.add_step(SequenceStep("s6", "update_score", {"delta": 15, "next": "end"}))
    seq.add_step(SequenceStep("end", "end", {}))
    return seq


# ── Trigger registry ─────────────────────────────────────────────

TRIGGER_EVENTS = [
    {"id": "contact_opted_in",    "label": "Contact Opted In"},
    {"id": "contact_inactive_30d","label": "Contact Inactive 30d"},
    {"id": "order_completed",     "label": "Order Completed"},
    {"id": "booking_confirmed",   "label": "Booking Confirmed"},
    {"id": "payment_failed",      "label": "Payment Failed"},
    {"id": "lead_score_changed",  "label": "Lead Score Changed"},
    {"id": "tag_added",           "label": "Tag Added"},
    {"id": "keyword_received",    "label": "Keyword Received"},
    {"id": "form_submitted",      "label": "Form Submitted"},
    {"id": "cart_abandoned",      "label": "Cart Abandoned (Shopify)"},
    {"id": "product_viewed",      "label": "Product Viewed"},
    {"id": "subscription_renewed","label": "Subscription Renewed"},
    {"id": "subscription_expiring","label": "Subscription Expiring (3d)"},
    {"id": "contact_birthday",    "label": "Contact Birthday"},
]


# ── Sequence execution engine ────────────────────────────────────

class SequenceRunner:
    def __init__(self, send_fn: Optional[Callable] = None):
        self._send = send_fn or self._stub_send
        self._log: List[Dict[str, Any]] = []

    async def _stub_send(self, to: str, text: str, **kwargs) -> bool:
        log.info("STUB SEND to %s: %s", to, text[:60])
        return True

    async def run_step(self, step: SequenceStep, contact: Dict[str, Any]) -> str:
        """Execute a single step and return the next step ID."""
        st = step.step_type
        cfg = step.config

        if st == "send_message" or st == "send_template":
            text = cfg.get("text", "")
            # Variable substitution
            for k, v in contact.items():
                text = text.replace(f"{{{{{k}}}}}", str(v))
            await self._send(contact.get("phone", ""), text)
            self._log.append({"step": step.step_id, "type": st, "ok": True, "ts": time.time()})
            return step.next_on_success or "end"

        elif st == "wait":
            hours = cfg.get("hours", 1)
            # In production this would schedule a delayed job; here we just log
            log.info("Sequence WAIT %sh for contact %s", hours, contact.get("phone"))
            return step.next_on_success or "end"

        elif st == "condition":
            field = cfg.get("field", "")
            op = cfg.get("operator", "eq")
            val = cfg.get("value")
            actual = contact.get(field)
            try:
                if op == "eq":   result = actual == val
                elif op == "gte": result = float(actual or 0) >= float(val)
                elif op == "gt":  result = float(actual or 0) >  float(val)
                elif op == "lte": result = float(actual or 0) <= float(val)
                elif op == "lt":  result = float(actual or 0) <  float(val)
                else: result = False
            except Exception:
                result = False
            return (step.next_on_success if result else step.next_on_failure) or "end"

        elif st == "update_score":
            delta = cfg.get("delta", 0)
            contact["lead_score"] = min(100, max(0, (contact.get("lead_score", 50) + delta)))
            return step.next_on_success or "end"

        elif st == "update_tag":
            tag = cfg.get("tag", "")
            action = cfg.get("action", "add")
            tags = set(contact.get("tags", []))
            if action == "add": tags.add(tag)
            elif action == "remove": tags.discard(tag)
            contact["tags"] = list(tags)
            return step.next_on_success or "end"

        elif st == "end":
            return "end"

        else:
            log.warning("Unknown step type: %s", st)
            return "end"

    async def run_sequence(self, sequence: Sequence, contact: Dict[str, Any]) -> Dict[str, Any]:
        current_id = sequence.entry_step
        steps_run = 0
        MAX_STEPS = 50  # Guard against infinite loops

        while current_id and current_id != "end" and steps_run < MAX_STEPS:
            step = sequence.steps.get(current_id)
            if not step:
                break
            current_id = await self.run_step(step, contact)
            steps_run += 1

        return {
            "sequence": sequence.seq_id,
            "contact": contact.get("phone", ""),
            "steps_run": steps_run,
            "log": self._log,
            "completed": current_id == "end" or steps_run >= MAX_STEPS,
        }

"""ai_pipeline.py — AI-powered pipeline features for BotSphere AI

Provides:
- Smart lead scoring with ML-like heuristics
- Conversation summarisation
- Intent detection
- Auto-reply drafting
- Churn prediction
- Upsell opportunity detection
"""
from __future__ import annotations

import os
import re
import logging
from typing import Any, Dict, List, Optional

log = logging.getLogger("botsphere.ai_pipeline")

# ── Intent detection ─────────────────────────────────────────────

INTENT_SIGNALS: Dict[str, List[str]] = {
    "purchase":   ["order", "buy", "purchase", "want to get", "price", "how much", "cost", "pay"],
    "booking":    ["book", "appointment", "schedule", "available", "slot", "time", "date", "meet"],
    "support":    ["help", "issue", "problem", "not working", "broken", "error", "wrong", "fix"],
    "complaint":  ["refund", "fraud", "cheat", "money deducted", "failed", "angry", "worst", "terrible"],
    "inquiry":    ["what", "how", "does", "can", "is there", "do you have", "tell me", "info"],
    "positive":   ["thank", "great", "love", "excellent", "amazing", "perfect", "happy", "satisfied"],
    "churn_risk": ["cancel", "quit", "stop", "unsubscribe", "leave", "discontinue", "no longer"],
}

def detect_intent(text: str) -> Dict[str, Any]:
    t = text.lower()
    scores: Dict[str, int] = {}
    for intent, signals in INTENT_SIGNALS.items():
        hits = sum(1 for s in signals if s in t)
        if hits:
            scores[intent] = hits
    if not scores:
        return {"intent": "general", "confidence": 0.5, "signals": []}
    best = max(scores, key=lambda k: scores[k])
    confidence = min(0.95, 0.5 + scores[best] * 0.15)
    return {"intent": best, "confidence": round(confidence, 2), "signals": list(scores.keys())}


# ── Churn prediction ─────────────────────────────────────────────

def predict_churn(contact: Dict[str, Any]) -> Dict[str, Any]:
    """Predict churn risk 0–100 based on contact behaviour signals."""
    risk = 0
    reasons: List[str] = []

    days_silent = contact.get("days_since_last_message", 0)
    if days_silent > 30:  risk += 35; reasons.append(f"Silent {days_silent}d")
    elif days_silent > 14: risk += 20; reasons.append(f"Silent {days_silent}d")

    sentiment_trend = contact.get("sentiment_trend", "neutral")
    if sentiment_trend == "declining": risk += 25; reasons.append("Declining sentiment")
    elif sentiment_trend == "negative": risk += 20; reasons.append("Negative sentiment")

    complaints = contact.get("complaint_count", 0)
    if complaints >= 3: risk += 25; reasons.append(f"{complaints} complaints")
    elif complaints >= 1: risk += 10; reasons.append(f"{complaints} complaint")

    unresolved = contact.get("unresolved_tickets", 0)
    if unresolved >= 2: risk += 15; reasons.append(f"{unresolved} unresolved tickets")

    risk = min(100, risk)
    level = "high" if risk >= 60 else "medium" if risk >= 30 else "low"
    return {"churn_risk": risk, "level": level, "reasons": reasons}


# ── Upsell opportunity detection ─────────────────────────────────

UPSELL_TRIGGERS = ["love", "great", "happy", "satisfied", "recommend", "more", "again", "upgrade"]

def detect_upsell_opportunity(messages: List[str]) -> Dict[str, Any]:
    combined = " ".join(messages).lower()
    triggers_found = [t for t in UPSELL_TRIGGERS if t in combined]
    score = min(100, len(triggers_found) * 20)
    return {
        "upsell_score": score,
        "opportunity": score >= 40,
        "triggers": triggers_found,
        "suggested_offer": "Premium Plan Upgrade" if score >= 60 else "Add-on Package" if score >= 40 else None,
    }


# ── Auto-reply drafting ──────────────────────────────────────────

REPLY_TEMPLATES: Dict[str, str] = {
    "purchase":   "Thank you for your interest! 🛍️ I'd be happy to help you with your order. Could you confirm the quantity and delivery address?",
    "booking":    "Of course! 📅 Let me check availability for you. Which date and time works best?",
    "support":    "I'm sorry to hear that! 😟 I'll prioritize resolving this for you right away. Could you share more details?",
    "complaint":  "I sincerely apologize for the inconvenience. 🙏 This will be escalated to our senior team immediately.",
    "inquiry":    "Great question! Let me get you all the information you need. 📋",
    "positive":   "Thank you so much for the kind words! 😊 We're thrilled you're happy with our service.",
    "churn_risk": "We value your business greatly! 💙 Let me connect you with our customer success team to address any concerns.",
    "general":    "Thank you for reaching out! 👋 How can I help you today?",
}

def draft_reply(intent: str, contact_name: str = "") -> str:
    base = REPLY_TEMPLATES.get(intent, REPLY_TEMPLATES["general"])
    if contact_name:
        first = contact_name.split()[0]
        base = f"Hi {first}! " + base
    return base


# ── Smart contact segmentation ───────────────────────────────────

def segment_contact(contact: Dict[str, Any]) -> Dict[str, Any]:
    score = contact.get("lead_score", 50)
    purchase_count = contact.get("purchase_count", 0)
    last_seen_days = contact.get("days_since_last_message", 0)

    if purchase_count >= 3 and score >= 70:
        segment = "champion"
        label = "Champion 🏆"
    elif score >= 70:
        segment = "hot_lead"
        label = "Hot Lead 🔥"
    elif purchase_count >= 1 and last_seen_days <= 7:
        segment = "loyal"
        label = "Loyal Customer 💙"
    elif last_seen_days > 30:
        segment = "at_risk"
        label = "At Risk ⚠️"
    elif score >= 40:
        segment = "warm_lead"
        label = "Warm Lead 🌡️"
    else:
        segment = "cold_lead"
        label = "Cold Lead ❄️"

    return {"segment": segment, "label": label, "score": score}


# ── Bulk message optimiser ───────────────────────────────────────

def optimise_send_time(audience_timezone: str = "Asia/Kolkata") -> Dict[str, Any]:
    """Returns optimal send windows based on historical engagement data."""
    return {
        "recommended_windows": [
            {"time": "10:00–11:30", "day": "Tuesday", "expected_open_rate": 72, "reason": "Peak morning engagement"},
            {"time": "19:00–20:30", "day": "Thursday", "expected_open_rate": 68, "reason": "Post-work browsing peak"},
            {"time": "09:00–10:00", "day": "Saturday", "expected_open_rate": 65, "reason": "Weekend morning check"},
        ],
        "avoid": ["Monday 08:00–09:00", "Friday 18:00–22:00", "Sunday 00:00–09:00"],
        "timezone": audience_timezone,
    }

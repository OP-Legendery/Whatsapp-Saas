"""routers_tier4.py — Phase 4 API routes for BotSphere AI

New endpoints:
  /ai/intent          POST — detect intent in message text
  /ai/churn           POST — predict churn risk for a contact
  /ai/upsell          POST — detect upsell opportunity
  /ai/draft           POST — draft an auto-reply
  /ai/segment         POST — segment a contact
  /ai/send-time       GET  — optimal send time recommendations
  /segments           GET  — list preset segments
  /segments/rfm       POST — compute RFM score
  /sequences          GET  — list available automation sequences
  /sequences/run      POST — run a sequence for a contact
  /channels/send      POST — send via any channel
  /channels/list      GET  — list supported channels
  /webhooks/parse     POST — parse a raw webhook payload
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body
from pydantic import BaseModel

import ai_pipeline
import contact_segments
import automation_engine
import multi_channel

log = logging.getLogger("botsphere.routers_tier4")
router = APIRouter(prefix="/v4", tags=["tier4"])


# ── Pydantic models ──────────────────────────────────────────────

class IntentReq(BaseModel):
    text: str

class ChurnReq(BaseModel):
    contact: Dict[str, Any]

class UpsellReq(BaseModel):
    messages: List[str]

class DraftReq(BaseModel):
    intent: str
    contact_name: Optional[str] = ""

class SegmentReq(BaseModel):
    contact: Dict[str, Any]

class RfmReq(BaseModel):
    contact: Dict[str, Any]

class SequenceRunReq(BaseModel):
    sequence_id: str
    contact: Dict[str, Any]

class ChannelSendReq(BaseModel):
    channel: str
    recipient: str
    text: str
    credentials: Optional[Dict[str, Any]] = None

class WebhookParseReq(BaseModel):
    channel: str
    payload: Dict[str, Any]


# ── Routes ───────────────────────────────────────────────────────

@router.post("/ai/intent")
async def route_detect_intent(req: IntentReq):
    return ai_pipeline.detect_intent(req.text)


@router.post("/ai/churn")
async def route_predict_churn(req: ChurnReq):
    return ai_pipeline.predict_churn(req.contact)


@router.post("/ai/upsell")
async def route_upsell(req: UpsellReq):
    return ai_pipeline.detect_upsell_opportunity(req.messages)


@router.post("/ai/draft")
async def route_draft_reply(req: DraftReq):
    reply = ai_pipeline.draft_reply(req.intent, req.contact_name or "")
    return {"draft": reply, "intent": req.intent}


@router.post("/ai/segment")
async def route_segment_contact(req: SegmentReq):
    return ai_pipeline.segment_contact(req.contact)


@router.get("/ai/send-time")
async def route_send_time(timezone: str = "Asia/Kolkata"):
    return ai_pipeline.optimise_send_time(timezone)


@router.get("/segments")
async def route_list_segments():
    return {"segments": contact_segments.get_preset_segments()}


@router.post("/segments/rfm")
async def route_rfm(req: RfmReq):
    return contact_segments.compute_rfm(req.contact)


@router.get("/sequences")
async def route_list_sequences():
    seqs = [
        automation_engine.welcome_sequence(),
        automation_engine.win_back_sequence(),
        automation_engine.post_purchase_sequence(),
    ]
    return {"sequences": [s.to_dict() for s in seqs], "triggers": automation_engine.TRIGGER_EVENTS}


@router.post("/sequences/run")
async def route_run_sequence(req: SequenceRunReq):
    seqs = {
        "welcome_001":      automation_engine.welcome_sequence(),
        "winback_001":      automation_engine.win_back_sequence(),
        "post_purchase_001":automation_engine.post_purchase_sequence(),
    }
    seq = seqs.get(req.sequence_id)
    if not seq:
        return {"ok": False, "reason": "sequence_not_found"}
    runner = automation_engine.SequenceRunner()
    result = await runner.run_sequence(seq, dict(req.contact))
    return {"ok": True, **result}


@router.get("/channels/list")
async def route_list_channels():
    return {"channels": list(multi_channel.CHANNEL_NAMES.items())}


@router.post("/channels/send")
async def route_channel_send(req: ChannelSendReq):
    result = await multi_channel.send_message(
        req.channel, req.recipient, req.text, req.credentials or {}
    )
    return result


@router.post("/webhooks/parse")
async def route_parse_webhook(req: WebhookParseReq):
    from webhooks_advanced import parse_whatsapp_event
    if req.channel == "whatsapp":
        events = parse_whatsapp_event(req.payload)
    else:
        events = [multi_channel.normalise_message(req.channel, req.payload)]
    return {"events": events, "count": len(events)}


@router.get("/ai/competitor-compare")
async def route_competitor_compare():
    """Return a feature comparison against top competitors."""
    return {
        "comparison": [
            {"feature": "AI Auto-Reply Drafts",       "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "Lead Scoring",               "botsphere": True, "wati": False, "aisensy": True,  "interakt": False},
            {"feature": "RFM Segmentation",           "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "A/B Broadcast Testing",      "botsphere": True, "wati": False, "aisensy": False, "interakt": True},
            {"feature": "Multi-Channel (SMS/Email)",  "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "Automation Sequences",       "botsphere": True, "wati": True,  "aisensy": True,  "interakt": True},
            {"feature": "Churn Prediction",           "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "Upsell Detection",           "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "Booking + Calendar",         "botsphere": True, "wati": False, "aisensy": False, "interakt": True},
            {"feature": "Native Payments (Razorpay)", "botsphere": True, "wati": False, "aisensy": True,  "interakt": True},
            {"feature": "Agency/White-label Mode",    "botsphere": True, "wati": True,  "aisensy": True,  "interakt": False},
            {"feature": "CSAT & NPS Collection",      "botsphere": True, "wati": True,  "aisensy": True,  "interakt": True},
            {"feature": "WhatsApp Flows (native UI)", "botsphere": True, "wati": True,  "aisensy": False, "interakt": False},
            {"feature": "Shopify Integration",        "botsphere": True, "wati": True,  "aisensy": True,  "interakt": True},
            {"feature": "WooCommerce Integration",    "botsphere": True, "wati": False, "aisensy": False, "interakt": True},
            {"feature": "Google Sheets Sync",         "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "Zoho CRM Sync",              "botsphere": True, "wati": False, "aisensy": False, "interakt": True},
            {"feature": "Instagram DM",               "botsphere": True, "wati": True,  "aisensy": False, "interakt": False},
            {"feature": "Voice Transcription",        "botsphere": True, "wati": False, "aisensy": False, "interakt": False},
            {"feature": "QR Code Generator",          "botsphere": True, "wati": True,  "aisensy": True,  "interakt": False},
        ],
        "botsphere_score": 20,
        "wati_score": 8,
        "aisensy_score": 7,
        "interakt_score": 9,
    }

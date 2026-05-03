"""routers_tier3.py — Tier 3 HTTP routers.

AI helpers, sentiment, language routing, voice transcription, FAQ trainer,
flow analytics, A/B broadcast, and advanced analytics.

Mounted from ``main.py`` via ``app.include_router(routers_tier3.router)``.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, File, Form, UploadFile
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from utils import require_admin

import ab_broadcast as ab
import ai_suggestions as ai
import analytics_advanced as aa
import faq_trainer as faq
import flow_analytics as fa
import language_detection as lang
import sentiment_analysis as sa
import voice_transcription as vt

router = APIRouter()


# ═══════════════════════════════════════════════════════
# AI helpers
# ═══════════════════════════════════════════════════════

class SuggestBody(BaseModel):
    conversation_id: str
    n: int = 3


class SummariseBody(BaseModel):
    conversation_id: str
    lines: int = 2


class BroadcastCopyBody(BaseModel):
    instruction: str
    tone: str = "friendly"
    max_chars: int = 320


@router.post("/ai/suggest")
async def ai_suggest(body: SuggestBody, _=Depends(require_admin)):
    return await ai.suggest_replies(body.conversation_id, body.n)


@router.post("/ai/summarise")
async def ai_summarise(body: SummariseBody, _=Depends(require_admin)):
    return await ai.summarise_conversation(body.conversation_id, body.lines)


@router.post("/ai/broadcast-copy")
async def ai_broadcast_copy(body: BroadcastCopyBody,
                            _=Depends(require_admin)):
    return await ai.draft_broadcast(body.instruction, body.tone,
                                    body.max_chars)


# ═══════════════════════════════════════════════════════
# Sentiment
# ═══════════════════════════════════════════════════════

class SentimentBody(BaseModel):
    phone_number_id: str
    conversation_id: str
    message_id: str
    body: str


@router.post("/sentiment/analyse")
async def sentiment_analyse(body: SentimentBody, _=Depends(require_admin)):
    return await sa.analyse_message(body.phone_number_id, body.conversation_id,
                                    body.message_id, body.body)


@router.get("/sentiment/flags")
async def sentiment_flags(phone_number_id: str,
                          unresolved_only: bool = True,
                          limit: int = 200,
                          _=Depends(require_admin)):
    return {"flags": await sa.list_flags(phone_number_id,
                                         unresolved_only, limit)}


@router.post("/sentiment/flags/{flag_id}/resolve")
async def sentiment_resolve(flag_id: str, _=Depends(require_admin)):
    return await sa.resolve_flag(flag_id)


# ═══════════════════════════════════════════════════════
# Language detection / routing
# ═══════════════════════════════════════════════════════

class DetectBody(BaseModel):
    text: str


class LangRouteBody(BaseModel):
    phone_number_id: str
    lang: str
    flow_id: Optional[str] = None
    agent_id: Optional[str] = None


@router.post("/language/detect")
async def lang_detect(body: DetectBody, _=Depends(require_admin)):
    return {"lang": lang.detect_language(body.text)}


@router.post("/language/routes")
async def lang_set_route(body: LangRouteBody, _=Depends(require_admin)):
    return await lang.set_language_route(body.phone_number_id, body.lang,
                                         body.flow_id, body.agent_id)


@router.get("/language/routes")
async def lang_list_routes(phone_number_id: str,
                           _=Depends(require_admin)):
    return {"routes": await lang.list_language_routes(phone_number_id)}


@router.post("/language/resolve")
async def lang_resolve(phone_number_id: str = Body(..., embed=True),
                       text: str = Body(..., embed=True),
                       _=Depends(require_admin)):
    return await lang.resolve_route(phone_number_id, text)


# ═══════════════════════════════════════════════════════
# Voice transcription
# ═══════════════════════════════════════════════════════

class TranscribeMessageBody(BaseModel):
    message_id: str
    media_id: str
    phone_number_id: str
    access_token: str


@router.post("/voice/transcribe")
async def voice_transcribe(body: TranscribeMessageBody,
                           _=Depends(require_admin)):
    return await vt.transcribe_message(body.message_id, body.media_id,
                                       body.phone_number_id,
                                       body.access_token)


@router.post("/voice/transcribe-bytes")
async def voice_transcribe_bytes(file: UploadFile = File(...),
                                 _=Depends(require_admin)):
    data = await file.read()
    return await vt.transcribe_bytes(data, file.filename or "voice.ogg")


@router.get("/voice/transcript/{message_id}")
async def voice_get(message_id: str, _=Depends(require_admin)):
    return await vt.get_transcript(message_id) or {"ok": False}


# ═══════════════════════════════════════════════════════
# FAQ trainer
# ═══════════════════════════════════════════════════════

@router.post("/faq/documents")
async def faq_ingest(phone_number_id: str = Form(...),
                     file: UploadFile = File(...),
                     _=Depends(require_admin)):
    data = await file.read()
    return await faq.ingest_document(phone_number_id, file.filename or "doc",
                                     data, file.content_type or "")


@router.get("/faq/documents")
async def faq_list(phone_number_id: str, _=Depends(require_admin)):
    return {"docs": await faq.list_documents(phone_number_id)}


@router.delete("/faq/documents/{doc_id}")
async def faq_delete(doc_id: str, _=Depends(require_admin)):
    return await faq.delete_document(doc_id)


class FAQQueryBody(BaseModel):
    phone_number_id: str
    question: str


@router.post("/faq/ask")
async def faq_ask(body: FAQQueryBody, _=Depends(require_admin)):
    return await faq.answer_question(body.phone_number_id, body.question)


# ═══════════════════════════════════════════════════════
# Flow analytics
# ═══════════════════════════════════════════════════════

class FlowEventBody(BaseModel):
    flow_id: str
    node_id: str
    phone_number_id: str
    user_phone: str
    event_type: str
    variant: Optional[str] = None


@router.post("/flows/events")
async def flow_record_event(body: FlowEventBody, _=Depends(require_admin)):
    await fa.record_event(body.flow_id, body.node_id, body.phone_number_id,
                          body.user_phone, body.event_type, body.variant)
    return {"ok": True}


@router.get("/flows/{flow_id}/summary")
async def flow_summary(flow_id: str, days: int = 30,
                       _=Depends(require_admin)):
    return await fa.flow_summary(flow_id, days)


@router.get("/flows/{flow_id}/ab")
async def flow_ab(flow_id: str, node_id: str, days: int = 30,
                  _=Depends(require_admin)):
    return await fa.ab_results(flow_id, node_id, days)


# ═══════════════════════════════════════════════════════
# A/B broadcast
# ═══════════════════════════════════════════════════════

class AbCreateBody(BaseModel):
    phone_number_id: str
    name: str
    variants: List[Dict[str, Any]]


class AbAssignBody(BaseModel):
    ab_id: str
    user_phone: str


class AbOutcomeBody(BaseModel):
    ab_id: str
    user_phone: str
    event: str


@router.post("/broadcasts/ab")
async def ab_create(body: AbCreateBody, _=Depends(require_admin)):
    return await ab.create_ab(body.phone_number_id, body.name, body.variants)


@router.post("/broadcasts/ab/assign")
async def ab_assign(body: AbAssignBody, _=Depends(require_admin)):
    return await ab.assign(body.ab_id, body.user_phone)


@router.post("/broadcasts/ab/outcome")
async def ab_outcome(body: AbOutcomeBody, _=Depends(require_admin)):
    return await ab.record_outcome(body.ab_id, body.user_phone, body.event)


@router.get("/broadcasts/ab/{ab_id}")
async def ab_get_results(ab_id: str, _=Depends(require_admin)):
    return await ab.results(ab_id)


# ═══════════════════════════════════════════════════════
# Advanced analytics
#
# Note: ``main.py`` already exposes ``/analytics/*`` endpoints backed by
# ``analytics_engine``. The routes below expose the richer aggregations
# provided by ``analytics_advanced`` under distinct paths so both layers
# coexist without shadowing each other.
# ═══════════════════════════════════════════════════════

@router.get("/analytics/realtime")
async def analytics_realtime(phone_number_id: str,
                             _=Depends(require_admin)):
    return await aa.realtime_snapshot(phone_number_id)


@router.get("/analytics/revenue-advanced")
async def analytics_revenue_adv(phone_number_id: str, days: int = 30,
                                _=Depends(require_admin)):
    return await aa.revenue(phone_number_id, days)


@router.get("/analytics/agents-advanced")
async def analytics_agents_adv(phone_number_id: str, days: int = 30,
                               _=Depends(require_admin)):
    return await aa.agent_performance(phone_number_id, days)


@router.get("/analytics/campaign-roi")
async def analytics_campaign_roi(phone_number_id: str, broadcast_id: str,
                                 _=Depends(require_admin)):
    return await aa.campaign_roi(phone_number_id, broadcast_id)


@router.get("/analytics/contact-growth")
async def analytics_contact_growth(phone_number_id: str, days: int = 30,
                                   _=Depends(require_admin)):
    return await aa.contact_growth(phone_number_id, days)


class CsvExportBody(BaseModel):
    rows: List[Dict[str, Any]]
    columns: Optional[List[str]] = None


@router.post("/analytics/export-csv", response_class=PlainTextResponse)
async def analytics_csv(body: CsvExportBody, _=Depends(require_admin)):
    return aa.rows_to_csv(body.rows, body.columns)

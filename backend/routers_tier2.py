"""routers_tier2.py — Tier 2 HTTP routers.

Agent inbox improvements, business hours, canned replies, RBAC audit log,
retry queue, and WhatsApp-style message preview.

Mounted from ``main.py`` via ``app.include_router(routers_tier2.router)``.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends
from pydantic import BaseModel

from utils import require_admin

import agent_routing as ar
import business_hours as bh
import canned_replies as cr
import inbox_extensions as ix
import message_status as ms
import rbac
import retry_queue as rq

router = APIRouter()


# ═══════════════════════════════════════════════════════
# Agents / Teams / Routing
# ═══════════════════════════════════════════════════════

class AgentCreate(BaseModel):
    phone_number_id: str
    name: str
    email: str = ""
    role: str = "agent"
    team_id: Optional[str] = None


class AgentUpdate(BaseModel):
    updates: Dict[str, Any]


class TeamCreate(BaseModel):
    phone_number_id: str
    name: str


class AssignBody(BaseModel):
    conversation_id: str
    agent_id: str
    reason: str = "manual"


class RoundRobinBody(BaseModel):
    phone_number_id: str
    conversation_id: str
    team_id: Optional[str] = None


class RoutingRuleCreate(BaseModel):
    phone_number_id: str
    name: str
    keywords: List[str]
    agent_id: Optional[str] = None
    team_id: Optional[str] = None
    priority: int = 0


@router.post("/agents")
async def create_agent(body: AgentCreate, _=Depends(require_admin)):
    return await ar.create_agent(
        body.phone_number_id, body.name, body.email, body.role, body.team_id,
    )


@router.get("/agents")
async def list_agents(phone_number_id: str, active_only: bool = True,
                      _=Depends(require_admin)):
    return {"agents": await ar.list_agents(phone_number_id, active_only)}


@router.patch("/agents/{agent_id}")
async def update_agent(agent_id: str, body: AgentUpdate,
                       _=Depends(require_admin)):
    return await ar.update_agent(agent_id, body.updates)


@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, _=Depends(require_admin)):
    return await ar.delete_agent(agent_id)


@router.get("/agents/load")
async def agent_load(phone_number_id: str, _=Depends(require_admin)):
    return {"rows": await ar.get_agent_load(phone_number_id)}


@router.post("/teams")
async def create_team(body: TeamCreate, _=Depends(require_admin)):
    return await ar.create_team(body.phone_number_id, body.name)


@router.get("/teams")
async def list_teams(phone_number_id: str, _=Depends(require_admin)):
    return {"teams": await ar.list_teams(phone_number_id)}


@router.delete("/teams/{team_id}")
async def delete_team(team_id: str, _=Depends(require_admin)):
    return await ar.delete_team(team_id)


@router.post("/conversations/assign")
async def assign_conversation(body: AssignBody, _=Depends(require_admin)):
    return await ar.assign_conversation(
        body.conversation_id, body.agent_id, body.reason,
    )


@router.post("/conversations/unassign")
async def unassign_conversation(conversation_id: str = Body(..., embed=True),
                                _=Depends(require_admin)):
    return await ar.unassign_conversation(conversation_id)


@router.post("/conversations/round-robin")
async def round_robin(body: RoundRobinBody, _=Depends(require_admin)):
    return await ar.round_robin_assign(
        body.phone_number_id, body.conversation_id, body.team_id,
    )


@router.post("/routing-rules")
async def create_routing_rule(body: RoutingRuleCreate,
                              _=Depends(require_admin)):
    return await ar.create_routing_rule(
        phone_number_id=body.phone_number_id, name=body.name,
        keywords=body.keywords, agent_id=body.agent_id,
        team_id=body.team_id, priority=body.priority,
    )


@router.get("/routing-rules")
async def list_routing_rules(phone_number_id: str,
                             _=Depends(require_admin)):
    return {"rules": await ar.list_routing_rules(phone_number_id)}


@router.delete("/routing-rules/{rule_id}")
async def delete_routing_rule(rule_id: str, _=Depends(require_admin)):
    return await ar.delete_routing_rule(rule_id)


# ═══════════════════════════════════════════════════════
# Canned replies
# ═══════════════════════════════════════════════════════

class CannedCreate(BaseModel):
    phone_number_id: str
    shortcut: str
    body: str
    owner_type: str = "account"
    owner_id: str = ""
    tags: Optional[List[str]] = None


class CannedUpdate(BaseModel):
    updates: Dict[str, Any]


class CannedResolve(BaseModel):
    phone_number_id: str
    shortcut: str
    variables: Dict[str, Any] = {}
    agent_id: Optional[str] = None
    team_id: Optional[str] = None


@router.post("/canned-replies")
async def create_canned(body: CannedCreate, _=Depends(require_admin)):
    return await cr.create_reply(
        body.phone_number_id, body.shortcut, body.body,
        body.owner_type, body.owner_id, body.tags,
    )


@router.get("/canned-replies")
async def list_canned(phone_number_id: str,
                      agent_id: Optional[str] = None,
                      team_id: Optional[str] = None,
                      search: Optional[str] = None,
                      _=Depends(require_admin)):
    return {"replies": await cr.list_replies(
        phone_number_id, agent_id, team_id, search,
    )}


@router.patch("/canned-replies/{reply_id}")
async def update_canned(reply_id: str, body: CannedUpdate,
                        _=Depends(require_admin)):
    return await cr.update_reply(reply_id, body.updates)


@router.delete("/canned-replies/{reply_id}")
async def delete_canned(reply_id: str, _=Depends(require_admin)):
    return await cr.delete_reply(reply_id)


@router.post("/canned-replies/resolve")
async def resolve_canned(body: CannedResolve, _=Depends(require_admin)):
    return await cr.resolve_shortcut(
        body.phone_number_id, body.shortcut, body.variables,
        body.agent_id, body.team_id,
    )


# ═══════════════════════════════════════════════════════
# Business hours / Holidays
# ═══════════════════════════════════════════════════════

class HoursBody(BaseModel):
    phone_number_id: str
    timezone_name: str = "Asia/Kolkata"
    weekly: Dict[str, List[List[str]]]
    away_message: str = ""


class HolidayBody(BaseModel):
    phone_number_id: str
    date: str
    name: str = ""


@router.post("/business-hours")
async def set_hours(body: HoursBody, _=Depends(require_admin)):
    return await bh.set_hours(
        body.phone_number_id, body.timezone_name,
        body.weekly, body.away_message,
    )


@router.get("/business-hours")
async def get_hours(phone_number_id: str, _=Depends(require_admin)):
    return {"hours": await bh.get_hours(phone_number_id)}


@router.post("/holidays")
async def add_holiday(body: HolidayBody, _=Depends(require_admin)):
    return await bh.add_holiday(body.phone_number_id, body.date, body.name)


@router.delete("/holidays")
async def remove_holiday(phone_number_id: str, date: str,
                         _=Depends(require_admin)):
    return await bh.remove_holiday(phone_number_id, date)


@router.get("/holidays")
async def list_holidays(phone_number_id: str, _=Depends(require_admin)):
    return {"holidays": await bh.list_holidays(phone_number_id)}


@router.get("/business-hours/is-open")
async def is_open(phone_number_id: str, _=Depends(require_admin)):
    return {"open": await bh.is_open(phone_number_id)}


# ═══════════════════════════════════════════════════════
# Inbox extensions (notes, typing, labels)
# ═══════════════════════════════════════════════════════

class InternalNoteBody(BaseModel):
    phone_number_id: str
    conversation_id: str
    agent_id: str
    note: str


class TypingBody(BaseModel):
    phone_number_id: str
    conversation_id: str
    agent_id: str
    typing: bool = True


class ReadBody(BaseModel):
    conversation_id: str
    agent_id: str


class LabelCreate(BaseModel):
    phone_number_id: str
    name: str
    color: str = "#6366f1"


class ConvLabelBody(BaseModel):
    conversation_id: str
    label_id: str


@router.post("/inbox/notes")
async def add_note(body: InternalNoteBody, _=Depends(require_admin)):
    return await ix.add_internal_note(
        body.phone_number_id, body.conversation_id,
        body.agent_id, body.note,
    )


@router.get("/inbox/notes")
async def list_notes(conversation_id: str, limit: int = 100,
                     _=Depends(require_admin)):
    return {"notes": await ix.list_internal_notes(conversation_id, limit)}


@router.post("/inbox/typing")
async def set_typing(body: TypingBody, _=Depends(require_admin)):
    return await ix.set_agent_typing(
        body.phone_number_id, body.conversation_id,
        body.agent_id, body.typing,
    )


@router.get("/inbox/presence")
async def get_presence(conversation_id: str, _=Depends(require_admin)):
    return await ix.get_conversation_presence(conversation_id)


@router.post("/inbox/mark-read")
async def mark_read(body: ReadBody, _=Depends(require_admin)):
    return await ix.mark_conversation_read(body.conversation_id, body.agent_id)


@router.post("/labels")
async def create_label(body: LabelCreate, _=Depends(require_admin)):
    return await ix.create_label(body.phone_number_id, body.name, body.color)


@router.get("/labels")
async def list_labels(phone_number_id: str, _=Depends(require_admin)):
    return {"labels": await ix.list_labels(phone_number_id)}


@router.delete("/labels/{label_id}")
async def delete_label(label_id: str, _=Depends(require_admin)):
    return await ix.delete_label(label_id)


@router.post("/conversations/labels")
async def add_conv_label(body: ConvLabelBody, _=Depends(require_admin)):
    return await ix.add_conversation_label(body.conversation_id, body.label_id)


@router.delete("/conversations/labels")
async def remove_conv_label(conversation_id: str, label_id: str,
                            _=Depends(require_admin)):
    return await ix.remove_conversation_label(conversation_id, label_id)


@router.get("/conversations/labels")
async def get_conv_labels(conversation_id: str, _=Depends(require_admin)):
    return {"labels": await ix.get_conversation_labels(conversation_id)}


# ═══════════════════════════════════════════════════════
# RBAC / Audit
# ═══════════════════════════════════════════════════════

@router.get("/audit")
async def audit_log(phone_number_id: str,
                    limit: int = 200,
                    actor_agent_id: Optional[str] = None,
                    _=Depends(require_admin)):
    return {"entries": await rbac.list_audit(
        phone_number_id, limit=limit, actor_agent_id=actor_agent_id,
    )}


# ═══════════════════════════════════════════════════════
# Retry queue / Delivery
# ═══════════════════════════════════════════════════════

@router.get("/messages/failed")
async def list_failed(phone_number_id: str, limit: int = 100,
                      _=Depends(require_admin)):
    return {"messages": await rq.list_failed(phone_number_id, limit)}


@router.post("/messages/{message_id}/retry")
async def manual_retry(message_id: str, _=Depends(require_admin)):
    return await rq.manual_retry(message_id)


@router.get("/delivery/summary")
async def delivery_summary(phone_number_id: str, days: int = 30,
                           _=Depends(require_admin)):
    return await rq.delivery_summary(phone_number_id, days)


# ═══════════════════════════════════════════════════════
# Message preview (WhatsApp-style rendering)
# ═══════════════════════════════════════════════════════

class PreviewBody(BaseModel):
    body: str
    variables: Dict[str, Any] = {}
    header: str = ""
    footer: str = ""
    buttons: Optional[List[str]] = None


@router.post("/preview")
async def render_preview(body: PreviewBody, _=Depends(require_admin)):
    return {"preview": ms.render_preview(
        body.body, body.variables, body.header, body.footer, body.buttons,
    )}

"""public_chat.py — Public chat-with-business shareable link

Each tenant gets a public URL like:
   https://app.example.com/chat/<org_slug>

A visitor opens it without authentication, types a message, and the
session shows up in the tenant's Agent Inbox. Visitors can long-poll
for replies. No signup, no friction.

This is a meaningful differentiator over Wati/AiSensy/Interakt — none
of them ship a hosted public chat widget out of the box.

Endpoints:
  GET  /public/chat/{org_slug}              — discover the org's chat config
  POST /public/chat/{org_slug}/start        — { name, email? } → { session_id }
  POST /public/chat/{session_id}/message    — visitor → CRM
  GET  /public/chat/{session_id}/messages?since=<ts>  — long-poll
  POST /public/chat/{session_id}/close

CORS is left open on /public/* — that's the whole point of a public widget.
"""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field

from models import db

logger = logging.getLogger(__name__)

orgs_col           = db["organisations"]
public_sessions    = db["public_chat_sessions"]
public_messages    = db["public_chat_messages"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ─── pydantic schemas ─────────────────────────────────────────────


class StartBody(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    email: Optional[EmailStr] = None
    initial_message: Optional[str] = Field(default=None, max_length=4000)


class MessageBody(BaseModel):
    text: str = Field(..., min_length=1, max_length=4000)


router = APIRouter(prefix="/public/chat", tags=["public-chat"])


# ─── endpoints ────────────────────────────────────────────────────


@router.get("/{org_slug}")
async def get_chat_config(org_slug: str) -> Dict[str, Any]:
    """Return the org's chat widget config for the visitor's <head>:
    name, brand colour, welcome message. Exposes nothing sensitive."""
    org = await orgs_col.find_one({"slug": org_slug})
    if not org:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "workspace not found")
    return {
        "org_slug":         org["slug"],
        "org_name":         org.get("name", "Customer Support"),
        "welcome_message":  org.get("public_welcome", f"Hi 👋 We're {org.get('name', 'here')}. How can we help?"),
        "brand_colour":     org.get("brand_colour", "#6366f1"),
        "logo_url":         org.get("logo_url"),
    }


@router.post("/{org_slug}/start")
async def start_session(org_slug: str, body: StartBody) -> Dict[str, Any]:
    org = await orgs_col.find_one({"slug": org_slug})
    if not org:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "workspace not found")

    session_id = secrets.token_urlsafe(16)
    doc = {
        "session_id": session_id,
        "org_id": org["org_id"],
        "org_slug": org_slug,
        "visitor_name": body.name,
        "visitor_email": body.email,
        "started_at": _now(),
        "last_activity": _now(),
        "status": "open",
    }
    await public_sessions.insert_one(doc)

    if body.initial_message:
        await public_messages.insert_one({
            "session_id": session_id,
            "org_id": org["org_id"],
            "direction": "in",  # visitor → business
            "text": body.initial_message,
            "created_at": _now(),
        })

    return {
        "session_id": session_id,
        "welcome_message": org.get("public_welcome", f"Welcome to {org['name']}!"),
    }


@router.post("/{session_id}/message")
async def post_visitor_message(session_id: str, body: MessageBody) -> Dict[str, Any]:
    sess = await public_sessions.find_one({"session_id": session_id})
    if not sess:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "session not found")
    if sess.get("status") == "closed":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "session is closed")

    msg = {
        "session_id": session_id,
        "org_id":     sess["org_id"],
        "direction":  "in",
        "text":       body.text,
        "created_at": _now(),
    }
    res = await public_messages.insert_one(msg)
    msg["_id"] = str(res.inserted_id) if hasattr(res, "inserted_id") else None

    await public_sessions.update_one(
        {"session_id": session_id},
        {"$set": {"last_activity": _now()}},
    )
    return {"ok": True, "message_id": msg.get("_id"), "created_at": msg["created_at"].isoformat()}


@router.get("/{session_id}/messages")
async def list_messages(session_id: str, since: Optional[str] = Query(default=None)) -> Dict[str, Any]:
    sess = await public_sessions.find_one({"session_id": session_id})
    if not sess:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "session not found")

    query: Dict[str, Any] = {"session_id": session_id}
    if since:
        try:
            ts = datetime.fromisoformat(since.replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            query["created_at"] = {"$gt": ts}
        except ValueError:
            pass

    out: List[Dict[str, Any]] = []
    async for m in public_messages.find(query).sort("created_at", 1):
        out.append({
            "direction": m["direction"],
            "text":      m["text"],
            "created_at": m["created_at"].isoformat() if isinstance(m.get("created_at"), datetime) else m.get("created_at"),
        })
    return {
        "session_id": session_id,
        "status":     sess.get("status", "open"),
        "messages":   out,
    }


@router.post("/{session_id}/close")
async def close_session(session_id: str) -> Dict[str, Any]:
    res = await public_sessions.update_one(
        {"session_id": session_id},
        {"$set": {"status": "closed", "closed_at": _now()}},
    )
    if not res.matched_count:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "session not found")
    return {"ok": True}


def register(app) -> None:
    app.include_router(router)
    logger.info("[public_chat] registered /public/chat/* routes")

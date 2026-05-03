"""
Tier 4 Router: AI Pipeline, LLM settings, suggestions, and analytics.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from auth import UserContext, get_current_user
from models import get_database

router = APIRouter(prefix="/api/v1/ai", tags=["Tier 4 - AI"])


class IntentDetectionRequest(BaseModel):
    message: str
    contact_id: Optional[str] = None


class AIReplyRequest(BaseModel):
    message: str
    contact_id: Optional[str] = None
    intent: Optional[dict] = None


@router.post("/detect-intent")
async def detect_intent(
    req: IntentDetectionRequest,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Detect intent from a message."""
    from ai_pipeline import detect_intent

    result = await detect_intent(
        org_id=user.org_id,
        contact_id=req.contact_id or "",
        message=req.message,
    )
    return result


@router.post("/generate-reply")
async def generate_reply(
    req: AIReplyRequest,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Generate an AI-powered reply."""
    from ai_pipeline import generate_ai_response, detect_intent

    intent = req.intent
    if not intent:
        intent = await detect_intent(
            org_id=user.org_id,
            contact_id=req.contact_id or "",
            message=req.message,
        )

    response = await generate_ai_response(
        org_id=user.org_id,
        contact_id=req.contact_id or "",
        intent=intent,
        message=req.message,
    )

    if response:
        return {"response": response, "intent": intent}
    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to generate reply")


@router.get("/suggestions/{contact_id}")
async def get_suggestions(
    contact_id: str,
    context: Optional[str] = None,
    count: int = 3,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get AI suggestions for a contact."""
    from llm_bridge import generate_suggestions

    if context:
        suggestions = await generate_suggestions(context, count=count)
        return {"suggestions": suggestions}

    db = get_database()
    cursor = db.messages.find(
        {
            "org_id": user.org_id,
            "$or": [{"from_phone": contact_id}, {"to_phone": contact_id}],
        }
    ).sort("created_at", -1).limit(20)

    messages = await cursor.to_list(length=20)
    messages.reverse()

    history_text = "\n".join([m.get("content", "") for m in messages if m.get("content")])

    suggestions = await generate_suggestions(history_text, count=count)
    return {"suggestions": suggestions}


@router.get("/providers")
async def list_providers(user: UserContext = Depends(get_current_user)) -> dict:
    """List available AI providers and their status."""
    from llm_bridge import LLMProvider

    return {
        "providers": [
            {"id": p.value, "name": p.name}
            for p in LLMProvider
        ],
        "current": __import__("llm_bridge", fromlist=["_llm_config"])._llm_config.provider,
    }


@router.get("/analytics/conversations")
async def conversation_analytics(
    days: int = 7,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get conversation analytics."""
    import os
    from datetime import timedelta

    days = min(days, 90)
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    db = get_database()

    pipeline = [
        {
            "$match": {
                "org_id": user.org_id,
                "created_at": {"$gte": start_date},
            }
        },
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"},
                },
                "total_messages": {"$sum": 1},
                "inbound": {
                    "$sum": {"$cond": [{"$eq": ["$direction", "inbound"]}, 1, 0]},
                },
                "outbound": {
                    "$sum": {"$cond": [{"$eq": ["$direction", "outbound"]}, 1, 0]},
                },
            }
        },
        {"$sort": {"_id": 1}},
    ]

    cursor = db.messages.aggregate(pipeline)
    results = await cursor.to_list(length=days)

    total_messages = sum(r["total_messages"] for r in results)
    total_inbound = sum(r["inbound"] for r in results)
    total_outbound = sum(r["outbound"] for r in results)

    return {
        "period_days": days,
        "start_date": start_date.isoformat(),
        "total_messages": total_messages,
        "total_inbound": total_inbound,
        "total_outbound": total_outbound,
        "daily_breakdown": results,
    }


@router.get("/analytics/contacts")
async def contact_analytics(
    days: int = 30,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get contact engagement analytics."""
    from datetime import timedelta

    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    db = get_database()

    active_contacts = await db.contacts.count_documents(
        {
            "org_id": user.org_id,
            "updated_at": {"$gte": start_date},
        }
    )

    high_score = await db.contacts.count_documents(
        {"org_id": user.org_id, "score": {"$gte": 50}}
    )

    at_risk = await db.contacts.count_documents(
        {"org_id": user.org_id, "tags": "at_risk"}
    )

    opted_in = await db.contacts.count_documents(
        {"org_id": user.org_id, "opted_in": True}
    )

    return {
        "period_days": days,
        "active_contacts": active_contacts,
        "high_score_contacts": high_score,
        "at_risk_contacts": at_risk,
        "opted_in_contacts": opted_in,
    }


@router.post("/ai-suggestions")
async def save_ai_suggestion(
    contact_id: str,
    suggestion: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Save an AI suggestion for a contact."""
    import uuid

    db = get_database()
    suggestion_id = str(uuid.uuid4())

    doc = {
        "org_id": user.org_id,
        "suggestion_id": suggestion_id,
        "contact_id": contact_id,
        "suggestion": suggestion,
        "created_at": datetime.now(timezone.utc),
        "used": False,
    }

    await db.ai_suggestions.insert_one(doc)
    return {"suggestion_id": suggestion_id}


@router.get("/ai-suggestions/{contact_id}")
async def get_saved_suggestions(
    contact_id: str,
    limit: int = 20,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """Get saved AI suggestions for a contact."""
    db = get_database()
    cursor = db.ai_suggestions.find(
        {"org_id": user.org_id, "contact_id": contact_id}
    ).sort("created_at", -1).limit(limit)

    suggestions = await cursor.to_list(length=limit)
    for s in suggestions:
        s.pop("_id", None)
    return suggestions

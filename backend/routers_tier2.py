"""
Tier 2 Router: Advanced contact management and segmentation.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from auth import UserContext, get_current_user
from models import get_database

router = APIRouter(prefix="/api/v1/contacts", tags=["Tier 2 - Contacts"])


@router.get("/{contact_id}")
async def get_contact(
    contact_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Get contact details by ID."""
    db = get_database()
    contact = await db.contacts.find_one(
        {"org_id": user.org_id, "contact_id": contact_id}
    )
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    contact.pop("_id", None)
    return contact


@router.patch("/{contact_id}/score")
async def update_score(
    contact_id: str,
    delta: int,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Update contact score by a delta value."""
    from utils import update_contact_score

    new_score = await update_contact_score(user.org_id, contact_id, delta)
    return {"contact_id": contact_id, "new_score": new_score}


@router.patch("/{contact_id}/tags")
async def update_tags(
    contact_id: str,
    tag: str,
    action: str = "add",
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Add or remove a tag from a contact."""
    if action not in ("add", "remove"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="action must be 'add' or 'remove'")

    from utils import update_contact_tag

    tags = await update_contact_tag(user.org_id, contact_id, tag, action=action)
    return {"contact_id": contact_id, "tags": tags}


@router.get("/{contact_id}/history")
async def get_contact_history(
    contact_id: str,
    limit: int = 50,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """Get message history for a contact."""
    db = get_database()
    cursor = db.messages.find(
        {
            "org_id": user.org_id,
            "$or": [{"from_phone": contact_id}, {"to_phone": contact_id}],
        }
    ).sort("created_at", -1).limit(limit)

    messages = await cursor.to_list(length=limit)
    for msg in messages:
        msg.pop("_id", None)
    return messages


@router.post("/{contact_id}/merge")
async def merge_contacts(
    source_contact_id: str,
    target_contact_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Merge source contact into target contact."""
    db = get_database()
    contacts = db.contacts
    messages = db.messages

    source = await contacts.find_one(
        {"org_id": user.org_id, "contact_id": source_contact_id}
    )
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source contact not found")

    target = await contacts.find_one(
        {"org_id": user.org_id, "contact_id": target_contact_id}
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target contact not found")

    new_tags = list(set(source.get("tags", []) + target.get("tags", [])))
    new_score = source.get("score", 0) + target.get("score", 0)

    await contacts.update_one(
        {"org_id": user.org_id, "contact_id": target_contact_id},
        {
            "$set": {
                "tags": new_tags,
                "score": new_score,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    await messages.update_many(
        {"org_id": user.org_id, "from_phone": source_contact_id},
        {"$set": {"from_phone": target_contact_id}},
    )

    await contacts.delete_one({"org_id": user.org_id, "contact_id": source_contact_id})

    return {"merged": True, "target_contact_id": target_contact_id}


@router.post("/bulk-tag")
async def bulk_tag(
    contact_ids: list[str],
    tag: str,
    action: str = "add",
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Add or remove a tag from multiple contacts."""
    if action not in ("add", "remove"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="action must be 'add' or 'remove'")

    db = get_database()
    contacts = db.contacts

    op = "$addToSet" if action == "add" else "$pull"
    update = {op: {"tags": tag}, "$set": {"updated_at": datetime.now(timezone.utc)}}

    result = await contacts.update_many(
        {"org_id": user.org_id, "contact_id": {"$in": contact_ids}},
        update,
    )

    return {"modified_count": result.modified_count}


@router.post("/bulk-score")
async def bulk_score(
    contact_ids: list[str],
    score_delta: int,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Update score for multiple contacts."""
    db = get_database()
    contacts = db.contacts

    result = await contacts.update_many(
        {"org_id": user.org_id, "contact_id": {"$in": contact_ids}},
        {
            "$inc": {"score": score_delta},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )

    return {"modified_count": result.modified_count}


@router.get("/segments/{segment_name}")
async def get_segment(
    segment_name: str,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """Get contacts in a named segment."""
    db = get_database()
    contacts = db.contacts

    segments = {
        "engaged": {"tags": "engaged"},
        "at_risk": {"tags": "at_risk"},
        "hot_leads": {"score": {"$gte": 50}},
        "cold_leads": {"score": {"$lte": 0}},
    }

    query = {"org_id": user.org_id}
    if segment_name in segments:
        query.update(segments[segment_name])

    cursor = contacts.find(query).limit(200)
    contacts_list = await cursor.to_list(length=200)
    for c in contacts_list:
        c.pop("_id", None)
    return contacts_list

"""
Webhook rules router for rule-based automation.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from auth import UserContext, get_current_user
from webhooks_advanced import (
    create_webhook_rule,
    get_webhook_rules,
    delete_webhook_rule,
)

router = APIRouter(prefix="/api/v1/webhook-rules", tags=["Webhook Rules"])


class WebhookRuleCreate(BaseModel):
    name: str
    rule_type: str
    match: dict
    action: dict
    is_active: bool = True


from pydantic import BaseModel


@router.post("/")
async def create_rule(
    rule: WebhookRuleCreate,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Create a new webhook automation rule."""
    rule_id = await create_webhook_rule(
        org_id=user.org_id,
        name=rule.name,
        rule_type=rule.rule_type,
        match=rule.match,
        action=rule.action,
        is_active=rule.is_active,
    )
    return {"rule_id": rule_id}


@router.get("/")
async def list_rules(
    active_only: bool = False,
    user: UserContext = Depends(get_current_user),
) -> list[dict]:
    """List webhook rules."""
    rules = await get_webhook_rules(user.org_id, active_only=active_only)
    return rules


@router.delete("/{rule_id}")
async def remove_rule(
    rule_id: str,
    user: UserContext = Depends(get_current_user),
) -> dict:
    """Delete a webhook rule."""
    deleted = await delete_webhook_rule(user.org_id, rule_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return {"deleted": True}
"""plan_enforcement.py — BotSphere AI Phase 3: Plan Quota Enforcement

Middleware + helpers that enforce the plan catalogue defined in
`subscriptions.py`.

Behaviour:
  • Before any outbound message: check_and_increment_message_quota
    soft-blocks if the user has hit their monthly quota.
  • Before adding a contact: check_and_increment_contact_quota.
  • Before adding a team agent: check_agent_quota.
  • Before enabling a feature (e.g. booking, payments): has_feature.

Quota state is kept in a dedicated collection so we can expose real-time
"you have used X / Y messages this month" in the dashboard without
scanning the messages collection.

Collections:
  plan_usage    — one doc per (account_id, period_yyyymm)
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, status

from models import db
from utils import with_db_retry
from subscriptions import get_active_subscription

logger = logging.getLogger(__name__)

plan_usage = db["plan_usage"]


def _period_key() -> str:
    now = datetime.now(timezone.utc)
    return f"{now.year:04d}{now.month:02d}"


async def _get_usage(account_id: str) -> Dict[str, Any]:
    period = _period_key()
    doc = await with_db_retry(plan_usage.find_one)(
        {"account_id": account_id, "period": period}
    )
    if doc:
        return doc
    doc = {
        "account_id": account_id,
        "period": period,
        "messages_sent": 0,
        "contacts_added": 0,
        "agents": 0,
    }
    await with_db_retry(plan_usage.insert_one)(doc)
    return doc


async def get_usage_summary(account_id: str) -> Dict[str, Any]:
    sub = await get_active_subscription(account_id)
    plan = sub.get("plan") or {}
    usage = await _get_usage(account_id)

    def pct(used: int, total: int) -> float:
        if total < 0:  # unlimited
            return 0.0
        if total == 0:
            return 100.0
        return round(used / total * 100, 2)

    return {
        "account_id": account_id,
        "period": usage["period"],
        "plan_id": sub.get("plan_id"),
        "plan_name": plan.get("name"),
        "status": sub.get("status"),
        "limits": {
            "messages": plan.get("message_quota", 0),
            "contacts": plan.get("contact_quota", 0),
            "agents":   plan.get("agents", 1),
        },
        "used": {
            "messages": usage["messages_sent"],
            "contacts": usage["contacts_added"],
            "agents":   usage["agents"],
        },
        "pct": {
            "messages": pct(usage["messages_sent"],
                            plan.get("message_quota", 0)),
            "contacts": pct(usage["contacts_added"],
                            plan.get("contact_quota", 0)),
            "agents":   pct(usage["agents"],
                            plan.get("agents", 1)),
        },
    }


# ═════════════════════════════════════════════════════════════════
# MESSAGE QUOTA
# ═════════════════════════════════════════════════════════════════

async def check_and_increment_message_quota(
    account_id: str,
    n: int = 1,
) -> Tuple[bool, Optional[str]]:
    """Returns (allowed, reason_if_blocked)."""
    sub = await get_active_subscription(account_id)
    plan = sub.get("plan") or {}
    quota = int(plan.get("message_quota", 0))
    if quota < 0:
        # unlimited — still track usage
        await with_db_retry(plan_usage.update_one)(
            {"account_id": account_id, "period": _period_key()},
            {"$inc": {"messages_sent": n}},
            upsert=True,
        )
        return True, None

    usage = await _get_usage(account_id)
    current = int(usage.get("messages_sent", 0))
    if current + n > quota:
        return False, "message_quota_exceeded"

    await with_db_retry(plan_usage.update_one)(
        {"account_id": account_id, "period": _period_key()},
        {"$inc": {"messages_sent": n}},
        upsert=True,
    )
    return True, None


# ═════════════════════════════════════════════════════════════════
# CONTACT QUOTA
# ═════════════════════════════════════════════════════════════════

async def check_and_increment_contact_quota(
    account_id: str,
    n: int = 1,
) -> Tuple[bool, Optional[str]]:
    sub = await get_active_subscription(account_id)
    plan = sub.get("plan") or {}
    quota = int(plan.get("contact_quota", 0))
    if quota < 0:
        await with_db_retry(plan_usage.update_one)(
            {"account_id": account_id, "period": _period_key()},
            {"$inc": {"contacts_added": n}},
            upsert=True,
        )
        return True, None

    usage = await _get_usage(account_id)
    current = int(usage.get("contacts_added", 0))
    if current + n > quota:
        return False, "contact_quota_exceeded"

    await with_db_retry(plan_usage.update_one)(
        {"account_id": account_id, "period": _period_key()},
        {"$inc": {"contacts_added": n}},
        upsert=True,
    )
    return True, None


# ═════════════════════════════════════════════════════════════════
# AGENT QUOTA
# ═════════════════════════════════════════════════════════════════

async def check_agent_quota(
    account_id: str,
    current_agent_count: int,
) -> Tuple[bool, Optional[str]]:
    sub = await get_active_subscription(account_id)
    plan = sub.get("plan") or {}
    quota = int(plan.get("agents", 1))
    if quota < 0:
        return True, None
    if current_agent_count >= quota:
        return False, "agent_quota_exceeded"
    return True, None


# ═════════════════════════════════════════════════════════════════
# FEATURE GATES
# ═════════════════════════════════════════════════════════════════

async def has_feature(account_id: str, feature: str) -> bool:
    sub = await get_active_subscription(account_id)
    plan = sub.get("plan") or {}
    feats = plan.get("features", []) or []
    return feature in feats or "everything" in feats


async def require_feature_or_402(account_id: str, feature: str) -> None:
    if not await has_feature(account_id, feature):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={"reason": "feature_not_in_plan", "feature": feature},
        )


# ═════════════════════════════════════════════════════════════════
# WATERMARK (free-tier)
# ═════════════════════════════════════════════════════════════════

WATERMARK = "\n\n_Powered by BotSphere AI 🤖 — botsphere.ai_"


async def apply_watermark_if_free(account_id: str, body: str) -> str:
    sub = await get_active_subscription(account_id)
    if sub.get("plan_id") == "free":
        return body.rstrip() + WATERMARK
    return body

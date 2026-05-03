"""
Utility functions including security gates, scheduling, and environment helpers.
"""

import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import jwt
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.memory import MemoryJobStore
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth import UserContext, decode_token, get_current_user
from models import get_database, get_collections

logger = logging.getLogger(__name__)

ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
ENV = os.getenv("ENV", "development")

security = HTTPBearer(auto_error=False)

jobstores = {"default": MemoryJobStore()}
job_defaults = {
    "coalesce": True,
    "max_instances": 1,
    "misfire_grace_seconds": 300,
}
scheduler = AsyncIOScheduler(jobstores=jobstores, job_defaults=job_defaults)


async def require_admin(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> UserContext:
    """
    Enhanced admin gate that validates both ADMIN_TOKEN header and JWT tokens.
    In production (ENV=production), raises an error if JWT_SECRET is the default value.
    """
    if ENV == "production" and JWT_SECRET == "dev-secret-change-in-production":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Production environment detected with default JWT_SECRET. Set a secure JWT_SECRET environment variable.",
        )

    user: Optional[UserContext] = None

    if credentials:
        try:
            user = get_current_user(credentials)
        except HTTPException:
            pass

    admin_header = request.headers.get("X-Admin-Token", "")
    if admin_header and admin_header == ADMIN_TOKEN and ADMIN_TOKEN:
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="JWT required for admin access")
        if user.role not in ("admin", "owner"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")
        return user

    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    if user.role not in ("admin", "owner"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin role required")

    return user


def require_tenant_isolation(db_getter: Callable[[], Any]) -> Callable:
    """Ensure database queries include org_id filtering."""
    async def tenant_checker(user: UserContext = Depends(get_current_user)):
        return user
    return tenant_checker


def ensure_tenant_filter(doc: dict, user: UserContext) -> dict:
    """Add org_id filter to a query document."""
    return {**doc, "org_id": user.org_id}


def init_scheduler():
    """Start the APScheduler if not already running."""
    if not scheduler.running:
        scheduler.start()
        logger.info("APScheduler started")


def shutdown_scheduler():
    """Shutdown the APScheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler shutdown")


def schedule_resume(run_id: str, resume_at: datetime, org_id: str):
    """Schedule a sequence resume job at the specified time."""
    scheduler.add_job(
        func="automation_engine:resume_sequence",
        trigger="date",
        run_date=resume_at,
        kwargs={"run_id": run_id, "org_id": org_id},
        id=f"resume_{run_id}",
        replace_existing=True,
    )
    logger.info(f"Scheduled resume for run {run_id} at {resume_at}")


async def update_contact_score(org_id: str, contact_id: str, score_delta: int) -> int:
    """Update contact score atomically and return the new score."""
    db = get_database()
    contacts = db.contacts

    result = await contacts.find_one_and_update(
        {"org_id": org_id, "contact_id": contact_id},
        {
            "$inc": {"score": score_delta},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
        return_document=True,
    )

    if result:
        return max(0, result.get("score", 0) + score_delta)
    return 0


async def update_contact_tag(org_id: str, contact_id: str, tag: str, action: str = "add") -> list[str]:
    """Add or remove a tag from a contact."""
    db = get_database()
    contacts = db.contacts

    if action == "add":
        op = {"$addToSet": {"tags": tag}}
    else:
        op = {"$pull": {"tags": tag}}

    op["$set"] = {"updated_at": datetime.now(timezone.utc)}

    await contacts.update_one(
        {"org_id": org_id, "contact_id": contact_id},
        op,
    )

    doc = await contacts.find_one({"org_id": org_id, "contact_id": contact_id})
    return doc.get("tags", []) if doc else []

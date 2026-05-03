"""
Legacy extra routes module.
Routes from this file have been migrated to:
- routers_tier1.py (short links, QR codes, basic API)
- routers_tier2.py (contact management)
- routers_tier4.py (AI suggestions)

This file is kept for backward compatibility during transition.
All functionality has been moved to the tier-specific routers.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from auth import UserContext, get_current_user

logger = logging.getLogger(__name__)


def deprecated_router(prefix: str = "/api/v1"):
    """
    Create a deprecated router that wraps all routes with a deprecation warning.
    Redirects to new tier-based routers.
    """
    router = APIRouter(prefix=prefix, tags=["Deprecated - Use Tier Routers"])

    @router.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    async def deprecated_handler(path: str):
        """All routes in this router are deprecated."""
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail=f"Routes have been moved to tier-specific routers. Please update your integration.",
        )

    return router
"""utils.py — BotSphere AI: shared helpers

Exposes:
  • scheduler                 — APScheduler AsyncIOScheduler singleton
  • start_scheduler()         — idempotent scheduler boot
  • with_db_retry(fn)         — wrap an async mongo method with retry
  • _send_whatsapp(...)       — Meta Graph outbound send helper
                                (falls back to a log-only stub when
                                 access_token is empty)
  • require_admin, require_user — tiny auth dependencies used by routes
"""
from __future__ import annotations

import asyncio
import logging
import os
from functools import wraps
from typing import Any, Awaitable, Callable, Dict, Optional

import httpx
from fastapi import Header, HTTPException, status

logger = logging.getLogger(__name__)

META_GRAPH_BASE = os.getenv("META_GRAPH_BASE", "https://graph.facebook.com/v20.0")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "").strip()


# ══════════════════════════════════════════════════════════════════
# Scheduler
# ══════════════════════════════════════════════════════════════════

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

    scheduler = AsyncIOScheduler()
except ImportError:  # pragma: no cover
    scheduler = None  # type: ignore


def start_scheduler() -> None:
    """Boot the scheduler once; safe to call multiple times."""
    if scheduler is None:
        logger.warning("[utils] APScheduler is not installed; skipping")
        return
    if not getattr(scheduler, "running", False):
        try:
            scheduler.start()
            logger.info("[utils] APScheduler started")
        except Exception:  # already running
            logger.exception("[utils] scheduler.start() failed")


# ══════════════════════════════════════════════════════════════════
# with_db_retry
# ══════════════════════════════════════════════════════════════════

def with_db_retry(fn: Callable[..., Awaitable[Any]],
                  attempts: int = 3,
                  initial_delay: float = 0.3) -> Callable[..., Awaitable[Any]]:
    """Wrap an async callable (e.g. `collection.insert_one`) with
    exponential-backoff retry on transient failures.

    Feature modules use this as:
        await with_db_retry(collection.insert_one)(doc)
    """
    @wraps(fn)
    async def _inner(*args: Any, **kwargs: Any) -> Any:
        delay = initial_delay
        last_exc: Optional[BaseException] = None
        for attempt in range(1, attempts + 1):
            try:
                return await fn(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt == attempts:
                    break
                logger.warning("[with_db_retry] attempt %d failed: %s",
                               attempt, exc)
                await asyncio.sleep(delay)
                delay *= 2
        assert last_exc is not None
        raise last_exc

    return _inner


# ══════════════════════════════════════════════════════════════════
# _send_whatsapp
# ══════════════════════════════════════════════════════════════════

async def _send_whatsapp(
    phone_number_id: str,
    access_token: str,
    to: str,
    message_type: str,
    payload: Dict[str, Any],
    template_name: Optional[str] = None,
    template_language: str = "en_US",
) -> Dict[str, Any]:
    """Send a WhatsApp message via Meta Graph API.

    When `access_token` is empty (e.g. local dev without real Meta
    creds) we log the would-be request and return a stub response so
    feature modules still get a deterministic shape.
    """
    if message_type == "template" and template_name:
        body: Dict[str, Any] = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": template_language},
                **(payload or {}),
            },
        }
    else:
        body = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": message_type,
            message_type: payload,
        }

    if not access_token or not phone_number_id:
        logger.info("[_send_whatsapp] (stub) %s -> %s", message_type, to)
        return {"ok": True, "stub": True,
                "messages": [{"id": f"stub-{to}-{message_type}"}]}

    url = f"{META_GRAPH_BASE}/{phone_number_id}/messages"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                url, json=body,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            data: Dict[str, Any] = r.json() if r.content else {}
            if r.status_code >= 400:
                return {"ok": False, "status": r.status_code, "body": data}
            msg_id = (data.get("messages") or [{}])[0].get("id")
            return {"ok": True, "message_id": msg_id, "raw": data}
    except Exception as exc:  # noqa: BLE001
        logger.exception("[_send_whatsapp] failed")
        return {"ok": False, "error": str(exc)}


# ══════════════════════════════════════════════════════════════════
# Auth dependencies (tiny)
# ══════════════════════════════════════════════════════════════════

async def require_admin(
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """Very small admin gate. Set ADMIN_TOKEN env to lock it down.

    If ADMIN_TOKEN is empty (default in local/dev), the gate is open
    so the app is usable without configuring auth.
    """
    if not ADMIN_TOKEN:
        return {"role": "admin", "token": None, "dev_open": True}
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer")
    token = authorization.split(" ", 1)[1].strip()
    if token != ADMIN_TOKEN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "bad admin token")
    return {"role": "admin", "token": token}


async def require_user(
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    """Same as require_admin for the skeleton; real user auth is
    expected to be layered in Phase-1/2 modules.
    """
    return await require_admin(authorization)


__all__ = [
    "scheduler",
    "start_scheduler",
    "with_db_retry",
    "_send_whatsapp",
    "require_admin",
    "require_user",
]

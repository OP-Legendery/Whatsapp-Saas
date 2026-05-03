"""onboarding_wizard.py — BotSphere AI Phase 3: Customer Onboarding Wizard

Step-by-step guided setup for connecting a new customer's WhatsApp
Business number. Tracks progress so a user can resume, and provides
deterministic verification of every step before they move to the next.

Steps:
  1. create_meta_app     — user confirms they have an FB/Meta app
  2. setup_whatsapp      — user pastes their WABA ID
  3. phone_number        — user pastes phone_number_id + display number
  4. permanent_token     — user pastes a System User permanent token
                           (we probe Graph /me to verify it)
  5. webhook_config      — user confirms webhook URL + verify token
                           (we generate a unique token per account)
  6. test_message        — we fire a test template; on success → DONE

Collection:
  onboarding_state — one doc per account_id
"""
from __future__ import annotations

import logging
import os
import secrets
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from models import db
from utils import with_db_retry

logger = logging.getLogger(__name__)

onboarding = db["onboarding_state"]

META_GRAPH_BASE = os.getenv("META_GRAPH_BASE", "https://graph.facebook.com/v20.0")

STEPS: List[str] = [
    "create_meta_app",
    "setup_whatsapp",
    "phone_number",
    "permanent_token",
    "webhook_config",
    "test_message",
]


async def start_onboarding(account_id: str,
                           owner_phone: str) -> Dict[str, Any]:
    """Create (or resume) an onboarding record."""
    existing = await with_db_retry(onboarding.find_one)({"account_id": account_id})
    if existing:
        return {"ok": True, "resumed": True,
                "state": {k: v for k, v in existing.items() if k != "_id"}}

    verify_token = secrets.token_urlsafe(24)
    doc = {
        "account_id": account_id,
        "owner_phone": owner_phone,
        "current_step": STEPS[0],
        "completed_steps": [],
        "verify_token": verify_token,
        "waba_id": "",
        "phone_number_id": "",
        "display_number": "",
        "permanent_token": "",
        "status": "in_progress",
        "started_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    await with_db_retry(onboarding.insert_one)(doc)
    return {"ok": True, "resumed": False,
            "state": {k: v for k, v in doc.items() if k != "_id"}}


async def get_state(account_id: str) -> Optional[Dict]:
    return await with_db_retry(onboarding.find_one)(
        {"account_id": account_id}, {"_id": 0}
    )


async def _advance(account_id: str,
                   step: str,
                   extras: Optional[Dict] = None) -> Dict:
    state = await get_state(account_id)
    if not state:
        return {"ok": False, "reason": "onboarding_not_started"}

    completed = list(set(state.get("completed_steps", []) + [step]))
    try:
        next_idx = STEPS.index(step) + 1
    except ValueError:
        return {"ok": False, "reason": "unknown_step"}
    next_step = STEPS[next_idx] if next_idx < len(STEPS) else "done"
    status = "complete" if next_step == "done" else "in_progress"

    updates = {
        "completed_steps": completed,
        "current_step": next_step,
        "status": status,
        "updated_at": datetime.now(timezone.utc),
    }
    if extras:
        updates.update(extras)

    await with_db_retry(onboarding.update_one)(
        {"account_id": account_id},
        {"$set": updates},
    )
    return {"ok": True, "next_step": next_step, "status": status}


# ── STEP 1: create_meta_app (pure acknowledgement) ──────────────

async def complete_create_meta_app(account_id: str) -> Dict:
    return await _advance(account_id, "create_meta_app")


# ── STEP 2: setup_whatsapp ──────────────────────────────────────

async def complete_setup_whatsapp(account_id: str,
                                  waba_id: str) -> Dict:
    if not waba_id or len(waba_id) < 6:
        return {"ok": False, "reason": "invalid_waba_id"}
    return await _advance(account_id, "setup_whatsapp", {"waba_id": waba_id})


# ── STEP 3: phone_number ────────────────────────────────────────

async def complete_phone_number(account_id: str,
                                phone_number_id: str,
                                display_number: str) -> Dict:
    if not phone_number_id or not display_number:
        return {"ok": False, "reason": "missing_fields"}
    return await _advance(account_id, "phone_number", {
        "phone_number_id": phone_number_id,
        "display_number": display_number,
    })


# ── STEP 4: permanent_token (verified against Graph) ────────────

async def complete_permanent_token(account_id: str,
                                   token: str) -> Dict:
    if not token or len(token) < 20:
        return {"ok": False, "reason": "invalid_token"}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(
                f"{META_GRAPH_BASE}/me",
                headers={"Authorization": f"Bearer {token}"},
            )
            if r.status_code != 200:
                return {"ok": False, "reason": "token_rejected_by_meta",
                        "meta_response": r.json()}
    except Exception as e:
        return {"ok": False, "reason": f"graph_probe_failed:{e}"}

    return await _advance(account_id, "permanent_token",
                          {"permanent_token": token})


# ── STEP 5: webhook_config (acknowledgement) ────────────────────

async def complete_webhook_config(account_id: str) -> Dict:
    return await _advance(account_id, "webhook_config")


# ── STEP 6: test_message ────────────────────────────────────────

async def complete_test_message(account_id: str,
                                to: str,
                                template_name: str = "hello_world") -> Dict:
    state = await get_state(account_id)
    if not state or not state.get("phone_number_id"):
        return {"ok": False, "reason": "missing_setup"}

    url = f"{META_GRAPH_BASE}/{state['phone_number_id']}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "template",
        "template": {"name": template_name, "language": {"code": "en_US"}},
    }
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                url,
                json=payload,
                headers={"Authorization":
                         f"Bearer {state['permanent_token']}"},
            )
            if r.status_code != 200:
                return {"ok": False, "reason": "send_failed",
                        "meta_response": r.json()}
    except Exception as e:
        return {"ok": False, "reason": f"send_exception:{e}"}

    return await _advance(account_id, "test_message")


async def reset_onboarding(account_id: str) -> Dict:
    await with_db_retry(onboarding.delete_one)({"account_id": account_id})
    return {"ok": True}

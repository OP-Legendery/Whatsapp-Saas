"""google_calendar_sync.py — BotSphere AI Phase 4: Booking sync to Google Calendar
 
When a booking is confirmed (via `booking_engine`), create a matching
event in the customer's configured Google Calendar. Prevents double-
booking on both sides (BotSphere + calendar) and bounces cancellations.
 
Auth: same service account JSON as google_sheets_sync (domain-wide
delegated or invited to a dedicated calendar).
 
Collections:
  calendar_links  {link_id, phone_number_id, calendar_id, scope,
                   active, created_at}
  calendar_events {event_id, booking_id, gcal_event_id, status,
                   created_at}
"""
from __future__ import annotations
 
import base64
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
links_col  = db["calendar_links"]
events_col = db["calendar_events"]
 
SA_ENV = os.getenv("GOOGLE_SHEETS_SA_JSON", "")  # reuse same SA
 
 
def _load_sa() -> Optional[Dict]:
    if not SA_ENV:
        return None
    try:
        if SA_ENV.startswith("{"):
            return json.loads(SA_ENV)
        return json.loads(base64.b64decode(SA_ENV).decode())
    except Exception:
        return None
 
 
async def _access_token() -> Optional[str]:
    sa = _load_sa()
    if not sa:
        return None
    try:
        from google.oauth2 import service_account  # type: ignore
        from google.auth.transport.requests import Request  # type: ignore
        creds = service_account.Credentials.from_service_account_info(
            sa, scopes=["https://www.googleapis.com/auth/calendar"],
        )
        creds.refresh(Request())
        return creds.token
    except Exception:
        logger.exception("google-auth bad or missing")
        return None
 
 
# ═════════════════════════════════════════════════════════════════
# LINK MANAGEMENT
# ═════════════════════════════════════════════════════════════════
 
async def link_calendar(phone_number_id: str,
                        calendar_id: str,
                        scope: str = "all") -> Dict:
    lid = str(uuid.uuid4())
    await with_db_retry(links_col.insert_one)({
        "link_id": lid,
        "phone_number_id": phone_number_id,
        "calendar_id": calendar_id,
        "scope": scope,
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "link_id": lid}
 
 
async def list_links(phone_number_id: str) -> List[Dict]:
    cur = links_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("created_at", -1)
    return await with_db_retry(cur.to_list)(length=50)
 
 
async def unlink_calendar(link_id: str) -> Dict:
    res = await with_db_retry(links_col.update_one)(
        {"link_id": link_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
# ═════════════════════════════════════════════════════════════════
# EVENT CRUD
# ═════════════════════════════════════════════════════════════════
 
async def _active_link(phone_number_id: str) -> Optional[Dict]:
    return await with_db_retry(links_col.find_one)(
        {"phone_number_id": phone_number_id, "active": True}
    )
 
 
async def push_event(phone_number_id: str,
                     booking: Dict[str, Any]) -> Dict[str, Any]:
    """`booking` shape (from booking_engine):
      {booking_id, slot_start_iso, slot_end_iso, customer_name,
       customer_phone, notes?}"""
    link = await _active_link(phone_number_id)
    if not link:
        return {"ok": False, "reason": "no_calendar_link"}
    token = await _access_token()
    if not token:
        return {"ok": False, "reason": "no_google_credentials",
                "mock": True}
 
    event = {
        "summary": f"BotSphere booking — {booking.get('customer_name', 'Customer')}",
        "description": (
            f"Phone: {booking.get('customer_phone', '')}\n"
            f"Notes: {booking.get('notes', '')}"
        ),
        "start": {"dateTime": booking["slot_start_iso"]},
        "end":   {"dateTime": booking["slot_end_iso"]},
    }
    url = (f"https://www.googleapis.com/calendar/v3/calendars/"
           f"{link['calendar_id']}/events")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json=event,
            )
            if r.status_code >= 300:
                return {"ok": False, "reason": "gcal_error",
                        "status": r.status_code, "body": r.text[:300]}
            gcal = r.json()
            eid = str(uuid.uuid4())
            await with_db_retry(events_col.insert_one)({
                "event_id": eid,
                "booking_id": booking["booking_id"],
                "gcal_event_id": gcal.get("id"),
                "status": "confirmed",
                "created_at": datetime.now(timezone.utc),
            })
            return {"ok": True, "event_id": eid,
                    "gcal_event_id": gcal.get("id")}
    except Exception as e:
        logger.exception("gcal push failed")
        return {"ok": False, "reason": str(e)}
 
 
async def cancel_event(booking_id: str,
                       phone_number_id: str) -> Dict:
    link = await _active_link(phone_number_id)
    if not link:
        return {"ok": False, "reason": "no_calendar_link"}
    rec = await with_db_retry(events_col.find_one)(
        {"booking_id": booking_id}
    )
    if not rec or not rec.get("gcal_event_id"):
        return {"ok": False, "reason": "no_gcal_event"}
    token = await _access_token()
    if not token:
        return {"ok": False, "reason": "no_google_credentials"}
    url = (f"https://www.googleapis.com/calendar/v3/calendars/"
           f"{link['calendar_id']}/events/{rec['gcal_event_id']}")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.delete(
                url, headers={"Authorization": f"Bearer {token}"}
            )
            if r.status_code >= 300:
                return {"ok": False, "status": r.status_code}
            await with_db_retry(events_col.update_one)(
                {"_id": rec["_id"]},
                {"$set": {"status": "cancelled",
                          "cancelled_at": datetime.now(timezone.utc)}},
            )
            return {"ok": True}
    except Exception as e:
        return {"ok": False, "reason": str(e)}
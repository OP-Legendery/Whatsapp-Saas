"""booking_engine.py — BotSphere AI Phase 3: Appointment & Slot Engine

Lightweight slot-based booking system wired into WhatsApp flows.
Supports salons, clinics, coaching demos, restaurants, real-estate
site visits — every template that ends in "book an appointment".

Design:
  • A Calendar owns a weekly availability pattern (by weekday × time).
  • Slots are generated JIT from the pattern when we query availability
    for a given date range, then subtracted against existing Bookings.
  • Atomic booking uses a unique index on (calendar_id, slot_start) to
    prevent double-booking across concurrent webhook calls.
  • Confirmation messages are dispatched through meta_compliance.enqueue_message
    so consent + rate limits apply automatically.
  • If integrated with payments.py, a paid=True calendar will auto-confirm
    only after payment.captured event via the payment on_paid hook.

Collections:
  calendars             — availability patterns + metadata
  bookings              — every booking (pending/confirmed/cancelled)
"""
from __future__ import annotations

import logging
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Dict, List, Optional

from models import db
from utils import with_db_retry

try:
    from meta_compliance import enqueue_message  # type: ignore
    _HAS_QUEUE = True
except Exception:    # pragma: no cover
    _HAS_QUEUE = False

logger = logging.getLogger(__name__)

calendars = db["calendars"]
bookings  = db["bookings"]


async def ensure_indexes() -> None:
    """Call once at startup. Prevents double-booking."""
    try:
        await bookings.create_index(
            [("calendar_id", 1), ("slot_start_iso", 1)],
            unique=True,
            partialFilterExpression={
                "status": {"$in": ["pending", "confirmed"]}
            },
            name="uniq_active_slot",
        )
    except Exception:
        logger.exception("booking index creation failed (probably exists)")


# ═════════════════════════════════════════════════════════════════
# CALENDAR CRUD
# ═════════════════════════════════════════════════════════════════

async def create_calendar(
    phone_number_id: str,
    name: str,
    slot_minutes: int = 30,
    weekly_pattern: Optional[Dict[str, List[List[str]]]] = None,
    timezone_name: str = "Asia/Kolkata",
    requires_payment: bool = False,
    payment_amount_paise: int = 0,
) -> Dict[str, Any]:
    """
    weekly_pattern: {"mon": [["09:00","13:00"],["14:00","18:00"]], ...}
    Weekdays keyed: mon tue wed thu fri sat sun. Missing = closed.
    """
    weekly_pattern = weekly_pattern or {
        d: [["09:00", "13:00"], ["14:00", "18:00"]]
        for d in ("mon", "tue", "wed", "thu", "fri")
    }
    cal_id = str(uuid.uuid4())
    doc = {
        "calendar_id": cal_id,
        "phone_number_id": phone_number_id,
        "name": name,
        "slot_minutes": slot_minutes,
        "weekly_pattern": weekly_pattern,
        "timezone": timezone_name,
        "requires_payment": requires_payment,
        "payment_amount_paise": payment_amount_paise,
        "created_at": datetime.now(timezone.utc),
        "active": True,
    }
    await with_db_retry(calendars.insert_one)(doc)
    return {"ok": True, "calendar_id": cal_id}


async def get_calendar(calendar_id: str) -> Optional[Dict]:
    return await with_db_retry(calendars.find_one)(
        {"calendar_id": calendar_id}, {"_id": 0}
    )


async def list_calendars(phone_number_id: str) -> List[Dict]:
    cur = calendars.find({"phone_number_id": phone_number_id}, {"_id": 0})
    return await with_db_retry(cur.to_list)(length=100)


async def update_calendar(calendar_id: str,
                          updates: Dict[str, Any]) -> Dict:
    allowed = {"name", "slot_minutes", "weekly_pattern",
               "requires_payment", "payment_amount_paise", "active"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return {"ok": False, "reason": "no_allowed_fields"}
    res = await with_db_retry(calendars.update_one)(
        {"calendar_id": calendar_id},
        {"$set": filtered},
    )
    return {"ok": res.modified_count > 0}


# ═════════════════════════════════════════════════════════════════
# SLOT GENERATION
# ═════════════════════════════════════════════════════════════════

_WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def _enumerate_slots(cal: Dict, day: date) -> List[datetime]:
    key = _WEEKDAY_KEYS[day.weekday()]
    windows = cal["weekly_pattern"].get(key) or []
    minutes = int(cal["slot_minutes"])
    slots: List[datetime] = []
    for w in windows:
        if len(w) != 2:
            continue
        start_t = time.fromisoformat(w[0])
        end_t   = time.fromisoformat(w[1])
        cur = datetime.combine(day, start_t, tzinfo=timezone.utc)
        end = datetime.combine(day, end_t, tzinfo=timezone.utc)
        while cur + timedelta(minutes=minutes) <= end:
            slots.append(cur)
            cur += timedelta(minutes=minutes)
    return slots


async def get_availability(calendar_id: str,
                           from_date: str,
                           to_date: str) -> Dict[str, Any]:
    cal = await get_calendar(calendar_id)
    if not cal:
        return {"ok": False, "reason": "calendar_not_found"}

    d0 = date.fromisoformat(from_date)
    d1 = date.fromisoformat(to_date)
    if (d1 - d0).days < 0 or (d1 - d0).days > 60:
        return {"ok": False, "reason": "bad_date_range"}

    # fetch booked slots in range
    start_iso = d0.isoformat()
    end_iso = (d1 + timedelta(days=1)).isoformat()
    cur = bookings.find({
        "calendar_id": calendar_id,
        "slot_start_iso": {"$gte": start_iso, "$lt": end_iso},
        "status": {"$in": ["pending", "confirmed"]},
    })
    booked = await with_db_retry(cur.to_list)(length=2000)
    booked_set = {b["slot_start_iso"] for b in booked}

    days: List[Dict[str, Any]] = []
    d = d0
    while d <= d1:
        slots = _enumerate_slots(cal, d)
        slot_list = [
            {"start": s.isoformat(),
             "available": s.isoformat() not in booked_set}
            for s in slots
        ]
        days.append({"date": d.isoformat(), "slots": slot_list})
        d += timedelta(days=1)

    return {"ok": True, "calendar_id": calendar_id, "days": days}


# ═════════════════════════════════════════════════════════════════
# BOOKING (atomic, double-booking safe)
# ═════════════════════════════════════════════════════════════════

async def create_booking(
    calendar_id: str,
    user_phone: str,
    slot_start_iso: str,
    customer_name: str = "",
    notes: str = "",
    access_token: str = "",
) -> Dict[str, Any]:
    cal = await get_calendar(calendar_id)
    if not cal:
        return {"ok": False, "reason": "calendar_not_found"}
    if not cal.get("active", True):
        return {"ok": False, "reason": "calendar_inactive"}

    # slot validity check
    try:
        slot_dt = datetime.fromisoformat(slot_start_iso)
    except Exception:
        return {"ok": False, "reason": "bad_slot_iso"}
    if slot_dt < datetime.now(timezone.utc) - timedelta(minutes=1):
        return {"ok": False, "reason": "slot_in_past"}

    valid_slots = _enumerate_slots(cal, slot_dt.date())
    if not any(s.isoformat() == slot_start_iso for s in valid_slots):
        return {"ok": False, "reason": "slot_outside_pattern"}

    booking_id = str(uuid.uuid4())
    status = "pending" if cal.get("requires_payment") else "confirmed"
    doc = {
        "booking_id": booking_id,
        "calendar_id": calendar_id,
        "phone_number_id": cal["phone_number_id"],
        "user_phone": user_phone,
        "customer_name": customer_name,
        "notes": notes,
        "slot_start_iso": slot_start_iso,
        "slot_minutes": cal["slot_minutes"],
        "status": status,
        "payment_order_id": None,
        "created_at": datetime.now(timezone.utc),
    }

    try:
        await with_db_retry(bookings.insert_one)(doc)
    except Exception as e:
        # Unique-index violation => slot already taken
        if "E11000" in str(e) or "duplicate key" in str(e).lower():
            return {"ok": False, "reason": "slot_already_booked"}
        raise

    # If payment is required, create a payment link
    if cal.get("requires_payment") and cal.get("payment_amount_paise"):
        try:
            from payments import create_payment_link  # local import to avoid cycle
            pay = await create_payment_link(
                phone_number_id=cal["phone_number_id"],
                user_phone=user_phone,
                amount_paise=int(cal["payment_amount_paise"]),
                purpose="booking",
                description=f"{cal['name']} — {slot_start_iso}",
                metadata={"booking_id": booking_id,
                          "calendar_id": calendar_id},
                send_on_whatsapp=True,
                access_token=access_token,
            )
            if pay.get("ok"):
                await with_db_retry(bookings.update_one)(
                    {"booking_id": booking_id},
                    {"$set": {"payment_order_id": pay["order_id"]}},
                )
        except Exception:
            logger.exception("booking payment link creation failed")

    # Send WhatsApp confirmation for free bookings
    if status == "confirmed" and access_token and _HAS_QUEUE:
        try:
            await enqueue_message(
                phone_number_id=cal["phone_number_id"],
                access_token=access_token,
                to=user_phone,
                message_type="text",
                payload={"body":
                    f"✅ Booking confirmed!\n\n"
                    f"🗓 {slot_start_iso}\n"
                    f"⏱ {cal['slot_minutes']} min\n"
                    f"📍 {cal['name']}\n\n"
                    f"We'll send a reminder before your slot."},
                requires_consent=False,   # transactional
            )
        except Exception:
            logger.exception("booking confirm send failed")

    return {"ok": True, "booking_id": booking_id, "status": status}


async def cancel_booking(booking_id: str,
                         reason: str = "user_cancel") -> Dict:
    res = await with_db_retry(bookings.update_one)(
        {"booking_id": booking_id,
         "status": {"$in": ["pending", "confirmed"]}},
        {"$set": {"status": "cancelled",
                  "cancelled_at": datetime.now(timezone.utc),
                  "cancel_reason": reason}},
    )
    return {"ok": res.modified_count > 0}


async def list_bookings(phone_number_id: str,
                        calendar_id: Optional[str] = None,
                        status: Optional[str] = None,
                        limit: int = 200) -> List[Dict]:
    q: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if calendar_id:
        q["calendar_id"] = calendar_id
    if status:
        q["status"] = status
    cur = bookings.find(q, {"_id": 0}).sort("slot_start_iso", 1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)


# ═════════════════════════════════════════════════════════════════
# PAYMENT HOOK — call from payments.handle_razorpay_webhook
# ═════════════════════════════════════════════════════════════════

async def confirm_on_paid(order: Dict[str, Any]) -> None:
    """Called by payments.py after a payment succeeds."""
    meta = order.get("metadata") or {}
    booking_id = meta.get("booking_id")
    if not booking_id:
        return
    await with_db_retry(bookings.update_one)(
        {"booking_id": booking_id},
        {"$set": {"status": "confirmed",
                  "confirmed_at": datetime.now(timezone.utc)}},
    )


def register_with_payments() -> None:
    """Call once at startup if both modules are loaded."""
    try:
        from payments import register_on_paid
        register_on_paid(confirm_on_paid)
    except Exception:
        logger.exception("register_with_payments failed")

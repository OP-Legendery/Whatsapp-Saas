"""business_hours.py — BotSphere AI Phase 4: Hours + Holidays
 
Captures business open hours, holidays, and an auto-response to send
outside of them. Call `is_open(pid)` from your inbound webhook; if
closed and an auto_reply is configured, enqueue that reply *instead
of* running the bot.
 
Collections:
  business_hours     {phone_number_id, weekly, timezone_name,
                      auto_reply_closed, auto_reply_holiday,
                      updated_at}
  holidays           {phone_number_id, date (YYYY-MM-DD), label}
"""
from __future__ import annotations
 
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
try:
    from zoneinfo import ZoneInfo
except ImportError:  # py<3.9 fallback (shouldn't be used in modern envs)
    ZoneInfo = None  # type: ignore
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
bh_col        = db["business_hours"]
holidays_col  = db["holidays"]
 
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
 
 
async def set_hours(phone_number_id: str,
                    weekly: Dict[str, List[List[str]]],
                    timezone_name: str = "Asia/Kolkata",
                    auto_reply_closed: str = "",
                    auto_reply_holiday: str = "") -> Dict:
    """weekly: {"mon": [["09:00","18:00"]], "tue": [...], ...}
    Missing day = closed that day."""
    for d, windows in weekly.items():
        if d not in DAYS:
            return {"ok": False, "reason": f"bad_day:{d}"}
        for win in windows:
            if len(win) != 2:
                return {"ok": False, "reason": "bad_window"}
    await with_db_retry(bh_col.update_one)(
        {"phone_number_id": phone_number_id},
        {"$set": {
            "weekly": weekly,
            "timezone_name": timezone_name,
            "auto_reply_closed": auto_reply_closed,
            "auto_reply_holiday": auto_reply_holiday,
            "updated_at": datetime.now(timezone.utc),
        }},
        upsert=True,
    )
    return {"ok": True}
 
 
async def get_hours(phone_number_id: str) -> Optional[Dict]:
    return await with_db_retry(bh_col.find_one)(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    )
 
 
# ═════════════════════════════════════════════════════════════════
# HOLIDAYS
# ═════════════════════════════════════════════════════════════════
 
async def add_holiday(phone_number_id: str,
                      date: str,
                      label: str = "") -> Dict:
    await with_db_retry(holidays_col.update_one)(
        {"phone_number_id": phone_number_id, "date": date},
        {"$set": {"label": label,
                  "updated_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return {"ok": True}
 
 
async def remove_holiday(phone_number_id: str, date: str) -> Dict:
    res = await with_db_retry(holidays_col.delete_one)({
        "phone_number_id": phone_number_id, "date": date,
    })
    return {"ok": res.deleted_count > 0}
 
 
async def list_holidays(phone_number_id: str) -> List[Dict]:
    cur = holidays_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("date", 1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
async def is_holiday(phone_number_id: str,
                     when: Optional[datetime] = None) -> bool:
    when = when or datetime.now(timezone.utc)
    hours = await get_hours(phone_number_id)
    tzname = (hours or {}).get("timezone_name", "Asia/Kolkata")
    tz = ZoneInfo(tzname) if ZoneInfo else timezone.utc
    local = when.astimezone(tz)
    date = local.strftime("%Y-%m-%d")
    doc = await with_db_retry(holidays_col.find_one)({
        "phone_number_id": phone_number_id, "date": date,
    })
    return bool(doc)
 
 
# ═════════════════════════════════════════════════════════════════
# OPEN / CLOSED EVALUATION
# ═════════════════════════════════════════════════════════════════
 
async def is_open(phone_number_id: str,
                  when: Optional[datetime] = None) -> Dict:
    """Returns {'open': bool, 'reason': 'holiday'|'hours'|'no_config',
    'reply': <auto-reply body if closed>}."""
    when = when or datetime.now(timezone.utc)
    hours = await get_hours(phone_number_id)
    if not hours:
        return {"open": True, "reason": "no_config", "reply": ""}
 
    if await is_holiday(phone_number_id, when):
        return {"open": False, "reason": "holiday",
                "reply": hours.get("auto_reply_holiday", "")
                          or hours.get("auto_reply_closed", "")}
 
    tzname = hours.get("timezone_name", "Asia/Kolkata")
    tz = ZoneInfo(tzname) if ZoneInfo else timezone.utc
    local = when.astimezone(tz)
    dow = DAYS[local.weekday()]
    windows = hours.get("weekly", {}).get(dow, [])
    now_s = local.strftime("%H:%M")
    for start, end in windows:
        if start <= now_s <= end:
            return {"open": True, "reason": "hours", "reply": ""}
    return {"open": False, "reason": "hours",
            "reply": hours.get("auto_reply_closed", "")}
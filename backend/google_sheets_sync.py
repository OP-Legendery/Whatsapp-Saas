"""google_sheets_sync.py — BotSphere AI Phase 4: push new leads to Sheets
 
Append-only sync of contacts/leads into a Google Sheet. Uses a service
account JSON (GOOGLE_SHEETS_SA_JSON env var, base64 or plain). Falls
back to a no-op mock if the service account is not configured, so
the UI stays usable in dev.
 
Collections:
  sheet_targets   {target_id, phone_number_id, spreadsheet_id, sheet_name,
                   columns, active, created_at}
  sheet_sync_log  {log_id, target_id, row, ok, error, created_at}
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
 
targets_col  = db["sheet_targets"]
log_col      = db["sheet_sync_log"]
 
SA_ENV = os.getenv("GOOGLE_SHEETS_SA_JSON", "")
 
 
def _load_sa() -> Optional[Dict]:
    if not SA_ENV:
        return None
    try:
        if SA_ENV.startswith("{"):
            return json.loads(SA_ENV)
        return json.loads(base64.b64decode(SA_ENV).decode())
    except Exception:
        logger.exception("failed to parse GOOGLE_SHEETS_SA_JSON")
        return None
 
 
# ═════════════════════════════════════════════════════════════════
# TARGET CRUD
# ═════════════════════════════════════════════════════════════════
 
async def add_target(phone_number_id: str,
                     spreadsheet_id: str,
                     sheet_name: str = "Sheet1",
                     columns: Optional[List[str]] = None) -> Dict:
    tid = str(uuid.uuid4())
    await with_db_retry(targets_col.insert_one)({
        "target_id": tid,
        "phone_number_id": phone_number_id,
        "spreadsheet_id": spreadsheet_id,
        "sheet_name": sheet_name,
        "columns": columns or ["timestamp", "phone", "name", "email",
                               "source", "message"],
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "target_id": tid}
 
 
async def list_targets(phone_number_id: str) -> List[Dict]:
    cur = targets_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("created_at", -1)
    return await with_db_retry(cur.to_list)(length=50)
 
 
async def delete_target(target_id: str) -> Dict:
    res = await with_db_retry(targets_col.update_one)(
        {"target_id": target_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
# ═════════════════════════════════════════════════════════════════
# AUTH (service account JWT → access token)
# ═════════════════════════════════════════════════════════════════
 
async def _access_token() -> Optional[str]:
    sa = _load_sa()
    if not sa:
        return None
    try:
        # google-auth is optional; import lazily so the module works
        # without it (UI shows a "not configured" banner).
        from google.oauth2 import service_account  # type: ignore
        from google.auth.transport.requests import Request  # type: ignore
        creds = service_account.Credentials.from_service_account_info(
            sa,
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
        creds.refresh(Request())
        return creds.token
    except Exception:
        logger.exception("google-auth missing or bad SA")
        return None
 
 
# ═════════════════════════════════════════════════════════════════
# APPEND ROW
# ═════════════════════════════════════════════════════════════════
 
async def append_row(target_id: str, row: Dict[str, Any]) -> Dict:
    target = await with_db_retry(targets_col.find_one)(
        {"target_id": target_id, "active": True}
    )
    if not target:
        return {"ok": False, "reason": "target_not_found"}
    token = await _access_token()
    if not token:
        await with_db_retry(log_col.insert_one)({
            "log_id": str(uuid.uuid4()),
            "target_id": target_id,
            "row": row,
            "ok": False,
            "error": "no_auth",
            "created_at": datetime.now(timezone.utc),
        })
        return {"ok": False, "reason": "no_google_credentials",
                "mock": True}
 
    values = [[str(row.get(col, "")) for col in target["columns"]]]
    url = (f"https://sheets.googleapis.com/v4/spreadsheets/"
           f"{target['spreadsheet_id']}/values/"
           f"{target['sheet_name']}!A:Z:append?valueInputOption=RAW")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                url,
                headers={"Authorization": f"Bearer {token}"},
                json={"values": values},
            )
            ok = r.status_code < 300
            await with_db_retry(log_col.insert_one)({
                "log_id": str(uuid.uuid4()),
                "target_id": target_id,
                "row": row,
                "ok": ok,
                "error": "" if ok else r.text[:400],
                "created_at": datetime.now(timezone.utc),
            })
            return {"ok": ok, "status": r.status_code}
    except Exception as e:
        logger.exception("sheets append failed")
        return {"ok": False, "reason": str(e)}
 
 
async def sync_contact(phone_number_id: str,
                       contact: Dict[str, Any]) -> Dict:
    """Append a contact to every active target for this WABA."""
    cur = targets_col.find(
        {"phone_number_id": phone_number_id, "active": True}
    )
    targets = await with_db_retry(cur.to_list)(length=50)
    now = datetime.now(timezone.utc).isoformat()
    results = []
    for t in targets:
        r = await append_row(t["target_id"], {
            "timestamp": now,
            "phone": contact.get("phone", ""),
            "name":  contact.get("name", ""),
            "email": contact.get("email", ""),
            "source": contact.get("source", "whatsapp"),
            "message": contact.get("message", ""),
        })
        results.append({"target_id": t["target_id"], **r})
    return {"ok": True, "results": results}
"""zoho_crm_sync.py — BotSphere AI Phase 4: Zoho CRM connector
 
Push BotSphere leads / contacts / deal stages into Zoho CRM.
 
Auth: Zoho OAuth2 refresh token (per account). Store the refresh
token in `zoho_accounts`; this module swaps it for short-lived access
tokens on demand.
 
Collections:
  zoho_accounts    {account_id, phone_number_id, refresh_token,
                    client_id, client_secret, region (e.g. "in"/"com"),
                    active, created_at}
  zoho_sync_log    {log_id, account_id, entity, action, ok, error,
                    created_at}
"""
from __future__ import annotations
 
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
accounts_col = db["zoho_accounts"]
log_col      = db["zoho_sync_log"]
 
_token_cache: Dict[str, Dict[str, Any]] = {}
 
 
# ═════════════════════════════════════════════════════════════════
# ACCOUNT CRUD
# ═════════════════════════════════════════════════════════════════
 
async def connect_account(phone_number_id: str,
                          refresh_token: str,
                          client_id: str,
                          client_secret: str,
                          region: str = "in") -> Dict:
    aid = str(uuid.uuid4())
    await with_db_retry(accounts_col.insert_one)({
        "account_id": aid,
        "phone_number_id": phone_number_id,
        "refresh_token": refresh_token,
        "client_id": client_id,
        "client_secret": client_secret,
        "region": region,
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "account_id": aid}
 
 
async def list_accounts(phone_number_id: str) -> List[Dict]:
    cur = accounts_col.find(
        {"phone_number_id": phone_number_id},
        {"_id": 0, "refresh_token": 0,
         "client_id": 0, "client_secret": 0},
    )
    return await with_db_retry(cur.to_list)(length=50)
 
 
async def disconnect_account(account_id: str) -> Dict:
    res = await with_db_retry(accounts_col.update_one)(
        {"account_id": account_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
# ═════════════════════════════════════════════════════════════════
# TOKEN HANDLING
# ═════════════════════════════════════════════════════════════════
 
async def _get_access_token(account: Dict) -> Optional[str]:
    aid = account["account_id"]
    cached = _token_cache.get(aid)
    if cached and cached["exp"] > time.time() + 30:
        return cached["token"]
    url = (f"https://accounts.zoho.{account['region']}/oauth/v2/token"
           f"?refresh_token={account['refresh_token']}"
           f"&client_id={account['client_id']}"
           f"&client_secret={account['client_secret']}"
           f"&grant_type=refresh_token")
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(url)
            data = r.json()
            tok = data.get("access_token")
            if not tok:
                logger.warning("zoho refresh failed: %s", data)
                return None
            _token_cache[aid] = {
                "token": tok,
                "exp":   time.time() + int(data.get("expires_in", 3300)),
            }
            return tok
    except Exception:
        logger.exception("zoho refresh exception")
        return None
 
 
async def _api(account: Dict, method: str, path: str,
               json_body: Optional[Dict] = None) -> Dict:
    tok = await _get_access_token(account)
    if not tok:
        return {"ok": False, "reason": "no_access_token"}
    base = f"https://www.zohoapis.{account['region']}/crm/v6"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.request(
                method, f"{base}{path}",
                headers={"Authorization": f"Zoho-oauthtoken {tok}"},
                json=json_body,
            )
            return {"ok": r.status_code < 300,
                    "status": r.status_code,
                    "body": r.json() if r.text else {}}
    except Exception as e:
        logger.exception("zoho api failed")
        return {"ok": False, "reason": str(e)}
 
 
# ═════════════════════════════════════════════════════════════════
# ENTITY PUSH
# ═════════════════════════════════════════════════════════════════
 
async def push_lead(phone_number_id: str,
                    lead: Dict[str, Any]) -> Dict:
    acc = await with_db_retry(accounts_col.find_one)(
        {"phone_number_id": phone_number_id, "active": True}
    )
    if not acc:
        return {"ok": False, "reason": "no_zoho_account"}
    payload = {
        "data": [{
            "Last_Name":   lead.get("name") or "WhatsApp Lead",
            "Phone":       lead.get("phone", ""),
            "Email":       lead.get("email", ""),
            "Lead_Source": lead.get("source", "BotSphere WhatsApp"),
            "Description": lead.get("message", ""),
        }],
    }
    res = await _api(acc, "POST", "/Leads", payload)
    await with_db_retry(log_col.insert_one)({
        "log_id": str(uuid.uuid4()),
        "account_id": acc["account_id"],
        "entity": "Leads",
        "action": "create",
        "ok": res.get("ok", False),
        "error": "" if res.get("ok") else str(res)[:400],
        "created_at": datetime.now(timezone.utc),
    })
    return res
 
 
async def push_contact(phone_number_id: str,
                       contact: Dict[str, Any]) -> Dict:
    acc = await with_db_retry(accounts_col.find_one)(
        {"phone_number_id": phone_number_id, "active": True}
    )
    if not acc:
        return {"ok": False, "reason": "no_zoho_account"}
    payload = {
        "data": [{
            "Last_Name":   contact.get("name") or "WhatsApp Contact",
            "Phone":       contact.get("phone", ""),
            "Email":       contact.get("email", ""),
        }],
    }
    return await _api(acc, "POST", "/Contacts", payload)
 
 
async def update_deal_stage(phone_number_id: str,
                            deal_id: str,
                            stage: str) -> Dict:
    acc = await with_db_retry(accounts_col.find_one)(
        {"phone_number_id": phone_number_id, "active": True}
    )
    if not acc:
        return {"ok": False, "reason": "no_zoho_account"}
    payload = {"data": [{"id": deal_id, "Stage": stage}]}
    return await _api(acc, "PUT", "/Deals", payload)
"""wa_flows.py — BotSphere AI Phase 4: Meta WhatsApp Flows (native forms)
 
Wrapper around Meta Graph's `/{waba_id}/flows` endpoints for creating
and sending native WhatsApp Flows (multi-screen interactive forms).
 
Scope:
  • create_flow(waba_id, access_token, name, categories, flow_json)
  • publish_flow(flow_id, access_token)
  • delete_flow(flow_id, access_token)
  • list_flows(waba_id, access_token)
  • build_flow_message(flow_id, flow_cta, body_text, ...)
  • store local copies so the builder UI can edit + version them
 
Collections:
  wa_flows  {flow_id, phone_number_id, waba_id, name, status,
             categories, flow_json, version, updated_at}
"""
from __future__ import annotations
 
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
flows_col = db["wa_flows"]
 
META_GRAPH_BASE = os.getenv("META_GRAPH_BASE",
                            "https://graph.facebook.com/v20.0")
 
 
async def create_flow(phone_number_id: str,
                      waba_id: str,
                      access_token: str,
                      name: str,
                      categories: List[str],
                      flow_json: Dict[str, Any]) -> Dict:
    url = f"{META_GRAPH_BASE}/{waba_id}/flows"
    payload = {
        "name": name,
        "categories": categories,
        "flow_json": flow_json,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
                json=payload,
            )
            data = r.json() if r.text else {}
            if r.status_code >= 300:
                return {"ok": False, "status": r.status_code,
                        "body": data}
            flow_id = data.get("id")
            await with_db_retry(flows_col.update_one)(
                {"flow_id": flow_id},
                {"$set": {
                    "flow_id": flow_id,
                    "phone_number_id": phone_number_id,
                    "waba_id": waba_id,
                    "name": name,
                    "status": "DRAFT",
                    "categories": categories,
                    "flow_json": flow_json,
                    "version": 1,
                    "updated_at": datetime.now(timezone.utc),
                }},
                upsert=True,
            )
            return {"ok": True, "flow_id": flow_id}
    except Exception as e:
        logger.exception("wa flows create failed")
        return {"ok": False, "reason": str(e)}
 
 
async def publish_flow(flow_id: str, access_token: str) -> Dict:
    url = f"{META_GRAPH_BASE}/{flow_id}/publish"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            ok = r.status_code < 300
            if ok:
                await with_db_retry(flows_col.update_one)(
                    {"flow_id": flow_id},
                    {"$set": {"status": "PUBLISHED",
                              "updated_at":
                                  datetime.now(timezone.utc)}},
                )
            return {"ok": ok, "status": r.status_code,
                    "body": r.text[:400]}
    except Exception as e:
        return {"ok": False, "reason": str(e)}
 
 
async def delete_flow(flow_id: str, access_token: str) -> Dict:
    url = f"{META_GRAPH_BASE}/{flow_id}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.delete(
                url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if r.status_code < 300:
                await with_db_retry(flows_col.delete_one)(
                    {"flow_id": flow_id}
                )
            return {"ok": r.status_code < 300}
    except Exception as e:
        return {"ok": False, "reason": str(e)}
 
 
async def list_flows(phone_number_id: str) -> List[Dict]:
    cur = flows_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("updated_at", -1)
    return await with_db_retry(cur.to_list)(length=200)
 
 
def build_flow_message(flow_id: str,
                       flow_cta: str,
                       body_text: str,
                       flow_action_payload: Optional[Dict] = None,
                       header_text: str = "",
                       footer_text: str = "") -> Dict[str, Any]:
    interactive: Dict[str, Any] = {
        "type": "flow",
        "body": {"text": body_text},
        "action": {
            "name": "flow",
            "parameters": {
                "flow_message_version": "3",
                "flow_id": flow_id,
                "flow_cta": flow_cta,
                "flow_action": "navigate",
            },
        },
    }
    if flow_action_payload:
        interactive["action"]["parameters"]["flow_action_payload"] = \
            flow_action_payload
    if header_text:
        interactive["header"] = {"type": "text", "text": header_text}
    if footer_text:
        interactive["footer"] = {"text": footer_text}
    return {"type": "interactive", "interactive": interactive}
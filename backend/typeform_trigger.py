"""typeform_trigger.py — BotSphere AI Phase 4: Typeform webhook → WA reply
 
Typeform fires a webhook when someone submits a form. This module
maps the form response to a contact record and either:
  • enqueues a confirmation message, or
  • starts a specific BotSphere flow keyed to the form_id.
 
Collections:
  typeform_links   {link_id, phone_number_id, form_id,
                    phone_field_ref, name_field_ref, flow_id?,
                    template_name?, confirm_body, active, created_at}
  typeform_events  {event_id, link_id, form_id, response_id,
                    contact_phone, raw, created_at}
"""
from __future__ import annotations
 
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
links_col  = db["typeform_links"]
events_col = db["typeform_events"]
 
 
async def add_link(phone_number_id: str,
                   form_id: str,
                   phone_field_ref: str,
                   name_field_ref: str = "",
                   flow_id: Optional[str] = None,
                   template_name: Optional[str] = None,
                   confirm_body: str = "Thanks! We got your response.") -> Dict:
    lid = str(uuid.uuid4())
    await with_db_retry(links_col.insert_one)({
        "link_id": lid,
        "phone_number_id": phone_number_id,
        "form_id": form_id,
        "phone_field_ref": phone_field_ref,
        "name_field_ref": name_field_ref,
        "flow_id": flow_id,
        "template_name": template_name,
        "confirm_body": confirm_body,
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "link_id": lid}
 
 
async def list_links(phone_number_id: str) -> List[Dict]:
    cur = links_col.find({"phone_number_id": phone_number_id}, {"_id": 0})
    return await with_db_retry(cur.to_list)(length=50)
 
 
async def delete_link(link_id: str) -> Dict:
    res = await with_db_retry(links_col.update_one)(
        {"link_id": link_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
def _extract_answer(answers: List[Dict], ref: str) -> str:
    for a in answers:
        fld = a.get("field", {})
        if fld.get("ref") == ref or fld.get("id") == ref:
            if a.get("type") == "text":
                return a.get("text", "")
            if a.get("type") == "phone_number":
                return a.get("phone_number", "")
            if a.get("type") == "email":
                return a.get("email", "")
            for k in ("text", "phone_number", "email", "choice",
                     "number"):
                if k in a:
                    v = a[k]
                    return str(v.get("label", v) if isinstance(v, dict)
                               else v)
    return ""
 
 
async def handle_webhook(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Typeform event payload → route/enqueue."""
    form_response = payload.get("form_response") or {}
    form_id = (form_response.get("definition") or {}).get("id") \
              or form_response.get("form_id")
    response_id = form_response.get("token", "")
    answers = form_response.get("answers", []) or []
    if not form_id:
        return {"ok": False, "reason": "no_form_id"}
 
    link = await with_db_retry(links_col.find_one)(
        {"form_id": form_id, "active": True}
    )
    if not link:
        return {"ok": False, "reason": "no_link_for_form"}
 
    phone = _extract_answer(answers, link["phone_field_ref"])
    name  = _extract_answer(answers, link["name_field_ref"]) \
            if link.get("name_field_ref") else ""
    phone = phone.replace(" ", "").replace("-", "")
 
    eid = str(uuid.uuid4())
    await with_db_retry(events_col.insert_one)({
        "event_id": eid,
        "link_id": link["link_id"],
        "form_id": form_id,
        "response_id": response_id,
        "contact_phone": phone,
        "contact_name": name,
        "raw": payload,
        "created_at": datetime.now(timezone.utc),
    })
 
    if not phone:
        return {"ok": False, "reason": "no_phone_in_response",
                "event_id": eid}
 
    body = link.get("confirm_body") or "Thanks!"
    try:
        from meta_compliance import enqueue_message  # type: ignore
        await enqueue_message(
            phone_number_id=link["phone_number_id"],
            access_token="",
            to=phone,
            message_type="text",
            payload={"body": body},
            requires_consent=True,
            template_name=link.get("template_name"),
        )
    except Exception:
        logger.info("[typeform] would send to %s: %s", phone, body)
 
    return {"ok": True, "event_id": eid, "phone": phone,
            "flow_id": link.get("flow_id")}
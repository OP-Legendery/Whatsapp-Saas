"""interactive_messages.py — BotSphere AI Phase 4: Lists, reactions, location, contacts
 
Helpers to build WhatsApp interactive payloads that the existing
`enqueue_message` sender will happily accept when message_type is set
to "interactive".
 
  build_list_message(body, button, sections)
  build_reply_buttons(body, buttons)
  build_location_request(body)
  build_cta_url(body, display_text, url)
  build_reaction(message_id, emoji)
  build_contacts([{name, phones, emails}, ...])
"""
from __future__ import annotations
 
from typing import Any, Dict, List, Optional
 
 
def build_list_message(body_text: str,
                       button_label: str,
                       sections: List[Dict[str, Any]],
                       header_text: str = "",
                       footer_text: str = "") -> Dict[str, Any]:
    """sections = [{title: str, rows: [{id, title, description?}]}]"""
    interactive: Dict[str, Any] = {
        "type": "list",
        "body": {"text": body_text},
        "action": {
            "button": button_label,
            "sections": [
                {"title": s["title"],
                 "rows":  [{k: v for k, v in row.items()
                            if v is not None}
                           for row in s.get("rows", [])][:10]}
                for s in sections
            ],
        },
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": header_text}
    if footer_text:
        interactive["footer"] = {"text": footer_text}
    return {"type": "interactive", "interactive": interactive}
 
 
def build_reply_buttons(body_text: str,
                        buttons: List[Dict[str, str]],
                        header_text: str = "",
                        footer_text: str = "") -> Dict[str, Any]:
    """buttons = [{id: 'yes', title: 'Yes'}, ...]  (max 3)"""
    interactive: Dict[str, Any] = {
        "type": "button",
        "body": {"text": body_text},
        "action": {
            "buttons": [
                {"type": "reply",
                 "reply": {"id": b["id"], "title": b["title"][:20]}}
                for b in buttons[:3]
            ],
        },
    }
    if header_text:
        interactive["header"] = {"type": "text", "text": header_text}
    if footer_text:
        interactive["footer"] = {"text": footer_text}
    return {"type": "interactive", "interactive": interactive}
 
 
def build_location_request(body_text: str) -> Dict[str, Any]:
    return {"type": "interactive",
            "interactive": {
                "type": "location_request_message",
                "body": {"text": body_text},
                "action": {"name": "send_location"},
            }}
 
 
def build_cta_url(body_text: str,
                  display_text: str,
                  url: str,
                  footer_text: str = "") -> Dict[str, Any]:
    interactive: Dict[str, Any] = {
        "type": "cta_url",
        "body": {"text": body_text},
        "action": {
            "name": "cta_url",
            "parameters": {
                "display_text": display_text,
                "url": url,
            },
        },
    }
    if footer_text:
        interactive["footer"] = {"text": footer_text}
    return {"type": "interactive", "interactive": interactive}
 
 
def build_reaction(message_id: str, emoji: str = "👍") -> Dict[str, Any]:
    return {"type": "reaction",
            "reaction": {"message_id": message_id, "emoji": emoji}}
 
 
def build_contacts(contacts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Each contact: {name: 'Alice', phones: ['+91..', ..],
                      emails: ['a@b.c']}"""
    out = []
    for c in contacts:
        entry: Dict[str, Any] = {
            "name": {"formatted_name": c.get("name", ""),
                     "first_name": c.get("name", "").split(" ")[0]},
        }
        if c.get("phones"):
            entry["phones"] = [{"phone": p, "type": "CELL"}
                               for p in c["phones"]]
        if c.get("emails"):
            entry["emails"] = [{"email": e, "type": "WORK"}
                               for e in c["emails"]]
        out.append(entry)
    return {"type": "contacts", "contacts": out}
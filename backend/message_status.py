"""message_status.py — BotSphere AI Phase 4: Delivery Status & Preview
 
Two capabilities:
 
  1. `render_preview(body, variables)` — builds the exact WhatsApp-style
     rendering of a message before firing a broadcast. Handles
     bold/italic/strikethrough/monospace and template variable
     substitution so operators see exactly what recipients will see.
 
  2. `ingest_wa_statuses_batch(batch)` — accepts the `statuses` list
     from a Meta webhook payload and applies each status update to the
     local `messages` collection. Uses the same status ranking as
     `inbox_extensions.ingest_status_update` so state never regresses.
"""
from __future__ import annotations
 
import html
import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from inbox_extensions import ingest_status_update
 
logger = logging.getLogger(__name__)
 
 
# ═════════════════════════════════════════════════════════════════
# RENDER PREVIEW
# ═════════════════════════════════════════════════════════════════
 
def _escape(s: str) -> str:
    return html.escape(s, quote=False)
 
 
def _substitute_vars(body: str, variables: Dict[str, Any]) -> str:
    def sub(m: re.Match) -> str:
        return str(variables.get(m.group(1).strip(), m.group(0)))
    return re.sub(r"\{\{\s*([a-zA-Z0-9_\.]+)\s*\}\}", sub, body)
 
 
# WhatsApp text formatting:
#   *bold*           __bold__ (via <b>)
#   _italic_
#   ~strikethrough~
#   ```monospace```
_BOLD   = re.compile(r"\*([^*\n]+)\*")
_ITAL   = re.compile(r"(?<![A-Za-z0-9])_([^_\n]+)_(?![A-Za-z0-9])")
_STRIKE = re.compile(r"~([^~\n]+)~")
_MONO   = re.compile(r"```([^`]+)```", re.DOTALL)
 
 
def _whatsapp_markdown_to_html(text: str) -> str:
    text = _escape(text)
    text = _MONO.sub(r"<code>\1</code>", text)
    text = _BOLD.sub(r"<b>\1</b>", text)
    text = _ITAL.sub(r"<i>\1</i>", text)
    text = _STRIKE.sub(r"<s>\1</s>", text)
    text = text.replace("\n", "<br/>")
    return text
 
 
def render_preview(body: str,
                   variables: Optional[Dict[str, Any]] = None,
                   header: str = "",
                   footer: str = "",
                   buttons: Optional[List[str]] = None) -> Dict:
    variables = variables or {}
    body_sub = _substitute_vars(body, variables)
    header_sub = _substitute_vars(header, variables) if header else ""
    footer_sub = _substitute_vars(footer, variables) if footer else ""
 
    html_parts: List[str] = []
    if header_sub:
        html_parts.append(f"<b>{_escape(header_sub)}</b>")
    html_parts.append(_whatsapp_markdown_to_html(body_sub))
    if footer_sub:
        html_parts.append(
            f"<small style='color:#6b7280'>{_escape(footer_sub)}</small>"
        )
    if buttons:
        btns = "".join(
            f"<div style='padding:6px 10px;border-radius:18px;"
            f"background:#e9edef;margin-top:4px;"
            f"text-align:center;font-size:.85em'>"
            f"{_escape(b)}</div>" for b in buttons
        )
        html_parts.append(btns)
 
    return {
        "plain": body_sub,
        "html": "<br/>".join(html_parts),
        "char_count": len(body_sub),
        "truncated": len(body_sub) > 1024,
    }
 
 
# ═════════════════════════════════════════════════════════════════
# BATCH STATUS INGEST  (call from your /webhook/meta handler)
# ═════════════════════════════════════════════════════════════════
 
async def ingest_wa_statuses_batch(statuses: List[Dict]) -> Dict:
    """`statuses` is Meta's statuses[] array for a single webhook event."""
    updated = failed = 0
    for s in statuses:
        mid = s.get("id")
        status = s.get("status")
        ts_raw = s.get("timestamp")
        try:
            ts = datetime.fromtimestamp(int(ts_raw),
                                         tz=timezone.utc) if ts_raw else None
        except Exception:
            ts = None
        if not mid or not status:
            continue
        r = await ingest_status_update(mid, status, ts)
        if r.get("ok"):
            updated += 1
        else:
            failed += 1
    return {"ok": True, "updated": updated, "failed": failed}
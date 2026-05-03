"""multi_channel.py — Multi-channel messaging support for BotSphere AI

Extends beyond WhatsApp to support:
- Instagram DM (webhook + send)
- Facebook Messenger
- SMS (via Twilio/MSG91)
- Email notifications
- Telegram (basic)
- Web widget live chat (stub)

All channels normalised to a common message format.
"""
from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, List, Optional

log = logging.getLogger("botsphere.multi_channel")

CHANNEL_NAMES = {
    "whatsapp":   "WhatsApp",
    "instagram":  "Instagram DM",
    "messenger":  "Facebook Messenger",
    "sms":        "SMS",
    "email":      "Email",
    "telegram":   "Telegram",
    "web_widget": "Web Widget",
}


# ── Normalised message format ────────────────────────────────────

def normalise_message(channel: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    """Convert channel-specific raw payload to a standard internal format."""
    base = {
        "channel": channel,
        "channel_name": CHANNEL_NAMES.get(channel, channel),
        "timestamp": int(time.time()),
        "direction": "inbound",
    }

    if channel == "whatsapp":
        msg = raw.get("messages", [{}])[0]
        base.update({
            "from": msg.get("from", ""),
            "text": msg.get("text", {}).get("body", ""),
            "type": msg.get("type", "text"),
            "message_id": msg.get("id", ""),
        })
    elif channel == "instagram":
        entry = raw.get("entry", [{}])[0]
        messaging = entry.get("messaging", [{}])[0]
        base.update({
            "from": str(messaging.get("sender", {}).get("id", "")),
            "text": messaging.get("message", {}).get("text", ""),
            "type": "text",
            "message_id": messaging.get("message", {}).get("mid", ""),
        })
    elif channel == "messenger":
        entry = raw.get("entry", [{}])[0]
        messaging = entry.get("messaging", [{}])[0]
        base.update({
            "from": str(messaging.get("sender", {}).get("id", "")),
            "text": messaging.get("message", {}).get("text", ""),
            "type": "text",
            "message_id": messaging.get("message", {}).get("mid", ""),
        })
    elif channel == "sms":
        base.update({
            "from": raw.get("From", raw.get("from", "")),
            "text": raw.get("Body", raw.get("text", "")),
            "type": "text",
            "message_id": raw.get("MessageSid", str(time.time())),
        })
    elif channel == "telegram":
        msg = raw.get("message", {})
        base.update({
            "from": str(msg.get("from", {}).get("id", "")),
            "text": msg.get("text", ""),
            "type": "text",
            "message_id": str(msg.get("message_id", "")),
        })

    return base


# ── Channel-specific senders ─────────────────────────────────────

async def send_message(channel: str, recipient: str, text: str,
                       credentials: Dict[str, Any]) -> Dict[str, Any]:
    """Send a message on the specified channel."""
    if channel == "whatsapp":
        return await _send_whatsapp(recipient, text, credentials)
    elif channel == "sms":
        return await _send_sms(recipient, text, credentials)
    elif channel == "email":
        return await _send_email(recipient, text, credentials)
    elif channel == "telegram":
        return await _send_telegram(recipient, text, credentials)
    else:
        log.info("Channel %s stub send to %s: %s", channel, recipient, text[:50])
        return {"ok": True, "channel": channel, "stub": True, "message_id": f"stub_{time.time()}"}


async def _send_whatsapp(to: str, text: str, creds: Dict[str, Any]) -> Dict[str, Any]:
    import httpx
    phone_number_id = creds.get("phone_number_id", "")
    access_token = creds.get("access_token", "")
    if not phone_number_id or not access_token:
        return {"ok": True, "stub": True}
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                f"https://graph.facebook.com/v20.0/{phone_number_id}/messages",
                headers={"Authorization": f"Bearer {access_token}"},
                json={"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": text}},
            )
            data = r.json()
            return {"ok": r.status_code == 200, "response": data}
    except Exception as e:
        log.warning("WhatsApp send error: %s", e)
        return {"ok": False, "error": str(e)}


async def _send_sms(to: str, text: str, creds: Dict[str, Any]) -> Dict[str, Any]:
    """Send SMS via Twilio (stub if no creds)."""
    account_sid = creds.get("twilio_sid") or os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = creds.get("twilio_token") or os.getenv("TWILIO_AUTH_TOKEN")
    from_number = creds.get("twilio_from") or os.getenv("TWILIO_FROM_NUMBER")

    if not all([account_sid, auth_token, from_number]):
        log.info("SMS stub to %s: %s", to, text[:40])
        return {"ok": True, "stub": True, "channel": "sms"}

    import httpx
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json",
                auth=(account_sid, auth_token),
                data={"To": to, "From": from_number, "Body": text},
            )
            return {"ok": r.status_code == 201, "response": r.json()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


async def _send_email(to: str, text: str, creds: Dict[str, Any]) -> Dict[str, Any]:
    """Send email via SMTP (stub if no creds)."""
    smtp_host = creds.get("smtp_host") or os.getenv("SMTP_HOST")
    if not smtp_host:
        log.info("Email stub to %s", to)
        return {"ok": True, "stub": True, "channel": "email"}

    import smtplib
    from email.mime.text import MIMEText
    try:
        msg = MIMEText(text)
        msg["Subject"] = creds.get("subject", "Message from BotSphere AI")
        msg["From"] = creds.get("from_email", "noreply@botsphere.ai")
        msg["To"] = to
        with smtplib.SMTP(smtp_host, int(creds.get("smtp_port", 587))) as s:
            if creds.get("smtp_tls", True):
                s.starttls()
            if creds.get("smtp_user"):
                s.login(creds["smtp_user"], creds.get("smtp_password", ""))
            s.send_message(msg)
        return {"ok": True, "channel": "email"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


async def _send_telegram(chat_id: str, text: str, creds: Dict[str, Any]) -> Dict[str, Any]:
    bot_token = creds.get("telegram_token") or os.getenv("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        return {"ok": True, "stub": True, "channel": "telegram"}
    import httpx
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            )
            return {"ok": r.status_code == 200, "response": r.json()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── Omni-channel conversation threading ─────────────────────────

def get_unified_contact_id(channel: str, channel_user_id: str) -> str:
    """Generate a deterministic unified contact ID across channels."""
    import hashlib
    return hashlib.md5(f"{channel}:{channel_user_id}".encode()).hexdigest()[:16]

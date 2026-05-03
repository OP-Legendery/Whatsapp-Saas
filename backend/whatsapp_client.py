"""
WhatsApp API client for sending messages and handling webhook payloads.
"""

import logging
import os
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

WHATSAPP_API_VERSION = os.getenv("WHATSAPP_API_VERSION", "v18.0")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")


async def send_whatsapp_message(
    org_id: str,
    to_phone: str,
    message: str,
    message_type: str = "text",
    media_url: Optional[str] = None,
    reply_to: Optional[str] = None,
) -> dict:
    """
    Send a WhatsApp message via the Meta API.
    Returns the API response or an error.
    """
    if not PHONE_NUMBER_ID or not ACCESS_TOKEN:
        logger.warning("WhatsApp API credentials not configured")
        return {"success": False, "error": "WhatsApp API not configured"}

    url = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": message_type,
    }

    if message_type == "text":
        payload["text"] = {"body": message}
    elif message_type == "image" and media_url:
        payload["image"] = {"link": media_url, "caption": message}
    elif message_type == "template":
        payload["template"] = {"name": message, "language": {"code": "en_US"}}

    if reply_to:
        payload["context"] = {"message_id": reply_to}

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, headers=headers, json=payload)
            result = response.json()

            if response.status_code in (200, 201):
                logger.info(f"Message sent to {to_phone}: {result.get('messages', [{}])[0].get('id', 'unknown')}")
                return {"success": True, "message_id": result.get("messages", [{}])[0].get("id")}
            else:
                logger.error(f"WhatsApp API error: {result}")
                return {"success": False, "error": result}

    except Exception as e:
        logger.error(f"Failed to send message: {e}")
        return {"success": False, "error": str(e)}


def parse_webhook_event(payload: dict) -> dict:
    """
    Parse incoming WhatsApp webhook event.
    Extracts message details, sender info, and metadata.
    """
    entry = payload.get("entry", [])
    if not entry:
        return {}

    changes = entry[0].get("changes", [])
    if not changes:
        return {}

    value = changes[0].get("value", {})
    messages = value.get("messages", [])

    if messages:
        msg = messages[0]
        return {
            "message_id": msg.get("id"),
            "from_phone": msg.get("from"),
            "to_phone": msg.get("to"),
            "message_type": msg.get("type", "text"),
            "text": msg.get("text", {}).get("body", ""),
            "image": msg.get("image", {}).get("id"),
            "timestamp": msg.get("timestamp"),
            "direction": "inbound",
        }

    statuses = value.get("statuses", [])
    if statuses:
        status = statuses[0]
        return {
            "message_id": status.get("id"),
            "status": status.get("status"),
            "to_phone": status.get("to"),
            "timestamp": status.get("timestamp"),
            "direction": "status_update",
        }

    return {}


async def mark_message_read(org_id: str, message_id: str) -> dict:
    """Mark a message as read."""
    if not PHONE_NUMBER_ID or not ACCESS_TOKEN:
        return {"success": False, "error": "WhatsApp API not configured"}

    url = f"https://graph.facebook.com/{WHATSAPP_API_VERSION}/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "status": "read",
        "message_id": message_id,
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, headers=headers, json=payload)
            return {"success": response.status_code in (200, 201)}
    except Exception as e:
        logger.error(f"Failed to mark message read: {e}")
        return {"success": False, "error": str(e)}

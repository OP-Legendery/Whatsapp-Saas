"""
Central Orchestration Layer for coordinating AI, automation, and integrations.
Processes incoming WhatsApp events and routes them through the appropriate pipelines.
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from models import get_database

logger = logging.getLogger(__name__)


class Orchestrator:
    """
    Central event hub that processes incoming WhatsApp events.
    Coordinates intent detection, automation sequences, and response generation.
    """

    def __init__(self):
        self.db = get_database()

    async def process_event(self, event: dict) -> dict:
        """
        Process an incoming WhatsApp event.

        Flow:
        1. Parse and validate the event
        2. Check for active automation sequences
        3. Evaluate webhook rules for auto-replies
        4. Run AI intent detection if no rule matched
        5. Generate and return response

        Returns a dict with:
          - action: "reply" | "route_to_agent" | "trigger_sequence" | "no_action"
          - message: The response content (if applicable)
          - metadata: Additional context (intents, triggers, etc.)
        """
        event_type = event.get("direction", "inbound")
        if event_type == "status_update":
            return await self._handle_status_update(event)

        message = event.get("text", "")
        if not message and event_type == "inbound":
            logger.warning("Received inbound event without message content")
            return {"action": "no_action", "message": None, "metadata": {}}

        org_id = event.get("org_id", "")
        contact_id = event.get("contact_id", "")
        from_phone = event.get("from_phone", "")

        logger.info(f"Processing event from {from_phone}: {message[:50]}...")

        await self._store_message(event)

        active_runs = await self._check_active_sequences(org_id, contact_id)
        if active_runs:
            logger.info(f"Contact {contact_id} has {len(active_runs)} active sequence(s)")

        auto_reply = await self._check_auto_rules(org_id, contact_id, message)
        if auto_reply:
            return {
                "action": "reply",
                "message": auto_reply,
                "metadata": {"source": "auto_rule", "contact_id": contact_id},
            }

        intent = await self._detect_intent(org_id, contact_id, message)

        if intent.get("primary_intent") == "complaint" and intent.get("confidence", 0) > 0.7:
            return {
                "action": "route_to_agent",
                "message": "I'll connect you with a support agent right away.",
                "metadata": {"intent": intent, "contact_id": contact_id},
            }

        ai_response = await self._generate_ai_response(org_id, contact_id, intent, message)
        if ai_response:
            return {
                "action": "reply",
                "message": ai_response,
                "metadata": {"source": "ai", "intent": intent, "contact_id": contact_id},
            }

        return {"action": "no_action", "message": None, "metadata": {}}

    async def process_outbound(
        self,
        org_id: str,
        contact_id: str,
        message: str,
        message_type: str = "text",
    ) -> dict:
        """
        Process an outbound message through the orchestrator.
        Used for sending AI-generated or manual messages.
        """
        from whatsapp_client import send_whatsapp_message

        result = await send_whatsapp_message(org_id, contact_id, message, message_type)

        if result.get("success"):
            await self._store_message({
                "org_id": org_id,
                "contact_id": contact_id,
                "from_phone": "business",
                "to_phone": contact_id,
                "content": message,
                "message_type": message_type,
                "direction": "outbound",
            })

        return result

    async def trigger_sequence_for_contact(
        self,
        org_id: str,
        contact_id: str,
        sequence_id: str,
    ) -> dict:
        """Trigger an automation sequence from the orchestrator."""
        from automation_engine import trigger_sequence

        try:
            run_id = await trigger_sequence(org_id, contact_id, sequence_id)
            return {
                "action": "trigger_sequence",
                "run_id": run_id,
                "metadata": {"sequence_id": sequence_id, "contact_id": contact_id},
            }
        except Exception as e:
            logger.error(f"Failed to trigger sequence: {e}")
            return {"action": "error", "error": str(e)}

    async def _store_message(self, event: dict):
        """Store incoming/outbound message in MongoDB."""
        messages_col = self.db.messages
        org_id = event.get("org_id", "")
        contact_id = event.get("contact_id", "")

        phone = event.get("from_phone") or contact_id

        doc = {
            "org_id": org_id,
            "message_id": event.get("message_id") or f"msg_{datetime.now(timezone.utc).timestamp()}",
            "from_phone": event.get("from_phone", "business"),
            "to_phone": event.get("to_phone", contact_id),
            "direction": event.get("direction", "inbound"),
            "message_type": event.get("message_type", "text"),
            "content": event.get("text") or event.get("content", ""),
            "media_url": event.get("media_url"),
            "status": "received",
            "created_at": datetime.now(timezone.utc),
        }

        try:
            await messages_col.insert_one(doc)
        except Exception as e:
            logger.error(f"Failed to store message: {e}")

    async def _check_active_sequences(self, org_id: str, contact_id: str) -> list[dict]:
        """Check if contact has any active automation runs."""
        from automation_engine import get_active_runs

        return await get_active_runs(org_id, contact_id)

    async def _check_auto_rules(
        self,
        org_id: str,
        contact_id: str,
        message: str,
    ) -> Optional[str]:
        """Check webhook rules for auto-reply."""
        from webhooks_advanced import evaluate_webhook_rules

        return await evaluate_webhook_rules(org_id, contact_id, message)

    async def _detect_intent(
        self,
        org_id: str,
        contact_id: str,
        message: str,
    ) -> dict:
        """Run AI intent detection on the message."""
        from ai_pipeline import detect_intent

        history = await self._get_conversation_history(org_id, contact_id)
        return await detect_intent(org_id, contact_id, message, history)

    async def _generate_ai_response(
        self,
        org_id: str,
        contact_id: str,
        intent: dict,
        message: str,
    ) -> Optional[str]:
        """Generate AI response using the AI pipeline."""
        from ai_pipeline import generate_ai_response

        history = await self._get_conversation_history(org_id, contact_id)

        response = await generate_ai_response(org_id, contact_id, intent, message, history)
        if response and not response.startswith("[Error"):
            await self._update_contact_from_interaction(org_id, contact_id, intent)
            return response

        return None

    async def _update_contact_from_interaction(
        self,
        org_id: str,
        contact_id: str,
        intent: dict,
    ):
        """Update contact scoring and tagging based on interaction."""
        from ai_pipeline import update_contact_from_interaction

        await update_contact_from_interaction(org_id, contact_id, intent, "")

    async def _get_conversation_history(
        self,
        org_id: str,
        contact_id: str,
        limit: int = 10,
    ) -> list[dict]:
        """Get recent conversation history for a contact."""
        messages_col = self.db.messages

        cursor = messages_col.find(
            {
                "org_id": org_id,
                "$or": [
                    {"from_phone": contact_id},
                    {"to_phone": contact_id},
                ],
            }
        ).sort("created_at", -1).limit(limit)

        messages = await cursor.to_list(length=limit)
        messages.reverse()
        return messages

    async def _handle_status_update(self, event: dict) -> dict:
        """Handle message status updates."""
        message_id = event.get("message_id")
        new_status = event.get("status")

        if message_id and new_status:
            await self.db.messages.update_one(
                {"message_id": message_id},
                {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}},
            )

        return {"action": "status_update", "status": new_status}


_orchestrator_instance: Optional[Orchestrator] = None


def get_orchestrator() -> Orchestrator:
    """Get or create the orchestrator singleton."""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = Orchestrator()
    return _orchestrator_instance

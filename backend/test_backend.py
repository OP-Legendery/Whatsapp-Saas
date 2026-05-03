"""
Test suite for the WhatsApp Business API backend.
"""

import pytest


def test_import_core_modules():
    """Test that core modules can be imported."""
    import sys
    sys.path.insert(0, "/home/engine/project/backend")

    from auth import create_access_token, decode_token
    from models import get_database, init_collections
    from utils import update_contact_score, update_contact_tag, schedule_resume

    assert callable(create_access_token)
    assert callable(decode_token)
    assert callable(get_database)
    assert callable(init_collections)
    assert callable(update_contact_score)
    assert callable(update_contact_tag)
    assert callable(schedule_resume)


def test_auth_token_creation():
    """Test JWT token creation and decoding."""
    from auth import create_access_token, decode_token

    token = create_access_token(
        user_id="test_user",
        org_id="test_org",
        role="admin"
    )

    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 0

    decoded = decode_token(token)
    assert decoded.user_id == "test_user"
    assert decoded.org_id == "test_org"
    assert decoded.role == "admin"


def test_orchestrator_initialization():
    """Test that the orchestrator can be initialized."""
    from orchestrator import Orchestrator, get_orchestrator

    orch1 = Orchestrator()
    orch2 = get_orchestrator()

    assert orch1 is not None
    assert orch2 is not None
    assert hasattr(orch1, "process_event")
    assert hasattr(orch1, "process_outbound")
    assert hasattr(orch1, "trigger_sequence_for_contact")


def test_automation_engine_functions():
    """Test automation engine exports."""
    from automation_engine import (
        trigger_sequence,
        resume_sequence,
        get_active_runs,
    )

    assert callable(trigger_sequence)
    assert callable(resume_sequence)
    assert callable(get_active_runs)


def test_ai_pipeline_exports():
    """Test AI pipeline exports."""
    from ai_pipeline import (
        detect_intent,
        generate_ai_response,
        update_contact_from_interaction,
        extract_intent_patterns,
    )

    assert callable(detect_intent)
    assert callable(generate_ai_response)
    assert callable(update_contact_from_interaction)
    assert callable(extract_intent_patterns)


def test_intent_patterns():
    """Test basic intent pattern matching."""
    from ai_pipeline import extract_intent_patterns

    result = extract_intent_patterns("Hello, I need help with my order")
    assert result is not None
    assert "greeting" in result.get("all_intents", []) or "support" in result.get("all_intents", [])

    result = extract_intent_patterns("How much does this cost?")
    assert result is not None
    assert "pricing" in result.get("all_intents", [])


def test_llm_bridge_import():
    """Test LLM bridge imports."""
    from llm_bridge import LLMProvider, generate_text, generate_suggestions

    assert hasattr(LLMProvider, "OPENAI")
    assert hasattr(LLMProvider, "ANTHROPIC")
    assert hasattr(LLMProvider, "OLLAMA")
    assert callable(generate_text)
    assert callable(generate_suggestions)


def test_whatsapp_client_exports():
    """Test WhatsApp client exports."""
    from whatsapp_client import (
        send_whatsapp_message,
        parse_webhook_event,
        mark_message_read,
    )

    assert callable(send_whatsapp_message)
    assert callable(parse_webhook_event)
    assert callable(mark_message_read)


def test_webhook_parsing():
    """Test webhook event parsing."""
    from whatsapp_client import parse_webhook_event

    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "id": "msg123",
                        "from": "15551234567",
                        "to": "15559876543",
                        "type": "text",
                        "text": {"body": "Hello!"},
                        "timestamp": "1234567890",
                    }]
                }
            }]
        }]
    }

    event = parse_webhook_event(payload)
    assert event.get("message_id") == "msg123"
    assert event.get("from_phone") == "15551234567"
    assert event.get("text") == "Hello!"
    assert event.get("direction") == "inbound"


def test_condition_evaluation():
    """Test automation condition evaluation."""
    from automation_engine import _evaluate_condition

    contact = {"score": 75, "tags": ["engaged", "vip"], "opted_in": True}

    assert _evaluate_condition("score>50", contact) is True
    assert _evaluate_condition("score>100", contact) is False
    assert _evaluate_condition("score<10", contact) is False
    assert _evaluate_condition("tag:vip", contact) is True
    assert _evaluate_condition("tag:newbie", contact) is False
    assert _evaluate_condition("opted_in", contact) is True

    assert _evaluate_condition("score>50", None) is False


def test_qr_utils():
    """Test QR code and short link utilities."""
    from qr_utils import generate_short_code, validate_short_code

    code = generate_short_code()
    assert len(code) == 6
    assert validate_short_code(code) is True

    assert validate_short_code("ab") is False
    assert validate_short_code("a" * 20) is False
    assert validate_short_code("invalid!@#") is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
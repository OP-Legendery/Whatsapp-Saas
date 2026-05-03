"""
WhatsApp Business API Backend
A multi-tenant platform for WhatsApp Business with AI-powered automation.
"""

__version__ = "1.0.0"

from orchestrator import Orchestrator, get_orchestrator
from automation_engine import trigger_sequence, resume_sequence
from ai_pipeline import detect_intent, generate_ai_response

__all__ = [
    "Orchestrator",
    "get_orchestrator",
    "trigger_sequence",
    "resume_sequence",
    "detect_intent",
    "generate_ai_response",
]
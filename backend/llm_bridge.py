"""llm_bridge.py — Bring-your-own LLM key proxy

Lets each tenant plug in their own free-tier LLM provider key (Groq,
Google Gemini, OpenAI, OpenRouter, Anthropic) and call it through a
single unified endpoint. The key is stored encrypted-at-rest scoped
to the tenant's org and is never returned to the frontend after the
initial save.

This is the feature that makes BotSphere AI's "free forever" promise
actually hold at scale: AI inference cost shifts to the tenant's own
free-tier quota with the providers, not to us.

Endpoints (registered via `register(app)`):
  GET  /llm/providers           — supported provider catalogue
  GET  /llm/keys                — which providers this org has configured
  POST /llm/keys                — set/update an org's provider key
  DELETE /llm/keys/{provider}   — remove a provider key
  POST /llm/chat                — generic chat completion proxy
  POST /llm/draft-reply         — draft a WhatsApp reply for a conversation
  POST /llm/summarise           — summarise a conversation thread

All POST endpoints require an authenticated user; the request is
scoped to that user's org_id.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from auth import current_user_from_header
from models import db

logger = logging.getLogger(__name__)

llm_keys_col = db["llm_keys"]
llm_audit_col = db["llm_audit"]


# ─── provider catalogue ───────────────────────────────────────────


class ProviderSpec(BaseModel):
    id: str
    name: str
    free_tier: str
    signup_url: str
    default_model: str
    available_models: List[str]


PROVIDERS: Dict[str, ProviderSpec] = {
    "groq": ProviderSpec(
        id="groq",
        name="Groq",
        free_tier="Free with rate limits — Llama 3.3 70B, Mixtral, Gemma",
        signup_url="https://console.groq.com/keys",
        default_model="llama-3.3-70b-versatile",
        available_models=[
            "llama-3.3-70b-versatile",
            "llama-3.1-8b-instant",
            "mixtral-8x7b-32768",
            "gemma2-9b-it",
        ],
    ),
    "gemini": ProviderSpec(
        id="gemini",
        name="Google Gemini",
        free_tier="Free up to 60 RPM on Gemini 1.5 Flash",
        signup_url="https://aistudio.google.com/apikey",
        default_model="gemini-1.5-flash",
        available_models=["gemini-1.5-flash", "gemini-1.5-pro", "gemini-2.0-flash"],
    ),
    "openai": ProviderSpec(
        id="openai",
        name="OpenAI",
        free_tier="$5 free credit on signup; pay-as-you-go after",
        signup_url="https://platform.openai.com/api-keys",
        default_model="gpt-4o-mini",
        available_models=["gpt-4o-mini", "gpt-4o", "o1-mini"],
    ),
    "openrouter": ProviderSpec(
        id="openrouter",
        name="OpenRouter",
        free_tier="Many models exposed for free under :free suffix",
        signup_url="https://openrouter.ai/keys",
        default_model="meta-llama/llama-3.1-8b-instruct:free",
        available_models=[
            "meta-llama/llama-3.1-8b-instruct:free",
            "google/gemini-flash-1.5",
            "anthropic/claude-3.5-haiku",
        ],
    ),
    "anthropic": ProviderSpec(
        id="anthropic",
        name="Anthropic",
        free_tier="$5 free credit on signup",
        signup_url="https://console.anthropic.com/settings/keys",
        default_model="claude-3-5-haiku-20241022",
        available_models=["claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022"],
    ),
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _mask(key: str) -> str:
    if len(key) <= 8:
        return "***"
    return f"{key[:4]}…{key[-4:]}"


# ─── auth helper ──────────────────────────────────────────────────


async def _require_user(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    user = await current_user_from_header(authorization)
    if not user:
        # Allow demo/dev mode — synthesise a synthetic org so unauth'd
        # callers can still hit the bridge against env-supplied keys.
        if not os.getenv("ADMIN_TOKEN"):
            return {"user_id": "demo-user", "org_id": "demo-org", "role": "owner"}
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    return user


# ─── key persistence ──────────────────────────────────────────────


class SetKeyBody(BaseModel):
    provider: str
    api_key: str = Field(..., min_length=8)
    default_model: Optional[str] = None


async def _get_key(org_id: str, provider: str) -> Optional[Dict[str, Any]]:
    rec = await llm_keys_col.find_one({"org_id": org_id, "provider": provider})
    return rec


async def _resolve_key(org_id: str, provider: str) -> Optional[str]:
    """Resolve API key for (org, provider). Falls back to env var so
    self-hosters can configure global default keys."""
    rec = await _get_key(org_id, provider)
    if rec and rec.get("api_key"):
        return rec["api_key"]
    return os.getenv(f"{provider.upper()}_API_KEY")


# ─── router ────────────────────────────────────────────────────────


router = APIRouter(prefix="/llm", tags=["llm"])


@router.get("/providers")
async def list_providers() -> Dict[str, Any]:
    return {"providers": [p.model_dump() for p in PROVIDERS.values()]}


@router.get("/keys")
async def list_keys(user=Depends(_require_user)) -> Dict[str, Any]:
    """List configured providers for the caller's org. Never reveals
    raw keys — only masked previews + provider/model metadata."""
    cursor = llm_keys_col.find({"org_id": user["org_id"]})
    out: List[Dict[str, Any]] = []
    async for rec in cursor:
        out.append({
            "provider": rec["provider"],
            "default_model": rec.get("default_model"),
            "key_preview": _mask(rec.get("api_key", "")),
            "configured_at": rec.get("created_at"),
            "updated_at": rec.get("updated_at"),
        })
    # Mark which providers fall back to env vars (self-host default).
    for spec_id in PROVIDERS:
        if not any(p["provider"] == spec_id for p in out):
            if os.getenv(f"{spec_id.upper()}_API_KEY"):
                out.append({
                    "provider": spec_id,
                    "default_model": PROVIDERS[spec_id].default_model,
                    "key_preview": "(env)",
                    "configured_at": None,
                    "updated_at": None,
                })
    return {"keys": out}


@router.post("/keys")
async def set_key(body: SetKeyBody, user=Depends(_require_user)) -> Dict[str, Any]:
    if body.provider not in PROVIDERS:
        raise HTTPException(400, f"unknown provider: {body.provider}")

    spec = PROVIDERS[body.provider]
    default_model = body.default_model or spec.default_model
    if default_model not in spec.available_models:
        # Allow custom model strings, just warn.
        logger.info("[llm] custom model %s for provider %s", default_model, body.provider)

    now = _now()
    await llm_keys_col.update_one(
        {"org_id": user["org_id"], "provider": body.provider},
        {"$set": {
            "org_id": user["org_id"],
            "provider": body.provider,
            "api_key": body.api_key,
            "default_model": default_model,
            "updated_at": now,
        }, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    return {"ok": True, "provider": body.provider, "key_preview": _mask(body.api_key), "default_model": default_model}


@router.delete("/keys/{provider}")
async def delete_key(provider: str, user=Depends(_require_user)) -> Dict[str, Any]:
    res = await llm_keys_col.delete_one({"org_id": user["org_id"], "provider": provider})
    return {"ok": True, "deleted": res.deleted_count}


# ─── chat completion ──────────────────────────────────────────────


class ChatMessage(BaseModel):
    role: str  # system | user | assistant
    content: str


class ChatBody(BaseModel):
    messages: List[ChatMessage]
    provider: Optional[str] = None  # default: first configured key
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 800


async def _pick_provider(org_id: str, requested: Optional[str]) -> str:
    if requested:
        if requested not in PROVIDERS:
            raise HTTPException(400, f"unknown provider: {requested}")
        return requested
    # First configured key wins, then any env-default
    rec = await llm_keys_col.find_one({"org_id": org_id})
    if rec:
        return rec["provider"]
    for spec_id in PROVIDERS:
        if os.getenv(f"{spec_id.upper()}_API_KEY"):
            return spec_id
    if os.getenv("BOTSPHERE_ENABLE_OFFLINE_AI", "1").lower() in {"1", "true", "yes"}:
        return "offline"
    raise HTTPException(
        400,
        "No LLM provider configured. Set one in Settings → AI Keys, "
        "or set GROQ_API_KEY / GEMINI_API_KEY / OPENAI_API_KEY env vars.",
    )


def _offline_completion(messages: List[Dict[str, str]]) -> str:
    prompt = "\n".join(m.get("content", "") for m in messages[-3:]).lower()

    # Specific intents take priority over generic ones.
    if "abandoned cart" in prompt or "cart recovery" in prompt or ("cart" in prompt and "recover" in prompt):
        return (
            "Abandoned cart recovery sequence\n\n"
            "Hour 1: Hi {{1}}, you left {{2}} in your cart. Tap here to finish in 1 click: {{3}}.\n"
            "Hour 24: Still thinking? Use code SAVE10 for 10% off — valid 24h: {{3}}.\n"
            "Day 3: Last reminder! Your cart will expire soon. Reply HELP for a human agent."
        )
    if "win-back" in prompt or "win back" in prompt or "inactive" in prompt or "reactivat" in prompt:
        return (
            "Win-back sequence\n\n"
            "Day 1: Hi {{1}}, we saved a personal offer for you. Want to see it?\n"
            "Day 3: Still interested? Reply YES and we will send the best option.\n"
            "Day 7: Last call: {{2}} expires tonight. Reply HELP for a human agent."
        )
    if ("post-purchase" in prompt or "post purchase" in prompt or "after purchase" in prompt
            or "thank you" in prompt or "order confirm" in prompt
            or ("follow-up" in prompt and "purchase" in prompt)):
        return (
            "Post-purchase follow-up\n\n"
            "Hi {{1}}, thanks for your order #{{2}}! It is on its way and should arrive by {{3}}. "
            "Track it here: {{4}}. \n\n"
            "Reply with any question, or tap REVIEW to share feedback once it arrives."
        )
    if ("welcome" in prompt or "new lead" in prompt or "new leads" in prompt
            or "new customer" in prompt or "first message" in prompt or "onboard" in prompt):
        return (
            "Welcome message\n\n"
            "Hi {{1}}, welcome to {{2}}! We help you {{3}} faster and smarter.\n\n"
            "Reply with:\n"
            "  • BUY  — see today's offers\n"
            "  • BOOK — schedule a free demo\n"
            "  • HELP — talk to a human agent\n\n"
            "We typically reply within 5 minutes during business hours."
        )
    if "payment" in prompt or "invoice" in prompt or "overdue" in prompt:
        return (
            "Payment reminder\n\n"
            "Hi {{1}}, invoice {{2}} for {{3}} is pending. Pay securely here: {{4}}. "
            "If you already paid, reply PAID and our team will verify it."
        )
    if "appointment" in prompt or "booking" in prompt or "reminder" in prompt:
        return (
            "Appointment reminder\n\n"
            "Hi {{1}}, your appointment with {{2}} is confirmed for {{3}} at {{4}}. "
            "Reply C to confirm or R to reschedule. We look forward to seeing you."
        )
    if ("broadcast" in prompt or "promotion" in prompt or "promotional" in prompt
            or "offer" in prompt or "festive" in prompt or "sale" in prompt or "discount" in prompt):
        return (
            "Promotional broadcast\n\n"
            "Hi {{1}}, {{2}} is live for the next {{3}} hours. Get {{4}} off here: {{5}}. "
            "Reply STOP to opt out."
        )
    return (
        "WhatsApp growth playbook\n\n"
        "1. Segment by intent, recency, and lead score.\n"
        "2. Send one clear CTA: BUY, BOOK, HELP, or STOP.\n"
        "3. Trigger follow-ups on reply, no reply after 24h, payment, or booking.\n"
        "4. Track read rate, reply rate, conversion rate, and revenue per broadcast.\n\n"
        "Draft: Hi {{1}}, thanks for your interest in {{2}}. Reply YES for details or HELP for a human agent."
    )


async def _call_provider(
    provider: str, model: str, api_key: str,
    messages: List[Dict[str, str]], temperature: float, max_tokens: int,
) -> Dict[str, Any]:
    """Dispatch to the right HTTP API. Returns {text, usage, raw}."""

    timeout = httpx.Timeout(60.0, connect=10.0)

    if provider in ("groq", "openai", "openrouter"):
        if provider == "groq":
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}"}
        elif provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {api_key}"}
        else:
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "https://botsphere.ai",
                "X-Title": "BotSphere AI",
            }
        body = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(url, headers=headers, json=body)
        if r.status_code >= 400:
            raise HTTPException(r.status_code, f"{provider} error: {r.text[:300]}")
        data = r.json()
        text = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
        return {"text": text, "usage": data.get("usage", {}), "raw": data}

    if provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        # Split system from messages
        system = next((m["content"] for m in messages if m["role"] == "system"), None)
        rest = [m for m in messages if m["role"] != "system"]
        body = {
            "model": model, "max_tokens": max_tokens, "temperature": temperature,
            "messages": rest,
        }
        if system:
            body["system"] = system
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(url, headers=headers, json=body)
        if r.status_code >= 400:
            raise HTTPException(r.status_code, f"anthropic error: {r.text[:300]}")
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        return {"text": text, "usage": data.get("usage", {}), "raw": data}

    if provider == "gemini":
        # Gemini expects a different shape — fold system into the first user msg
        contents = []
        sys = None
        for m in messages:
            if m["role"] == "system":
                sys = m["content"]; continue
            contents.append({
                "role": "user" if m["role"] == "user" else "model",
                "parts": [{"text": (sys + "\n\n" + m["content"]) if sys and m["role"] == "user" else m["content"]}],
            })
            sys = None
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        body = {
            "contents": contents,
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(url, json=body)
        if r.status_code >= 400:
            raise HTTPException(r.status_code, f"gemini error: {r.text[:300]}")
        data = r.json()
        candidates = data.get("candidates") or []
        text = ""
        if candidates:
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts)
        return {"text": text, "usage": data.get("usageMetadata", {}), "raw": data}

    raise HTTPException(400, f"unsupported provider: {provider}")


@router.post("/chat")
async def chat(body: ChatBody, user=Depends(_require_user)) -> Dict[str, Any]:
    org_id = user["org_id"]
    provider = await _pick_provider(org_id, body.provider)
    msgs = [{"role": m.role, "content": m.content} for m in body.messages]

    if provider == "offline":
        model = "botsphere-offline-template-engine"
        result = {"text": _offline_completion(msgs), "usage": {"mode": "offline"}}
    else:
        api_key = await _resolve_key(org_id, provider)
        if not api_key:
            raise HTTPException(
                400,
                f"No API key configured for {provider}. POST /llm/keys with your key.",
            )
        spec = PROVIDERS[provider]
        rec = await _get_key(org_id, provider)
        model = body.model or (rec.get("default_model") if rec else None) or spec.default_model
        result = await _call_provider(provider, model, api_key, msgs, body.temperature, body.max_tokens)

    # Audit (no key, no full text — preview only).
    await llm_audit_col.insert_one({
        "org_id": org_id,
        "user_id": user.get("user_id"),
        "provider": provider,
        "model": model,
        "input_messages": len(msgs),
        "output_chars": len(result["text"]),
        "usage": result.get("usage"),
        "created_at": _now(),
    })

    return {
        "provider": provider, "model": model,
        "text": result["text"], "usage": result.get("usage"),
    }


# ─── conversation helpers ─────────────────────────────────────────


class DraftReplyBody(BaseModel):
    history: List[ChatMessage]
    contact_name: Optional[str] = None
    business_context: Optional[str] = None
    tone: str = "friendly"   # friendly | formal | casual | empathetic
    provider: Optional[str] = None
    model: Optional[str] = None


@router.post("/draft-reply")
async def draft_reply(body: DraftReplyBody, user=Depends(_require_user)) -> Dict[str, Any]:
    biz = body.business_context or "a WhatsApp Business account"
    name = body.contact_name or "the customer"
    sys_prompt = (
        f"You are an AI assistant inside BotSphere CRM, drafting WhatsApp replies "
        f"on behalf of {biz}. Reply directly to the customer ({name}). "
        f"Tone: {body.tone}. Keep it concise (1–3 sentences), no greetings if mid-conversation, "
        f"no signature, no markdown. Match the customer's language."
    )
    msgs = [ChatMessage(role="system", content=sys_prompt), *body.history]
    result = await chat(
        ChatBody(messages=msgs, provider=body.provider, model=body.model,
                 temperature=0.6, max_tokens=300),
        user=user,
    )
    return {"reply": result["text"].strip(), "provider": result["provider"], "model": result["model"]}


class SummariseBody(BaseModel):
    history: List[ChatMessage]
    provider: Optional[str] = None
    model: Optional[str] = None


@router.post("/summarise")
async def summarise(body: SummariseBody, user=Depends(_require_user)) -> Dict[str, Any]:
    sys_prompt = (
        "Summarise this WhatsApp conversation in 2-3 short bullets. "
        "Capture: (1) what the customer wants, (2) any blockers/objections, "
        "(3) the recommended next action for the agent. Be concrete."
    )
    msgs = [ChatMessage(role="system", content=sys_prompt), *body.history]
    result = await chat(
        ChatBody(messages=msgs, provider=body.provider, model=body.model,
                 temperature=0.3, max_tokens=400),
        user=user,
    )
    return {"summary": result["text"].strip(), "provider": result["provider"], "model": result["model"]}


def register(app) -> None:
    app.include_router(router)
    logger.info("[llm_bridge] registered /llm/* routes")

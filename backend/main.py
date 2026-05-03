"""main.py — BotSphere AI: FastAPI entrypoint

This file wires every module in `backend/` into a single FastAPI
application.  Sections A/B/C/D from `docs/main_additions_phase3.py.txt`
are realised here:

  A. Imports            — every Phase-1/2/3/4 module
  B. Pydantic models    — request/response bodies
  C. Route functions    — thin wrappers around module-level async fns
  D. Route bindings     — app.post(...) / app.get(...)
  E. Scheduler jobs     — queue drainer, seeders, indexers

Run with:
    uvicorn backend.main:app --reload
"""
from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Dict, List, Optional

from fastapi import Body, Depends, FastAPI, Header, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel

from utils import require_admin, scheduler, start_scheduler

log = logging.getLogger("botsphere")
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))


# ══════════════════════════════════════════════════════════════════
# SECTION A — IMPORTS
# ══════════════════════════════════════════════════════════════════

# Tier 1 (Phase 3) — required for launch
from meta_compliance import (  # noqa: E402
    submit_template_to_meta, sync_template_status, list_templates,
    record_opt_in, record_opt_out, is_opted_in, get_consent_history,
    verify_webhook_challenge, verify_webhook_signature,
    set_rate_tier, enqueue_message, drain_queue, get_queue_stats,
)
from onboarding_wizard import (  # noqa: E402
    start_onboarding, get_state, reset_onboarding,
    complete_create_meta_app, complete_setup_whatsapp,
    complete_phone_number, complete_permanent_token,
    complete_webhook_config, complete_test_message,
)
from payments import (  # noqa: E402
    create_payment_link, build_upi_intent,
    get_order, list_orders, get_revenue_summary,
    handle_razorpay_webhook,
)
from booking_engine import (  # noqa: E402
    ensure_indexes as ensure_booking_indexes,
    create_calendar, list_calendars, update_calendar,
    get_availability, create_booking, cancel_booking, list_bookings,
    register_with_payments as register_booking_with_payments,
)
from analytics_engine import (  # noqa: E402
    get_dashboard_summary, get_message_volume, get_delivery_funnel,
    get_conversion_funnel, get_revenue_by_day, get_revenue_by_purpose,
    get_campaign_performance, get_agent_performance,
)
from subscriptions import (  # noqa: E402
    seed_plans, list_plans, get_active_subscription,
    create_subscription, cancel_subscription, change_plan,
    list_invoices, handle_subscription_webhook,
)
from plan_enforcement import get_usage_summary  # noqa: E402

# Tier 2-5 feature modules (import for side effects + register later)
import agent_routing  # noqa: E402,F401
import ai_suggestions  # noqa: E402,F401
import ab_broadcast  # noqa: E402,F401
import analytics_advanced  # noqa: E402,F401
import business_hours  # noqa: E402,F401
import canned_replies  # noqa: E402,F401
import catalog_integration  # noqa: E402,F401
import faq_trainer  # noqa: E402,F401
import flow_analytics  # noqa: E402,F401
import flow_nodes_ext  # noqa: E402,F401
import google_calendar_sync  # noqa: E402,F401
import google_sheets_sync  # noqa: E402,F401
import inbox_extensions  # noqa: E402,F401
import instagram_dm  # noqa: E402,F401
import interactive_messages  # noqa: E402,F401
import language_detection  # noqa: E402,F401
import message_status  # noqa: E402,F401
import qr_short_links  # noqa: E402,F401
import rbac  # noqa: E402,F401
import referral_program  # noqa: E402,F401
import retry_queue  # noqa: E402,F401
import sentiment_analysis  # noqa: E402,F401
import shopify_integration  # noqa: E402,F401
import typeform_trigger  # noqa: E402,F401
import voice_transcription  # noqa: E402,F401
import wa_flows  # noqa: E402,F401
import woocommerce_integration  # noqa: E402,F401
import zoho_crm_sync  # noqa: E402,F401
import extra_routes  # noqa: E402,F401
from demo_seed import seed_demo_data  # noqa: E402
from models import db  # noqa: E402


# ══════════════════════════════════════════════════════════════════
# LIFESPAN / APP
# ══════════════════════════════════════════════════════════════════

async def _boot() -> None:
    log.info("BotSphere AI — starting up")
    try:
        await ensure_booking_indexes()
    except Exception:
        log.exception("booking ensure_indexes failed")
    try:
        await seed_plans()
    except Exception:
        log.exception("seed_plans failed")
    try:
        register_booking_with_payments()
    except Exception:
        log.exception("register_booking_with_payments failed")
    try:
        await seed_demo_data()
    except Exception:
        log.exception("seed_demo_data failed")

    if scheduler is not None:
        try:
            scheduler.add_job(
                drain_queue, trigger="interval", seconds=10,
                id="drain_outbound_queue", max_instances=1,
                replace_existing=True,
            )
        except Exception:
            log.exception("scheduler add_job failed")
        start_scheduler()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await _boot()
    yield
    if scheduler is not None and getattr(scheduler, "running", False):
        scheduler.shutdown(wait=False)


app = FastAPI(
    title="BotSphere AI",
    description="WhatsApp Business Automation — Tier 1 through Tier 5 features",
    version="0.3.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Extra competitive feature routes
extra_routes.register(app)

# Real multi-tenant auth (signup/login/JWT/password reset).
import auth  # noqa: E402
auth.register(app)

# Bring-your-own LLM key proxy (Groq, Gemini, OpenAI, OpenRouter, Anthropic).
import llm_bridge  # noqa: E402
llm_bridge.register(app)

# Public chat-with-business shareable link widget.
import public_chat  # noqa: E402
public_chat.register(app)


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {"ok": True, "service": "botsphere", "version": app.version}


@app.get("/")
async def root() -> Dict[str, Any]:
    """Friendly root payload — useful for uptime probes and humans poking at
    the bare API host. The marketing site is served by the frontend bundle."""
    return {
        "service": "BotSphere AI",
        "version": app.version,
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
        "openapi": "/openapi.json",
        "endpoints": len([r for r in app.routes if hasattr(r, "methods")]),
        "free_mode": {
            "enabled": os.getenv("BOTSPHERE_USE_MOCK_DB", "").lower() in {"1", "true", "yes"} or not os.getenv("MONGODB_URI"),
            "database": "mongomock" if os.getenv("BOTSPHERE_USE_MOCK_DB", "").lower() in {"1", "true", "yes"} or not os.getenv("MONGODB_URI") else "mongodb",
            "paid_services_required": False,
        },
    }


@app.get("/admin/clients")
async def list_clients() -> Dict[str, Any]:
    """Return all configured WhatsApp clients/numbers. The frontend uses
    this to populate the client switcher on analytics pages."""
    try:
        cur = db["clients"].find({}, {"_id": 0})
        clients = await cur.to_list(length=500)
    except Exception:
        log.exception("list_clients failed")
        clients = []
    return {"clients": clients}


# ══════════════════════════════════════════════════════════════════
# SECTION B — PYDANTIC MODELS
# ══════════════════════════════════════════════════════════════════

class TemplateSubmit(BaseModel):
    phone_number_id: str
    waba_id: str
    access_token: str
    template_name: str
    language: str = "en_US"
    category: str = "MARKETING"
    components: List[Dict[str, Any]]


class TemplateSync(BaseModel):
    waba_id: str
    access_token: str


class OptInBody(BaseModel):
    phone_number_id: str
    user_phone: str
    source: str = "manual"
    channel: str = "whatsapp"
    proof: Optional[Dict[str, Any]] = None


class OptOutBody(BaseModel):
    phone_number_id: str
    user_phone: str
    reason: str = "user_request"


class RateTierBody(BaseModel):
    phone_number_id: str
    tier: str = "tier_100k"


class EnqueueBody(BaseModel):
    phone_number_id: str
    access_token: str
    to: str
    message_type: str = "text"
    payload: Dict[str, Any]
    priority: int = 5
    requires_consent: bool = True
    template_name: Optional[str] = None
    template_language: str = "en_US"


class StartOnboardingBody(BaseModel):
    account_id: str
    owner_phone: str


class StepWabaBody(BaseModel):
    account_id: str
    waba_id: str


class StepPhoneBody(BaseModel):
    account_id: str
    phone_number_id: str
    display_number: str


class StepTokenBody(BaseModel):
    account_id: str
    token: str


class StepAckBody(BaseModel):
    account_id: str


class StepTestBody(BaseModel):
    account_id: str
    to: str
    template_name: str = "hello_world"


class PaymentLinkBody(BaseModel):
    phone_number_id: str
    user_phone: str
    amount_paise: int
    purpose: str = "custom"
    description: str = ""
    metadata: Optional[Dict[str, Any]] = None
    send_on_whatsapp: bool = True
    access_token: Optional[str] = None


class UpiIntentBody(BaseModel):
    vpa: str
    payee_name: str
    amount_paise: int
    note: str = "Payment"


class CalendarCreate(BaseModel):
    phone_number_id: str
    name: str
    slot_minutes: int = 30
    weekly_pattern: Optional[Dict[str, List[List[str]]]] = None
    timezone_name: str = "Asia/Kolkata"
    requires_payment: bool = False
    payment_amount_paise: int = 0


class CalendarUpdate(BaseModel):
    calendar_id: str
    updates: Dict[str, Any]


class BookingCreate(BaseModel):
    calendar_id: str
    user_phone: str
    slot_start_iso: str
    customer_name: str = ""
    notes: str = ""
    access_token: str = ""


class BookingCancel(BaseModel):
    booking_id: str
    reason: str = "user_cancel"


class SubscribeBody(BaseModel):
    account_id: str
    plan_id: str
    owner_phone: str
    owner_email: str = ""


class ChangePlanBody(SubscribeBody):
    pass


# ══════════════════════════════════════════════════════════════════
# SECTION C — ROUTE FUNCTIONS
# ══════════════════════════════════════════════════════════════════

# -- Meta compliance ------------------------------------------------

@app.post("/templates/submit")
async def route_submit_template(body: TemplateSubmit, _=Depends(require_admin)):
    return await submit_template_to_meta(
        waba_id=body.waba_id, access_token=body.access_token,
        template_name=body.template_name, language=body.language,
        category=body.category, components=body.components,
        phone_number_id=body.phone_number_id,
    )


@app.post("/templates/sync")
async def route_sync_templates(body: TemplateSync, _=Depends(require_admin)):
    return await sync_template_status(body.waba_id, body.access_token)


@app.get("/templates")
async def route_list_templates(phone_number_id: str,
                               status_filter: Optional[str] = None,
                               _=Depends(require_admin)):
    return {"templates": await list_templates(phone_number_id, status_filter)}


@app.post("/optin")
async def route_opt_in(body: OptInBody, _=Depends(require_admin)):
    return await record_opt_in(
        phone_number_id=body.phone_number_id,
        user_phone=body.user_phone, source=body.source,
        channel=body.channel, proof=body.proof,
    )


@app.post("/optout")
async def route_opt_out(body: OptOutBody, _=Depends(require_admin)):
    return await record_opt_out(
        phone_number_id=body.phone_number_id,
        user_phone=body.user_phone, reason=body.reason,
    )


@app.get("/optin/history")
async def route_consent_history(phone_number_id: str, user_phone: str,
                                _=Depends(require_admin)):
    return {"history": await get_consent_history(phone_number_id, user_phone)}


@app.get("/optin/status")
async def route_is_opted_in(phone_number_id: str, user_phone: str,
                            _=Depends(require_admin)):
    return {"opted_in": await is_opted_in(phone_number_id, user_phone)}


@app.get("/webhook/meta")
async def route_meta_webhook_verify(request: Request):
    mode = request.query_params.get("hub.mode", "")
    token = request.query_params.get("hub.verify_token", "")
    challenge = request.query_params.get("hub.challenge", "")
    result = verify_webhook_challenge(mode, token, challenge)
    if result is None:
        return Response(status_code=403)
    return PlainTextResponse(result)


@app.post("/webhook/meta")
async def route_meta_webhook_event(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(default=None),
):
    raw = await request.body()
    if not verify_webhook_signature(raw, x_hub_signature_256 or ""):
        return Response(status_code=403)
    return {"ok": True}


@app.post("/rate/set")
async def route_set_rate_tier(body: RateTierBody, _=Depends(require_admin)):
    return await set_rate_tier(body.phone_number_id, body.tier)


@app.post("/queue/enqueue")
async def route_enqueue_message(body: EnqueueBody, _=Depends(require_admin)):
    return await enqueue_message(
        phone_number_id=body.phone_number_id,
        access_token=body.access_token, to=body.to,
        message_type=body.message_type, payload=body.payload,
        priority=body.priority, requires_consent=body.requires_consent,
        template_name=body.template_name,
        template_language=body.template_language,
    )


@app.get("/queue/stats")
async def route_queue_stats(phone_number_id: str, _=Depends(require_admin)):
    return await get_queue_stats(phone_number_id)


# -- Onboarding wizard ---------------------------------------------

@app.post("/onboarding/start")
async def route_start_onboarding(body: StartOnboardingBody,
                                 _=Depends(require_admin)):
    return await start_onboarding(body.account_id, body.owner_phone)


@app.get("/onboarding/state")
async def route_onboarding_state(account_id: str,
                                 _=Depends(require_admin)):
    state = await get_state(account_id)
    if not state:
        return {"ok": False, "reason": "not_started"}
    return {"ok": True, "state": state}


@app.post("/onboarding/reset")
async def route_reset_onboarding(body: StepAckBody,
                                 _=Depends(require_admin)):
    return await reset_onboarding(body.account_id)


@app.post("/onboarding/step/meta-app")
async def route_step_meta_app(body: StepAckBody,
                              _=Depends(require_admin)):
    return await complete_create_meta_app(body.account_id)


@app.post("/onboarding/step/waba")
async def route_step_waba(body: StepWabaBody, _=Depends(require_admin)):
    return await complete_setup_whatsapp(body.account_id, body.waba_id)


@app.post("/onboarding/step/phone")
async def route_step_phone(body: StepPhoneBody, _=Depends(require_admin)):
    return await complete_phone_number(
        body.account_id, body.phone_number_id, body.display_number,
    )


@app.post("/onboarding/step/token")
async def route_step_token(body: StepTokenBody, _=Depends(require_admin)):
    return await complete_permanent_token(body.account_id, body.token)


@app.post("/onboarding/step/webhook")
async def route_step_webhook(body: StepAckBody, _=Depends(require_admin)):
    return await complete_webhook_config(body.account_id)


@app.post("/onboarding/step/test")
async def route_step_test(body: StepTestBody, _=Depends(require_admin)):
    return await complete_test_message(
        body.account_id, body.to, body.template_name,
    )


# -- Payments -------------------------------------------------------

@app.post("/payments/link")
async def route_create_payment_link(body: PaymentLinkBody,
                                    _=Depends(require_admin)):
    return await create_payment_link(
        phone_number_id=body.phone_number_id,
        user_phone=body.user_phone, amount_paise=body.amount_paise,
        purpose=body.purpose, description=body.description,
        metadata=body.metadata, send_on_whatsapp=body.send_on_whatsapp,
        access_token=body.access_token,
    )


@app.post("/payments/upi-intent")
async def route_upi_intent(body: UpiIntentBody, _=Depends(require_admin)):
    return {"intent": build_upi_intent(
        body.vpa, body.payee_name, body.amount_paise, body.note,
    )}


@app.get("/payments/order")
async def route_get_order(order_id: str, _=Depends(require_admin)):
    doc = await get_order(order_id)
    return {"ok": bool(doc), "order": doc}


@app.get("/payments/orders")
async def route_list_orders(phone_number_id: str, limit: int = 100,
                            _=Depends(require_admin)):
    return {"orders": await list_orders(phone_number_id, limit)}


@app.get("/payments/revenue")
async def route_revenue_summary(phone_number_id: str, days: int = 30,
                                _=Depends(require_admin)):
    return await get_revenue_summary(phone_number_id, days)


@app.post("/webhook/razorpay")
async def route_razorpay_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(default=None),
):
    raw = await request.body()
    return await handle_razorpay_webhook(raw, x_razorpay_signature or "")


# -- Booking --------------------------------------------------------

@app.post("/calendars")
async def route_create_calendar(body: CalendarCreate,
                                _=Depends(require_admin)):
    return await create_calendar(
        phone_number_id=body.phone_number_id, name=body.name,
        slot_minutes=body.slot_minutes, weekly_pattern=body.weekly_pattern,
        timezone_name=body.timezone_name,
        requires_payment=body.requires_payment,
        payment_amount_paise=body.payment_amount_paise,
    )


@app.get("/calendars")
async def route_list_calendars(phone_number_id: str,
                               _=Depends(require_admin)):
    return {"calendars": await list_calendars(phone_number_id)}


@app.patch("/calendars")
async def route_update_calendar(body: CalendarUpdate,
                                _=Depends(require_admin)):
    return await update_calendar(body.calendar_id, body.updates)


@app.get("/calendars/availability")
async def route_get_availability(calendar_id: str,
                                 from_date: str, to_date: str,
                                 _=Depends(require_admin)):
    return await get_availability(calendar_id, from_date, to_date)


@app.post("/bookings")
async def route_create_booking(body: BookingCreate,
                               _=Depends(require_admin)):
    return await create_booking(
        calendar_id=body.calendar_id, user_phone=body.user_phone,
        slot_start_iso=body.slot_start_iso,
        customer_name=body.customer_name, notes=body.notes,
        access_token=body.access_token,
    )


@app.post("/bookings/cancel")
async def route_cancel_booking(body: BookingCancel,
                               _=Depends(require_admin)):
    return await cancel_booking(body.booking_id, body.reason)


@app.get("/bookings")
async def route_list_bookings(phone_number_id: str,
                              calendar_id: Optional[str] = None,
                              status: Optional[str] = None,
                              _=Depends(require_admin)):
    return {"bookings": await list_bookings(
        phone_number_id, calendar_id, status,
    )}


# -- Analytics ------------------------------------------------------

@app.get("/analytics/summary")
async def route_analytics_summary(phone_number_id: str, days: int = 30,
                                  _=Depends(require_admin)):
    return await get_dashboard_summary(phone_number_id, days)


@app.get("/analytics/volume")
async def route_message_volume(phone_number_id: str, days: int = 30,
                               _=Depends(require_admin)):
    return {"volume": await get_message_volume(phone_number_id, days)}


@app.get("/analytics/delivery")
async def route_delivery_funnel(phone_number_id: str, days: int = 30,
                                _=Depends(require_admin)):
    return await get_delivery_funnel(phone_number_id, days)


@app.get("/analytics/conversion")
async def route_conversion_funnel(phone_number_id: str, days: int = 30,
                                  _=Depends(require_admin)):
    return await get_conversion_funnel(phone_number_id, days)


@app.get("/analytics/revenue-by-day")
async def route_revenue_by_day(phone_number_id: str, days: int = 30,
                               _=Depends(require_admin)):
    return {"rows": await get_revenue_by_day(phone_number_id, days)}


@app.get("/analytics/revenue-by-purpose")
async def route_revenue_by_purpose(phone_number_id: str, days: int = 30,
                                   _=Depends(require_admin)):
    return {"rows": await get_revenue_by_purpose(phone_number_id, days)}


@app.get("/analytics/campaigns")
async def route_campaign_perf(phone_number_id: str,
                              _=Depends(require_admin)):
    return {"rows": await get_campaign_performance(phone_number_id)}


@app.get("/analytics/agents")
async def route_agent_perf(phone_number_id: str, days: int = 30,
                           _=Depends(require_admin)):
    return {"rows": await get_agent_performance(phone_number_id, days)}


# -- Subscriptions + enforcement -----------------------------------

@app.get("/plans")
async def route_list_plans():
    return {"plans": await list_plans()}


@app.get("/subscription")
async def route_active_subscription(account_id: str,
                                    _=Depends(require_admin)):
    return await get_active_subscription(account_id)


@app.post("/subscription")
async def route_create_subscription(body: SubscribeBody,
                                    _=Depends(require_admin)):
    return await create_subscription(
        account_id=body.account_id, plan_id=body.plan_id,
        owner_phone=body.owner_phone, owner_email=body.owner_email,
    )


@app.post("/subscription/change")
async def route_change_plan(body: ChangePlanBody,
                            _=Depends(require_admin)):
    return await change_plan(
        account_id=body.account_id, new_plan_id=body.plan_id,
        owner_phone=body.owner_phone, owner_email=body.owner_email,
    )


@app.post("/subscription/cancel")
async def route_cancel_subscription(subscription_id: str,
                                    _=Depends(require_admin)):
    return await cancel_subscription(subscription_id)


@app.get("/invoices")
async def route_list_invoices(account_id: str,
                              _=Depends(require_admin)):
    return {"invoices": await list_invoices(account_id)}


@app.get("/usage")
async def route_usage_summary(account_id: str,
                              _=Depends(require_admin)):
    return await get_usage_summary(account_id)


@app.post("/webhook/subscriptions")
async def route_sub_webhook(
    request: Request,
    x_razorpay_signature: Optional[str] = Header(default=None),
):
    raw = await request.body()
    return await handle_subscription_webhook(raw, x_razorpay_signature or "")


# ══════════════════════════════════════════════════════════════════
# SECTION E — TIER-2/3/4/5 ROUTE MOUNTS
# ══════════════════════════════════════════════════════════════════
# Tier 2 and Tier 3 feature modules expose their HTTP surface via the
# ``routers_tier2`` and ``routers_tier3`` APIRouter aggregators.
# Tier 4/5 modules currently ship as helpers only; bolt on a
# ``routers_tierN.py`` and mount it here when they graduate.
#
# See docs/ROADMAP_TIER2_5.md for the complete list and each module's
# docstring for per-feature helper signatures.

import routers_tier2  # noqa: E402
import routers_tier3  # noqa: E402

app.include_router(routers_tier2.router)
app.include_router(routers_tier3.router)


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)


# ══════════════════════════════════════════════════════════════════
# SECTION F — PHASE 4 AI / POWER ROUTES
# ══════════════════════════════════════════════════════════════════
import ai_pipeline          # noqa: E402,F401
import contact_segments     # noqa: E402,F401
import automation_engine    # noqa: E402,F401
import multi_channel        # noqa: E402,F401
import webhooks_advanced    # noqa: E402,F401
import routers_tier4        # noqa: E402

app.include_router(routers_tier4.router)

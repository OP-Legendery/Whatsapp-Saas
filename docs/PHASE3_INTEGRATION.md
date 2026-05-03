# BotSphere AI — Phase 3 Integration Guide

**Tier 1 (Blocker) features delivered in this package:**

| # | Feature | Backend file | Frontend page |
|---|---|---|---|
| 1 | Meta template submission + approval tracker | `meta_compliance.py` | `MetaCompliance.tsx` |
| 2 | Opt-in / consent ledger | `meta_compliance.py` | `MetaCompliance.tsx` |
| 3 | Webhook challenge verification + signature check | `meta_compliance.py` | — |
| 4 | Per-WABA rate limiter (token bucket) + outbound queue | `meta_compliance.py` | — |
| 5 | Customer onboarding wizard (6 guided steps) | `onboarding_wizard.py` | `Onboarding.tsx` |
| 6 | Razorpay / UPI payment backend + webhook | `payments.py` | `Payments.tsx` |
| 7 | Booking slot engine (double-booking safe, payment-gated) | `booking_engine.py` | `Booking.tsx` |
| 8 | Real analytics (volume, delivery, conversion, revenue) | `analytics_engine.py` | `RealAnalytics.tsx` |
| 9 | Razorpay Subscriptions + invoices | `subscriptions.py` | `Subscription.tsx` |
| 10 | Plan enforcement middleware (quotas + feature gates + watermark) | `plan_enforcement.py` | `Subscription.tsx` |

Everything else in your master list (Tier 2–5) is **documented with
implementation notes** in `ROADMAP_TIER2_5.md`.

---

## 1. File placement

```
backend/                       (next to main.py)
  meta_compliance.py
  onboarding_wizard.py
  payments.py
  booking_engine.py
  analytics_engine.py
  subscriptions.py
  plan_enforcement.py
  main_additions_phase3.py     (reference only — copy sections into main.py)

frontend/src/components/
  Layout.tsx                   (OVERWRITE existing file)

frontend/src/
  main.tsx                     (OVERWRITE existing file)

frontend/src/pages/
  MetaCompliance.tsx
  Onboarding.tsx
  Payments.tsx
  Booking.tsx
  RealAnalytics.tsx
  Subscription.tsx
```

## 2. main.py wiring

Open `main_additions_phase3.py` and copy:

* **Section A** (imports) → top of `main.py`, after your Phase 2 imports.
* **Section B** (route handler functions + pydantic models) →
  anywhere in `main.py` above the `if __name__ == "__main__"` block.
* **Section C** (route bindings) → where you register your other
  routes. Example:

```python
app.post("/templates/submit", route_submit_template)
app.get ("/templates",        route_list_templates)
# … etc
```

* **Section D** (scheduler jobs) → inside your `start_scheduler()` call
  in `utils.py`. Adds an every-10s outbound queue drainer, plus boot-time
  calls for `ensure_booking_indexes()`, `seed_plans()`, and
  `register_booking_with_payments()`.

## 3. Webhook endpoints to configure in Meta & Razorpay

| Provider | Endpoint | Verify |
|---|---|---|
| Meta WhatsApp | `POST /webhook/meta` | `GET /webhook/meta` returns challenge |
| Razorpay Payments | `POST /webhook/razorpay` | signs with `RAZORPAY_WEBHOOK_SECRET` |
| Razorpay Subscriptions | `POST /webhook/subscriptions` | same secret |

## 4. Environment variables

All are optional in dev — missing ones fall back to mock / sandbox
behaviour so the UI keeps working. In production set every one.

```bash
# Meta
META_GRAPH_BASE=https://graph.facebook.com/v20.0
META_WEBHOOK_VERIFY_TOKEN=<your random string, used by Meta webhook setup>
META_APP_SECRET=<from Meta App → Settings → Basic>

# Razorpay (Payments + Subscriptions)
RAZORPAY_KEY_ID=<rzp_live_... or rzp_test_...>
RAZORPAY_KEY_SECRET=<from Razorpay dashboard>
RAZORPAY_WEBHOOK_SECRET=<set when you create the webhook in Razorpay dashboard>
```

## 5. New Mongo collections (auto-created on first use)

`meta_templates`, `opt_in_log`, `rate_limit_buckets`, `outbound_queue`,
`onboarding_state`, `payment_orders`, `payment_ledger`, `calendars`,
`bookings`, `plans`, `subscriptions`, `invoices`, `plan_usage`.

A **unique partial index** on `bookings` (`calendar_id`, `slot_start_iso`)
is created by `booking_engine.ensure_indexes()` on boot. This is what
prevents double-booking under concurrency.

## 6. Wire outbound sends through the rate limiter

Everywhere in your code that sends an outbound WhatsApp message, prefer
the new queue:

```python
from meta_compliance import enqueue_message

await enqueue_message(
    phone_number_id=pid,
    access_token=token,
    to=user_phone,
    message_type="text",
    payload={"body": "..."},
    requires_consent=True,          # False for transactional/OTP messages
    template_name="welcome_v1",     # if sending a template
    template_language="en_US",
)
```

The scheduler drains the queue every 10 seconds at the WABA tier rate,
retrying with exponential backoff on failure (max 5 attempts, then `failed`).

For transactional messages (payment confirmations, booking receipts)
pass `requires_consent=False` so the opt-in check is skipped.

## 7. Plan enforcement

Where you count an outbound-message-send event:

```python
from plan_enforcement import check_and_increment_message_quota

allowed, reason = await check_and_increment_message_quota(account_id, n=1)
if not allowed:
    raise HTTPException(402, detail={"reason": reason,
                                     "upgrade_url": "/subscription"})
```

For feature-gated pages/endpoints (payments, booking, AI):

```python
from plan_enforcement import require_feature_or_402

await require_feature_or_402(account_id, "payments")
```

For the free-tier watermark (your `DOMINATION_PLAN.md` called this out
as item #1 growth loop):

```python
from plan_enforcement import apply_watermark_if_free

body = await apply_watermark_if_free(account_id, body)
await enqueue_message(..., payload={"body": body})
```

## 8. What to run on first deploy

```bash
# 1. Install any new Python deps (already in your Phase 1 stack, just checking)
pip install httpx

# 2. Seed the plan catalogue
python -c "import asyncio; from subscriptions import seed_plans; asyncio.run(seed_plans())"

# 3. Start the app — scheduler boots and creates indexes automatically.
```

## 9. Sanity-check checklist

- [ ] `/onboarding` page loads, can start and progress through all 6 steps
- [ ] `/meta-compliance` — submit a fake template with un-configured creds,
      see it land as `ERROR` (expected) and list correctly
- [ ] `/meta-compliance` — record an opt-in for a test phone, confirm
      `/optin/status` returns `{"opted_in": true}`
- [ ] `/webhook/meta?hub.mode=subscribe&hub.verify_token=<token>&hub.challenge=foo`
      → returns `foo` with `META_WEBHOOK_VERIFY_TOKEN` set to `<token>`
- [ ] `/payments` — create a payment link in mock mode, verify it
      appears with `short_url` starting with `https://botsphere.ai/pay/mock/`
- [ ] `/booking` — create a calendar, check availability shows 7 days of
      slots, book one, try booking the same slot → second booking fails
      with `slot_already_booked`
- [ ] `/analytics` — loads instantly with 0s / empty charts on a fresh DB,
      no console errors, and populates once messages exist
- [ ] `/subscription` — plan catalogue lists all 5 plans with correct
      prices; `/usage` responds with the Free plan active

---

## What you'll still need to do yourself (or in Phase 4)

See `ROADMAP_TIER2_5.md`. Key next steps in order of ROI:

1. **Live Agent Inbox upgrades** (canned replies, internal notes, agent
   assignment) — retention killer if missing.
2. **AI response suggestions** — your differentiator vs Wati/AiSensy.
3. **Shopify / WooCommerce / Google Sheets integrations** — each unlocks
   a new customer segment.
4. **Flow Builder condition + variable + API-call nodes** — parity
   feature, common churn cause.
5. **QR code + click-to-WhatsApp tracker** — cheap marketing feature.

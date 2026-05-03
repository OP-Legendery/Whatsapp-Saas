# BotSphere AI — Phase 3 Package

This zip contains every Tier 1 blocker feature from your master list,
plus a roadmap document for everything in Tiers 2–5.

## Package contents

```
backend/
  meta_compliance.py           # templates + opt-in + rate limiter + queue
  onboarding_wizard.py         # 6-step Meta WABA setup
  payments.py                  # Razorpay links + UPI intent + webhook
  booking_engine.py            # slots, calendars, double-booking safe
  analytics_engine.py          # volume, delivery, conversion, revenue
  subscriptions.py             # Razorpay Subscriptions + invoices
  plan_enforcement.py          # quota middleware + feature gates + watermark
  main_additions_phase3.py     # routes + pydantic + integration snippets

frontend/
  Layout.tsx                   # overwrite frontend/src/components/Layout.tsx
  main.tsx                     # overwrite frontend/src/main.tsx
  pages/
    MetaCompliance.tsx
    Onboarding.tsx
    Payments.tsx
    Booking.tsx
    RealAnalytics.tsx          # replaces the placeholder /analytics route
    Subscription.tsx

PHASE3_INTEGRATION.md          # step-by-step integration guide
ROADMAP_TIER2_5.md             # the ~90 features NOT shipped here
README.md                      # this file
```

## Quick start

1. Read `PHASE3_INTEGRATION.md` end-to-end.
2. Copy files to the locations listed in section 1 of that guide.
3. Wire up `main.py` using `main_additions_phase3.py` (sections A–D).
4. Set the environment variables in section 4 of the guide.
5. Start the app. On first boot:
   - Plan catalogue is seeded.
   - Booking double-booking index is created.
   - Outbound queue drainer starts ticking every 10 s.

## What's deliberately missing

The master feature list you sent contained ~100 features. Tier 2–5
(~90 features) are **not** in this package. See `ROADMAP_TIER2_5.md`
for where each one plugs in and how much work it is.

Shipping everything at once would have produced shallow, untested
stubs. This package instead ships the Tier 1 blockers at production
quality: compliance, billing, payments, booking, real analytics.

Without these, you cannot launch at all. With these, you can.

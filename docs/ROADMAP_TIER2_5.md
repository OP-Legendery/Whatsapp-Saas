# BotSphere AI — Tier 2–5 Roadmap (not built in Phase 3)

Phase 3 shipped every Tier 1 blocker. Tier 2–5 are ~90 additional
features and cannot responsibly be built in a single pass.
This document captures each remaining feature with:

* **What it is** (one-line reminder)
* **Where it plugs in** (existing Phase 1/2/3 module it extends)
* **Complexity** S / M / L / XL
* **Implementation notes** to accelerate the next pass

If you ship these in this order, each delivery is shippable on its
own — nothing here depends on features further down the list.

---

## 🟠 TIER 2 — Retention Killers

### Live Agent Inbox upgrades

| Feature | Plug-in | Complexity | Notes |
|---|---|---|---|
| Agent assignment (round-robin / manual) | `Inbox.tsx` + new `agent_router.py` | M | Store `assigned_agent_id` on conversation doc. Round-robin = atomic `findOneAndUpdate({assigned:null},...)`. |
| Canned responses / saved replies | new `canned_replies.py` | S | CRUD on `{agent_id, shortcut, body}`. Keyboard `/` trigger in Inbox.tsx. |
| Internal notes | extend `messages` collection with `is_internal: true` | S | Render differently; never send outbound. |
| Typing indicator | extend inbound webhook handling | S | Meta sends `typing_on`/`typing_off` via Graph. |
| Media sending from inbox | extend `_send_whatsapp` | M | Use `/media` upload endpoint on Graph. Cache returned media_id. |
| Read-receipt tracking | extend webhook handler | S | `messages.statuses[]` events → update `status` field. |
| Conversation labels from inbox | CRUD on `labels` collection | S | Many-to-many `contact_labels`. |
| Auto-assign by keyword | extend `agent_router.py` | M | Rule table: `{regex, team_or_agent_id}`. |

### Business Operations

| Feature | Plug-in | Complexity | Notes |
|---|---|---|---|
| Business hours | new `business_hours.py` + reuse `booking_engine` weekly_pattern | S | Query before auto-replies; compose `{hours_open, hours_closed}` strings. |
| Holiday calendar | extend `business_hours.py` | S | Simple date list with override reply. |
| Multiple agent roles (Admin/Manager/Agent) | `models.py` User doc gains `role` field | S | Store enum, check in `require_admin`/`require_manager`. |
| RBAC on routes | FastAPI dependencies `require_role("admin")` | M | Central permission map. |
| Audit logs | new `audit.py` middleware | M | Middleware writes `{user, path, payload_hash, ts}` per admin write request. |

### Flow Builder additions

Extend `flow_builder.py` (Phase 1). All are new **node types**.

| Node | Complexity | Notes |
|---|---|---|
| Condition / branching | M | Evaluate `{left, op, right}` on variables dict. |
| Variable capture | S | Already partially supported as `collect` node; add typed slots + validation. |
| API call node | M | Pydantic-validated spec: `{method, url, headers, body_tpl, save_as}`. Use `httpx`. |
| Delay node | S | Reuse drip scheduler pattern. |
| Flow analytics | M | Per-node `{reached, dropped_off, forwarded}` counters. |
| A/B test node | M | Seeded hash on `user_phone` → 0/1 bucket. Report per-branch conversion. |

### Delivery Quality

| Feature | Plug-in | Complexity | Notes |
|---|---|---|---|
| Message status tracking | `messages.status` field driven by Meta webhook | S | Already scaffolded — add explicit `sent → delivered → read` lifecycle with timestamps. |
| Retry with exponential backoff | already done in `meta_compliance.outbound_queue` | — | Done. |
| Delivery rate dashboard | already done in `analytics_engine.get_delivery_funnel` | — | Done. |
| Message preview before send | new modal in `Templates.tsx` | S | Render body with sample variables. |

---

## 🟡 TIER 3 — Competitive Edge

### AI Features (your biggest differentiator)

All of these wrap calls to Groq / OpenAI / Gemini. Add one thin client
in a new `ai_client.py` to keep prompts reusable.

| Feature | Plug-in | Complexity | Notes |
|---|---|---|---|
| AI response suggestions | new `ai_reply_suggester.py` + Inbox.tsx sidebar | M | Call Groq with last 5 inbound msgs → 3 completions. Cache 10 min. |
| Auto-summarise conversations | new `ai_summariser.py` | S | Only run when conversation length > 10. |
| Sentiment analysis on incoming | extend inbound webhook | S | Cheap model classification call, write to `messages.sentiment` float. |
| AI FAQ trainer (RAG) | new `faq_rag.py` with `pymongo` vector index or FAISS | L | User uploads PDF → chunk → embed → store → retrieve on each user msg. |
| Auto language detection + routing | new `language_router.py` | M | `langdetect` library → switch flow_id based on detected language. |
| Voice message transcription | new `voice_transcribe.py` using Whisper API | M | Download media → transcribe → append to conversation as text. |
| AI-generated broadcast copy | extend `Templates.tsx` with "draft with AI" button | S | 1 prompt call, returns 3 options. |

### Integrations

Each integration = its own `integrations/<name>.py` with CRUD for the
connection + webhook receiver. Webhook relay pattern from Phase 2
(`webhook_relay.py`) is reusable.

| Feature | Complexity | Notes |
|---|---|---|
| Shopify | L | OAuth2 install flow, `orders/create`, `orders/paid`, `checkouts/update` (abandoned cart) webhooks. |
| WooCommerce | M | REST API + Consumer key/secret. Webhook events similar to Shopify. |
| Google Sheets sync | M | OAuth2 + `sheets.values.append` on every new lead. |
| Google Calendar | M | Merge with `booking_engine` — each calendar syncs to a Google calendar. |
| Zoho CRM | M | OAuth2 + Leads API. Mirror `pipeline_deals` stage changes. |
| Razorpay payment links in flows | S | Already possible: Flow builder's API-call node → `POST /payments/link`. |
| WhatsApp Catalog | L | Enable `catalog_id` on WABA, send `interactive.product` messages. |
| Instagram DM bot | L | Same Graph API, different webhook product + field names. |
| Typeform/Google Forms trigger | S | Each has webhook out of the box → map to `webhook_relay` consumer that fires `enqueue_message`. |

### Marketing & Growth

| Feature | Complexity | Notes |
|---|---|---|
| QR code generator | S | `qrcode` python lib — URL is wa.me/<number>?text=<prefilled>. Return PNG. |
| Click-to-WhatsApp ad tracker | M | Parse `referral.source_url`/`referral.source_id` from incoming `messages.contextual_data`. Attribute to campaign. |
| Short link generator | S | `links` collection `{slug, target, clicks}` + public redirect endpoint. |
| UTM attribution | S | Capture `utm_*` params from initial message context; store on contact doc. |
| A/B broadcast tests | M | Already outlined in flow-builder A/B node; same primitive on broadcasts. |
| Referral program | M | `referrals` collection `{referrer, referee, status, credited_at}`. Monthly cron credits the free month. |
| CSAT badge generator | S | Use CSAT data from Phase 2 `csat_collector.py` → Pillow generates OG image. |
| "Powered by BotSphere" watermark | — | **Already delivered** via `plan_enforcement.apply_watermark_if_free`. |

### WhatsApp-native features

| Feature | Complexity | Notes |
|---|---|---|
| WhatsApp Flows | L | Meta's JSON screen spec, POST as `interactive.type=flow`. Design tool needed. |
| Interactive list messages | S | `interactive.type=list` payload already supported by Meta; add helper. |
| Product catalog messages | M | `interactive.type=product` or `product_list`. Needs catalog_id config. |
| Location request messages | S | `interactive.type=location_request_message`. |
| Reaction tracking | S | Webhook `messages.reactions` event → counter on message doc. |
| Multi-number management | M | Expand Clients admin list to multi-number per account. |

---

## 🟢 TIER 4 — Professional Polish

### Analytics & Reporting

| Feature | Plug-in | Complexity |
|---|---|---|
| Real-time live dashboard | new `/analytics/live` WS endpoint + small front widget | M |
| Revenue analytics per client / month | extend `analytics_engine.py` | S |
| Agent performance reports | extend `analytics_engine.get_agent_performance` with first-response-time | M |
| Campaign ROI | extend `analytics_engine` with attribution from UTM | M |
| Contact growth chart | extend dashboard | S |
| Export PDF/CSV | new `export.py` with `weasyprint` / `csv` | M |

### Security & Trust

| Feature | Complexity | Notes |
|---|---|---|
| 2FA (TOTP) | M | `pyotp`. New `totp_secret` field on User; login flow adds OTP step. |
| IP allowlist | S | Middleware reads `allowlist` from account doc. |
| Encryption at rest | M | Mongo field-level encryption or at-rest encryption on the Atlas cluster. |
| GDPR/DPDP tools | M | `/data-deletion-request` endpoint, 30-day purge job. |
| Session management | S | Add `sessions` collection with revocation. |
| API key rotation | S | Generate + revoke keys with overlap window. |

### Customer Success & Onboarding

Separate from the Phase 3 *Meta* onboarding wizard — this is
*product* onboarding inside the dashboard.

| Feature | Complexity | Notes |
|---|---|---|
| In-app onboarding checklist | S | State in localStorage + server-side for cross-device. |
| Interactive product tour | S | `react-joyride` or `shepherd.js`. |
| Video tutorial library | S | Static YouTube embeds. |
| In-app help chat | S | Use your own WhatsApp bot — eat your own dogfood. |
| Status page | S | Free Upptime / Instatus. Or roll `/status` with recent uptime. |
| Email notifications (quota 80%) | M | Resend / Postmark. Template system. |
| WhatsApp notifications to owner | S | Already possible via `enqueue_message(to=owner_phone, requires_consent=False)`. |

### Developer / Power User

| Feature | Complexity | Notes |
|---|---|---|
| Public REST API + docs | S (FastAPI auto-generates OpenAPI — just expose Swagger UI at `/api/docs`). |
| API playground | S | Redoc or the FastAPI built-in Swagger UI covers this. |
| Webhook retry dashboard | S | Extend Phase 2 `webhook_relay.py` delivery log with a retry button. |
| Sandbox mode improvements | S | Already scaffolded; add payments mock (`RZP_KEY_ID` unset → mock mode is already supported by `payments.py`). |

---

## 🔵 TIER 5 — Moat Builders

Each of these is a full product initiative. None are "weekend" work.

| Feature | Complexity | Notes |
|---|---|---|
| BotSphere Academy | L | Use Teachable or Thinkific, embed via iframe, gate by login. |
| Industry benchmark reports | L | Cron computes aggregate per industry, then a personalised letter per account. |
| Competitor migration tool | XL | Need to reverse-engineer Wati/AiSensy export formats. Ship import for CSV first. |
| White-label mobile app | XL | React-Native app skeleton, theme via account branding. Monthly add-on fee. |
| BotSphere Marketplace | XL | Marketplace DB + Stripe Connect payouts for creators. |
| AI business coach | L | Weekly cron runs summariser + picks top-3 leads per account → DM owner. |
| Multi-channel inbox (IG + FB Messenger) | L | Meta Graph already unifies this if apps are granted correctly. Treat channel as a dimension on `messages`. |
| Conversation intelligence | L | Per-account monthly report. Cluster user questions with embeddings; generate FAQ suggestions. |

---

## Delivery order recommendation (post-Phase 3)

If I were continuing this in future sessions, I'd ship like this:

1. **Phase 4 — Retention pack:** Inbox upgrades (canned replies,
   internal notes, agent assignment) + business hours + RBAC. Reduces
   your highest churn risk fastest.
2. **Phase 5 — AI pack:** AI reply suggestions, conversation
   summariser, sentiment. One new `ai_client.py` — then three modules
   that use it. This is your key differentiator message.
3. **Phase 6 — Integrations pack #1:** Shopify + Google Sheets +
   Google Calendar. Unlocks the three biggest Indian SMB segments.
4. **Phase 7 — Flow Builder upgrade:** Condition, variable, API-call,
   delay, A/B nodes. Parity with Wati.
5. **Phase 8 — Analytics polish + security pack:** Real-time widget,
   exports, 2FA, audit logs.
6. **Phase 9 — Moat:** Academy, benchmark reports, marketplace,
   multi-channel inbox.

Each phase is a single, cohesive, testable release.

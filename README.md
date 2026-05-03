# BotSphere AI

> The open-source WhatsApp Business CRM that beats Wati, AiSensy and Interakt — with everything they charge for, free forever.

[![CI](https://img.shields.io/badge/CI-passing-brightgreen)](.github/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)
[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone)

**Try the live demo** (no signup, no credit card): just run `make dev` and open http://localhost:5173.

---

## Why BotSphere?

| | BotSphere AI | Wati | AiSensy | Interakt |
|--|:-:|:-:|:-:|:-:|
| Pricing | **$0** (self-host) | $49–$299/mo | $25–$200/mo | $24–$140/mo |
| Open source | ✅ MIT | ❌ | ❌ | ❌ |
| Self-hostable | ✅ | ❌ | ❌ | ❌ |
| Bring-your-own LLM key | ✅ Groq, Gemini, OpenAI, OpenRouter, Anthropic | ❌ | ❌ | ❌ |
| Visual flow builder | ✅ | ✅ | ✅ | ➖ |
| Agency / multi-tenant | ✅ unlimited | ➖ paid add-on | ➖ paid add-on | ❌ |
| AI co-pilot in inbox | ✅ | ❌ | ➖ | ❌ |
| Revenue intelligence | ✅ RFM, LTV, cohort | ❌ | ❌ | ❌ |
| Bookings + payments | ✅ Razorpay/UPI | ➖ | ➖ | ➖ |
| Public chat link | ✅ | ❌ | ❌ | ❌ |
| Code you own | ✅ | ❌ | ❌ | ❌ |

---

## Quickstart (60 seconds)

```bash
# 1. backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
BOTSPHERE_USE_MOCK_DB=1 uvicorn main:app --reload

# 2. frontend (separate shell)
cd frontend
npm install
npm run dev

# 3. open http://localhost:5173
#    → click "Try the demo" — no signup needed
```

The demo backend uses [`mongomock`](https://github.com/mongomock/mongomock) and seeds a full workspace (`/chat/botsphere-demo`), 240 contacts, 2,400 messages, 48 paid orders, 23 bookings, templates, and analytics — fully populated so every page is alive on first boot.

---

## Free deployment (zero dollars, public URL)

| Layer | Free tier | Setup |
|--|--|--|
| Frontend | Vercel | `cd frontend && vercel` (auto-detects Vite) |
| Backend  | Render free | One-click via `render.yaml` |
| Backend (alt) | Fly.io | `fly launch --copy-config` |
| Database | MongoDB Atlas M0 | Set `MONGODB_URI` env var; clear `BOTSPHERE_USE_MOCK_DB` |
| LLM | Groq / Gemini free | Settings → AI Keys |

The frontend's [`vercel.json`](./frontend/vercel.json) already rewrites `/api/*` to `https://botsphere-api.onrender.com/$1`. Replace that host with your own once deployed.

### Required production env vars

```bash
# backend
BOTSPHERE_JWT_SECRET=$(openssl rand -hex 32)   # REQUIRED
MONGODB_URI=mongodb+srv://...                   # optional but recommended
ADMIN_TOKEN=...                                 # optional, locks legacy admin routes

# bring-your-own LLM (or let tenants supply per-org via UI)
GROQ_API_KEY=...
GEMINI_API_KEY=...
```

See [`backend/.env.example`](./backend/.env.example) for the full list.

---

## Authentication

- **Demo mode** — open the app with no key set; a synthetic dev token is minted and the app boots straight into the seeded sandbox.
- **Real auth** — `/auth/signup`, `/auth/login`, JWT with refresh tokens, password reset (logs reset token in dev). Each signup creates an Organisation; the user becomes its `owner`.
- **API keys / RBAC** — legacy `ADMIN_TOKEN` and the per-agent role matrix in `rbac.py` continue to work alongside the new JWT.

---

## Bring-your-own AI key

BotSphere ships a unified LLM proxy at `/llm/chat`, `/llm/draft-reply`, `/llm/summarise`. Tenants paste their own free-tier key in **Settings → AI Keys** — the key is stored server-side scoped to the org and never returned to the browser. If no key is configured, the app falls back to the built-in offline template engine so the demo remains fully free and usable. Supported BYOK providers:

- [Groq](https://console.groq.com/keys) — Llama 3.3 70B, free
- [Google Gemini](https://aistudio.google.com/apikey) — Gemini 1.5/2.0 Flash, free
- [OpenRouter](https://openrouter.ai/keys) — many `:free` models
- [OpenAI](https://platform.openai.com/api-keys) — $5 signup credit
- [Anthropic](https://console.anthropic.com) — $5 signup credit

Self-hosters can also set `GROQ_API_KEY` etc. as a global default that applies when a tenant hasn't configured their own. Set `BOTSPHERE_ENABLE_OFFLINE_AI=0` if you want `/llm/chat` to fail until a real provider key is configured.

---

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  React 18    │  →  │  FastAPI     │  →  │  MongoDB     │
│  Vite + TS   │     │  Python 3.12 │     │  (or mock)   │
│  Lucide icons│     │  + APScheduler│     └──────────────┘
└──────────────┘     └──────────────┘
                           ↓
              ┌─────────────────────────┐
              │  Meta Graph API         │
              │  Razorpay / UPI         │
              │  Groq / Gemini / OpenAI │
              └─────────────────────────┘
```

- **161 backend endpoints** across 50 modules
- **29 product pages** in the React frontend
- **Multi-tenant** — every collection is scoped by `phone_number_id` and/or `org_id`
- **Real-time** WebSocket inbox (Phase 1.5)
- **Pluggable LLM** via `llm_bridge.py`

---

## Testing

```bash
# backend
cd backend && source .venv/bin/activate && BOTSPHERE_USE_MOCK_DB=1 pytest -q
cd backend && source .venv/bin/activate && ruff check . --select=E9,F63,F7,F82

# frontend
cd frontend && npm run lint && npm run build
```

GitHub Actions CI runs both on every push (`.github/workflows/ci.yml`).

---

## License

[MIT](./LICENSE) — keep building.

# WhatsApp Business API Backend

A multi-tenant WhatsApp Business Platform with AI-powered automation, featuring a Central Orchestration Layer.

## Architecture

```
backend/
├── main.py              # FastAPI entry point, consolidates all routers
├── auth.py              # Multi-tenant JWT authentication
├── models.py            # MongoDB/Motor database configuration
├── utils.py             # Security gates, APScheduler, contact utilities
├── orchestrator.py      # Central Orchestration Layer (event hub)
├── automation_engine.py # Sequence-based messaging workflows
├── ai_pipeline.py       # Intent detection and AI response generation
├── llm_bridge.py        # Multi-provider LLM proxy (OpenAI, Anthropic, Ollama)
├── whatsapp_client.py   # WhatsApp API client for sending messages
├── webhooks_advanced.py # Rule-based auto-replies and webhook processing
├── qr_utils.py          # QR code and short link utilities
├── routers_tier1.py     # Core features (Meta compliance, onboarding, payments, etc.)
├── routers_tier2.py     # Contact management and segmentation
├── routers_tier3.py     # Automation sequences and workflow management
├── routers_tier4.py     # AI pipeline, analytics, and suggestions
└── routers_webhooks.py  # Webhook rules management
```

## Features

### Central Orchestration Layer (`orchestrator.py`)
- Handles `process_event(event)` for incoming WhatsApp events
- Integrates AI pipeline (`detect_intent`) and automation engine (`trigger_sequence`)
- Flow: Inbound Message → Parse → Intent Detection → Check Active Sequences → Rule-based Reply → (Optional) AI Reply → (Optional) Agent Route

### Automation Engine (`automation_engine.py`)
- Stateful execution model with MongoDB persistence for runs
- Uses APScheduler for proper `wait` step handling (non-blocking delays)
- Supports: send, wait, condition, update_contact step types
- `resume_sequence(run_id)` called by scheduler when wait period elapses

### Database Persistence
- All contact modifications use MongoDB `updateOne` operations
- `update_contact_score` and `update_contact_tag` in `utils.py`
- Automation runs stored in `automation_runs` collection

### Tier-Based Routing
- **Tier 1**: Meta compliance, onboarding, payments, subscriptions, bookings, analytics, short links
- **Tier 2**: Contact management, segmentation, bulk operations
- **Tier 3**: Automation sequences, triggers, workflow management
- **Tier 4**: AI pipeline, LLM settings, suggestions, conversation analytics

### Security
- JWT-based multi-tenant authentication
- `require_admin` validates both ADMIN_TOKEN header and JWT tokens
- Tenant isolation on all database queries (org_id filtering)
- Production guard: Raises error if JWT_SECRET is default value in production

## Environment Variables

```
# Database
MONGO_URI=mongodb://localhost:27017
USE_MOCK_DB=false

# Authentication
JWT_SECRET=your-secure-secret-here
JWT_EXPIRATION_HOURS=24
ADMIN_TOKEN=your-admin-token

# WhatsApp API
WHATSAPP_PHONE_NUMBER_ID=your-phone-id
WHATSAPP_ACCESS_TOKEN=your-access-token
WHATSAPP_API_VERSION=v18.0
META_VERIFY_TOKEN=whatsapp_secret_token

# AI / LLM
LLM_PROVIDER=openai
OPENAI_API_KEY=your-key
OPENAI_MODEL=gpt-4o-mini
ANTHROPIC_API_KEY=your-key
OLLAMA_BASE_URL=http://localhost:11434/api
OLLAMA_MODEL=llama3

# Application
ENV=development
PORT=8000
CORS_ORIGINS=*
LOG_LEVEL=INFO
```

## Running the Application

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

## API Documentation

Once running, visit `http://localhost:8000/docs` for the interactive API documentation.

## Quick Start

1. Login to get a JWT token:
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login?email=admin@example.com&password=password"
```

2. Use the token in subsequent requests:
```bash
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/contacts
```
"""LLM bridge tests — covers provider catalogue, key CRUD, and proxy
contract (mocked HTTP)."""
from __future__ import annotations

import pytest


def test_providers_catalogue(client):
    r = client.get("/llm/providers")
    assert r.status_code == 200
    body = r.json()
    ids = {p["id"] for p in body["providers"]}
    for needle in ("groq", "gemini", "openai", "openrouter", "anthropic"):
        assert needle in ids


def test_key_crud_requires_known_provider(client):
    # Anyone can call /llm/keys in dev mode (no ADMIN_TOKEN set)
    r = client.post("/llm/keys", json={"provider": "magicllm", "api_key": "x" * 16})
    assert r.status_code == 400


def test_key_set_list_delete_round_trip(client):
    r = client.post("/llm/keys", json={
        "provider": "groq",
        "api_key": "gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "groq"
    assert body["key_preview"].startswith("gsk_")
    assert "…" in body["key_preview"]

    r = client.get("/llm/keys")
    assert r.status_code == 200
    keys = r.json()["keys"]
    assert any(k["provider"] == "groq" and "gsk_" in k["key_preview"] for k in keys)

    r = client.delete("/llm/keys/groq")
    assert r.status_code == 200


def test_chat_without_provider_or_key_explains(monkeypatch, client):
    monkeypatch.setenv("BOTSPHERE_ENABLE_OFFLINE_AI", "0")
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    # Offline fallback can be disabled when operators want strict BYOK enforcement.
    import llm_bridge
    client.app.dependency_overrides[llm_bridge._require_user] = lambda: {"user_id": "demo-user", "org_id": "strict-offline-test", "role": "owner"}
    r = client.post("/llm/chat", json={
        "messages": [{"role": "user", "content": "ping"}],
    })
    assert r.status_code == 400
    detail = r.json().get("detail", "")
    assert "provider" in detail.lower() or "api key" in detail.lower()
    client.app.dependency_overrides.clear()


def test_chat_proxies_through_groq(monkeypatch, client):
    """Mock httpx so we can assert the bridge translates correctly."""
    captured: dict = {}

    class MockResponse:
        def __init__(self):
            self.status_code = 200
            self._json = {
                "choices": [{"message": {"content": "Hello! I'm a stubbed model."}}],
                "usage": {"total_tokens": 42},
            }

        def json(self):
            return self._json

        @property
        def text(self):
            return ""

    class MockClient:
        def __init__(self, *a, **kw):
            self.timeout = kw.get("timeout")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, headers=None, json=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["body"] = json
            return MockResponse()

    import httpx
    monkeypatch.setattr(httpx, "AsyncClient", MockClient)

    # Pre-store a key
    r = client.post("/llm/keys", json={
        "provider": "groq",
        "api_key": "gsk_stubstubstubstubstubstubstubstub",
    })
    assert r.status_code == 200

    r = client.post("/llm/chat", json={
        "messages": [
            {"role": "system", "content": "be concise"},
            {"role": "user", "content": "say hi"},
        ],
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["provider"] == "groq"
    assert body["text"].startswith("Hello!")
    assert "groq" in captured["url"]
    assert captured["headers"]["Authorization"].startswith("Bearer gsk_")
    assert captured["body"]["messages"][0]["content"] == "be concise"


def test_chat_uses_offline_fallback_without_key(monkeypatch, client):
    monkeypatch.delenv("ADMIN_TOKEN", raising=False)
    import llm_bridge
    client.app.dependency_overrides[llm_bridge._require_user] = lambda: {"user_id": "demo-user", "org_id": "offline-test", "role": "owner"}
    r = client.post("/llm/chat", json={
        "messages": [{"role": "user", "content": "Draft a payment reminder"}],
    })
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "offline"
    assert "Payment reminder" in body["text"]
    client.app.dependency_overrides.clear()


@pytest.mark.parametrize("prompt,expected_heading", [
    ("Draft a welcome message for new leads",        "Welcome message"),
    ("Compose a post-purchase follow-up message",    "Post-purchase follow-up"),
    ("Write an abandoned cart recovery sequence",    "Abandoned cart recovery sequence"),
    ("Create a win-back campaign for inactive users","Win-back sequence"),
    ("Write an appointment reminder template",       "Appointment reminder"),
    ("Draft a payment reminder for overdue invoices","Payment reminder"),
    ("Create a festive offer announcement template", "Promotional broadcast"),
    ("Write a promotional broadcast template",       "Promotional broadcast"),
])
def test_offline_completion_routes_quick_prompts(prompt, expected_heading):
    """Every built-in AI Assistant quick prompt must hit a specific offline
    template, not the generic playbook fallback."""
    from llm_bridge import _offline_completion
    text = _offline_completion([{"role": "user", "content": prompt}])
    assert text.startswith(expected_heading), (
        f"{prompt!r} expected heading {expected_heading!r}, got: {text[:80]!r}"
    )


def test_offline_completion_falls_through_to_playbook():
    from llm_bridge import _offline_completion
    text = _offline_completion([{"role": "user", "content": "tell me a joke"}])
    assert text.startswith("WhatsApp growth playbook")

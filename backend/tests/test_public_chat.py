"""Public chat widget — full visitor flow."""
from __future__ import annotations

import secrets


def _signup_and_get_org_slug(client) -> str:
    email = f"chat-host-{secrets.token_hex(4)}@example.com"
    r = client.post("/auth/signup", json={
        "email": email, "password": "supersecret-1234",
        "name": "Host", "org_name": "Public Chat Demo",
    })
    assert r.status_code == 200
    return r.json()["organisation"]["slug"]


def test_public_chat_full_flow(client):
    slug = _signup_and_get_org_slug(client)

    # config
    r = client.get(f"/public/chat/{slug}")
    assert r.status_code == 200
    cfg = r.json()
    assert cfg["org_slug"] == slug
    assert "welcome_message" in cfg
    assert cfg["brand_colour"]

    # start
    r = client.post(f"/public/chat/{slug}/start", json={
        "name": "Visitor Joe",
        "email": "joe@example.com",
        "initial_message": "Hi, do you ship to Mumbai?",
    })
    assert r.status_code == 200, r.text
    sid = r.json()["session_id"]
    assert sid

    # initial message visible
    r = client.get(f"/public/chat/{sid}/messages")
    assert r.status_code == 200
    msgs = r.json()["messages"]
    assert len(msgs) == 1
    assert msgs[0]["text"] == "Hi, do you ship to Mumbai?"
    assert msgs[0]["direction"] == "in"

    # send another message
    r = client.post(f"/public/chat/{sid}/message", json={"text": "And how long does delivery take?"})
    assert r.status_code == 200

    r = client.get(f"/public/chat/{sid}/messages")
    assert len(r.json()["messages"]) == 2

    # since-filter returns nothing when up-to-date
    last_ts = r.json()["messages"][-1]["created_at"]
    r = client.get(f"/public/chat/{sid}/messages?since={last_ts}")
    assert r.status_code == 200
    assert r.json()["messages"] == []

    # close
    r = client.post(f"/public/chat/{sid}/close")
    assert r.status_code == 200

    # subsequent messages rejected
    r = client.post(f"/public/chat/{sid}/message", json={"text": "Hello?"})
    assert r.status_code == 400


def test_unknown_org_404(client):
    r = client.get("/public/chat/this-does-not-exist-xyz")
    assert r.status_code == 404


def test_unknown_session_404(client):
    r = client.get("/public/chat/abc123/messages")
    assert r.status_code == 404

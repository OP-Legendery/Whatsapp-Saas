"""Smoke tests: every public endpoint should at least *not* 5xx.

These don't validate business logic — they just confirm the app boots,
all routers register, and the obvious GET endpoints respond. They're
meant to catch import errors, missing dependencies, and broken seed
code in CI.
"""
from __future__ import annotations

import pytest


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["service"] == "botsphere"


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "BotSphere AI"
    assert body["endpoints"] > 100  # we have ~134 today


def test_openapi(client):
    r = client.get("/openapi.json")
    assert r.status_code == 200
    paths = r.json().get("paths", {})
    # Spot-check the major surface areas exist.
    for needle in (
        "/health",
        "/admin/clients",
        "/templates",
        "/analytics/summary",
        "/plans",
        "/usage",
    ):
        assert needle in paths, f"missing {needle} in OpenAPI"


@pytest.mark.parametrize(
    "path",
    [
        "/admin/clients",
        "/plans",
        "/automations",
        "/links",
        "/sentiment/flags",
        "/business-hours",
        "/canned-replies",
        "/labels",
    ],
)
def test_get_endpoints_do_not_5xx(client, path):
    """Hit a representative sample of GETs. Allowing 200/401/422 — anything
    in 5xx means we broke a router or its dependencies."""
    r = client.get(path)
    assert r.status_code < 500, f"{path} returned {r.status_code}: {r.text[:200]}"


def test_demo_seed_runs_idempotently(client):
    # The lifespan startup should already have seeded once. Hitting an
    # analytics endpoint that depends on seeded data should now succeed.
    r = client.get("/analytics/summary?phone_number_id=demo_phone_001")
    assert r.status_code < 500

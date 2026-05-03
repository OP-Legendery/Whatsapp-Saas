"""End-to-end auth flow: signup → me → login → password reset."""
from __future__ import annotations

import secrets


def _email() -> str:
    """Unique email per test run so we don't trip the 409 conflict."""
    return f"user-{secrets.token_hex(4)}@example.com"


def test_signup_login_me_flow(client):
    email = _email()
    pw = "supersecret-1234"

    # signup
    r = client.post("/auth/signup", json={
        "email": email,
        "password": pw,
        "name": "Test User",
        "org_name": "Test Org",
    })
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    access = body["access_token"]
    refresh = body["refresh_token"]
    assert body["user"]["email"] == email
    assert body["user"]["role"] == "owner"
    assert body["organisation"]["name"] == "Test Org"

    # me with bearer
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert r.status_code == 200
    assert r.json()["user"]["email"] == email

    # me without bearer → 401
    r = client.get("/auth/me")
    assert r.status_code == 401

    # duplicate signup → 409
    r = client.post("/auth/signup", json={"email": email, "password": pw})
    assert r.status_code == 409

    # bad password → 401
    r = client.post("/auth/login", json={"email": email, "password": "wrong"})
    assert r.status_code == 401

    # correct login → fresh tokens
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200
    assert r.json()["access_token"]
    assert r.json()["refresh_token"]

    # refresh
    r = client.post("/auth/refresh", json={"refresh_token": refresh})
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_password_reset_flow(client):
    email = _email()
    pw = "old-password-123"

    client.post("/auth/signup", json={"email": email, "password": pw})

    # request reset — dev mode returns the token
    r = client.post("/auth/password/forgot", json={"email": email})
    assert r.status_code == 200
    token = r.json().get("dev_token")
    assert token, "dev mode should expose reset token"

    # consume it
    new_pw = "brand-new-password-456"
    r = client.post("/auth/password/reset", json={"token": token, "new_password": new_pw})
    assert r.status_code == 200

    # old password should fail
    r = client.post("/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 401

    # new password works
    r = client.post("/auth/login", json={"email": email, "password": new_pw})
    assert r.status_code == 200

    # reusing same reset token fails
    r = client.post("/auth/password/reset", json={"token": token, "new_password": "x" * 12})
    assert r.status_code == 400


def test_password_forgot_for_unknown_email_does_not_leak(client):
    r = client.post("/auth/password/forgot", json={"email": "nobody@example.com"})
    assert r.status_code == 200
    # Must not expose dev_token for non-existent users
    assert r.json() == {"ok": True}

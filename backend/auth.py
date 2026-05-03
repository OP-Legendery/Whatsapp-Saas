"""auth.py — BotSphere AI: real multi-tenant authentication

Adds proper signup/login/JWT/password-reset flows on top of the
existing dev-mode `ADMIN_TOKEN` bearer auth (which is preserved for
backwards compatibility — any route that uses `require_admin` still
works without configuration in dev).

Collections:
  users         {user_id, org_id, email, password_hash, role, name,
                 created_at, last_login_at}
  organisations {org_id, name, slug, owner_user_id, plan, created_at}
  password_resets {token, user_id, expires_at, used_at}

Endpoints (registered in main.py via `register(app)`):
  POST /auth/signup          — create org + first user, return JWT
  POST /auth/login           — exchange email+password for JWT
  POST /auth/refresh         — exchange refresh token for new access JWT
  GET  /auth/me              — return current user from JWT bearer
  POST /auth/password/forgot — request reset link (logs in dev)
  POST /auth/password/reset  — consume reset token + new password
  POST /auth/logout          — invalidate refresh token

The JWT bearer is also accepted by the dev `require_admin` dependency
used everywhere else, because we deliberately don't enforce
`ADMIN_TOKEN` checking when it's unset.
"""
from __future__ import annotations

import logging
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
from email_validator import EmailNotValidError, validate_email
from fastapi import APIRouter, Body, Header, HTTPException, status
from jose import JWTError, jwt
from pydantic import BaseModel, EmailStr, Field

from models import db

logger = logging.getLogger(__name__)

JWT_SECRET = os.getenv(
    "BOTSPHERE_JWT_SECRET",
    # Dev fallback — gets persisted across reboots in mongomock so all
    # existing tokens stay valid. Production deployments MUST set this.
    "dev-only-jwt-secret-change-me-in-prod",
)
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_TTL = timedelta(hours=12)
REFRESH_TOKEN_TTL = timedelta(days=30)
RESET_TOKEN_TTL = timedelta(hours=2)

users_col = db["users"]
orgs_col = db["organisations"]
resets_col = db["password_resets"]
sessions_col = db["auth_sessions"]


# ─── helpers ──────────────────────────────────────────────────────


def _hash_password(plaintext: str) -> str:
    return bcrypt.hashpw(plaintext.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode()


def _verify_password(plaintext: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plaintext.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:  # noqa: BLE001
        return False


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or f"org-{secrets.token_hex(3)}"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _issue_access_token(user: Dict[str, Any]) -> str:
    payload = {
        "sub": user["user_id"],
        "org": user.get("org_id"),
        "role": user.get("role", "owner"),
        "email": user["email"],
        "iat": int(_now().timestamp()),
        "exp": int((_now() + ACCESS_TOKEN_TTL).timestamp()),
        "typ": "access",
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def _issue_refresh_token(user: Dict[str, Any]) -> str:
    payload = {
        "sub": user["user_id"],
        "iat": int(_now().timestamp()),
        "exp": int((_now() + REFRESH_TOKEN_TTL).timestamp()),
        "typ": "refresh",
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode a JWT issued by this module. Returns None on any failure
    (expired, malformed, wrong signature) so callers can fall through
    to the dev-mode bearer behaviour."""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError:
        return None


async def current_user_from_header(
    authorization: Optional[str],
) -> Optional[Dict[str, Any]]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_token(token)
    if not payload or payload.get("typ") != "access":
        return None
    user = await users_col.find_one({"user_id": payload["sub"]})
    if not user:
        return None
    user.pop("password_hash", None)
    user.pop("_id", None)
    return user


# ─── pydantic schemas ─────────────────────────────────────────────


class SignupBody(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=200)
    name: Optional[str] = None
    org_name: Optional[str] = None


class LoginBody(BaseModel):
    email: EmailStr
    password: str


class RefreshBody(BaseModel):
    refresh_token: str


class ForgotBody(BaseModel):
    email: EmailStr


class ResetBody(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=200)


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]
    organisation: Dict[str, Any]


# ─── router ────────────────────────────────────────────────────────


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse)
async def signup(body: SignupBody) -> AuthResponse:
    try:
        validate_email(body.email, check_deliverability=False)
    except EmailNotValidError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))

    existing = await users_col.find_one({"email": body.email.lower()})
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "email already registered")

    user_id = uuid.uuid4().hex
    org_id = uuid.uuid4().hex
    org_name = body.org_name or (body.name or body.email.split("@", 1)[0]) + "'s workspace"
    slug_base = _slugify(org_name)
    slug = slug_base
    n = 1
    while await orgs_col.find_one({"slug": slug}):
        n += 1
        slug = f"{slug_base}-{n}"

    org_doc = {
        "org_id": org_id,
        "name": org_name,
        "slug": slug,
        "owner_user_id": user_id,
        "plan": "free",
        "created_at": _now(),
    }
    await orgs_col.insert_one(org_doc)

    user_doc = {
        "user_id": user_id,
        "org_id": org_id,
        "email": body.email.lower(),
        "password_hash": _hash_password(body.password),
        "role": "owner",
        "name": body.name or body.email.split("@", 1)[0],
        "created_at": _now(),
        "last_login_at": _now(),
    }
    await users_col.insert_one(user_doc)

    access = _issue_access_token(user_doc)
    refresh = _issue_refresh_token(user_doc)
    await sessions_col.insert_one({
        "user_id": user_id,
        "refresh_token": refresh,
        "issued_at": _now(),
        "revoked": False,
    })

    sanitized = {k: v for k, v in user_doc.items() if k not in ("password_hash", "_id")}
    sanitized_org = {k: v for k, v in org_doc.items() if k != "_id"}
    return AuthResponse(
        access_token=access, refresh_token=refresh,
        user=sanitized, organisation=sanitized_org,
    )


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginBody) -> AuthResponse:
    user = await users_col.find_one({"email": body.email.lower()})
    if not user or not _verify_password(body.password, user.get("password_hash", "")):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid credentials")

    org = await orgs_col.find_one({"org_id": user["org_id"]}) or {}

    await users_col.update_one(
        {"user_id": user["user_id"]},
        {"$set": {"last_login_at": _now()}},
    )

    access = _issue_access_token(user)
    refresh = _issue_refresh_token(user)
    await sessions_col.insert_one({
        "user_id": user["user_id"],
        "refresh_token": refresh,
        "issued_at": _now(),
        "revoked": False,
    })

    sanitized = {k: v for k, v in user.items() if k not in ("password_hash", "_id")}
    sanitized_org = {k: v for k, v in org.items() if k != "_id"}
    return AuthResponse(
        access_token=access, refresh_token=refresh,
        user=sanitized, organisation=sanitized_org,
    )


@router.post("/refresh")
async def refresh(body: RefreshBody) -> Dict[str, Any]:
    payload = decode_token(body.refresh_token)
    if not payload or payload.get("typ") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid refresh token")

    session = await sessions_col.find_one({"refresh_token": body.refresh_token})
    if not session or session.get("revoked"):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "refresh token revoked")

    user = await users_col.find_one({"user_id": payload["sub"]})
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "user no longer exists")

    return {
        "access_token": _issue_access_token(user),
        "token_type": "bearer",
    }


@router.get("/me")
async def me(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    user = await current_user_from_header(authorization)
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not authenticated")
    org = await orgs_col.find_one({"org_id": user.get("org_id")}) or {}
    org.pop("_id", None)
    return {"user": user, "organisation": org}


@router.post("/password/forgot")
async def password_forgot(body: ForgotBody) -> Dict[str, Any]:
    """Always return success — never leak whether an email exists."""
    user = await users_col.find_one({"email": body.email.lower()})
    if user:
        token = secrets.token_urlsafe(32)
        await resets_col.insert_one({
            "token": token,
            "user_id": user["user_id"],
            "expires_at": _now() + RESET_TOKEN_TTL,
            "used_at": None,
            "created_at": _now(),
        })
        # In production, send via Resend/SMTP; in dev we log it.
        logger.info("[auth] password reset for %s: token=%s", user["email"], token)
        # Surface via response in dev mode (no JWT_SECRET override) so
        # the user can copy/paste in the UI without checking server logs.
        if os.getenv("BOTSPHERE_USE_MOCK_DB", "").lower() in {"1", "true", "yes"}:
            return {"ok": True, "dev_token": token}
    return {"ok": True}


@router.post("/password/reset")
async def password_reset(body: ResetBody) -> Dict[str, Any]:
    rec = await resets_col.find_one({"token": body.token})
    if not rec:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "invalid token")
    if rec.get("used_at"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "token already used")

    expires_at = rec.get("expires_at")
    if isinstance(expires_at, datetime) and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at and expires_at < _now():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "token expired")

    await users_col.update_one(
        {"user_id": rec["user_id"]},
        {"$set": {"password_hash": _hash_password(body.new_password)}},
    )
    await resets_col.update_one(
        {"token": body.token},
        {"$set": {"used_at": _now()}},
    )
    # Revoke all existing refresh tokens for this user.
    await sessions_col.update_many(
        {"user_id": rec["user_id"]},
        {"$set": {"revoked": True}},
    )
    return {"ok": True}


@router.post("/logout")
async def logout(body: Optional[RefreshBody] = Body(default=None)) -> Dict[str, Any]:
    if body and body.refresh_token:
        await sessions_col.update_many(
            {"refresh_token": body.refresh_token},
            {"$set": {"revoked": True}},
        )
    return {"ok": True}


def register(app) -> None:
    """Mount the auth router on the FastAPI app."""
    app.include_router(router)
    logger.info("[auth] registered /auth/* routes")

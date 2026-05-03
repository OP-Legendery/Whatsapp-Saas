"""rbac.py — BotSphere AI Phase 4: Role-Based Access Control + Audit Log
 
Builds on `agent_routing.agents_col` which already stores
{agent_id, role}. This module adds:
 
  • Permission map (role → allowed action codes)
  • FastAPI dependency `require_permission("action_code")`
  • Middleware that emits audit log entries on every write request
  • Audit log retrieval API
 
Collections:
  audit_log   {log_id, phone_number_id, actor_agent_id, actor_role,
               method, path, status_code, payload_preview,
               ip, user_agent, created_at}
"""
from __future__ import annotations
 
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional
 
from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
audit_col  = db["audit_log"]
agents_col = db["agents"]
 
 
# ═════════════════════════════════════════════════════════════════
# PERMISSION MATRIX
# ═════════════════════════════════════════════════════════════════
 
# Keep this explicit and readable. "admin" implicitly has everything.
# Actions are short, kebab-case codes referenced from route handlers.
PERMISSIONS: Dict[str, List[str]] = {
    "agent": [
        "conv.read", "conv.reply", "conv.note",
        "conv.mark_read", "conv.label",
        "contact.read", "canned.use",
    ],
    "manager": [
        "conv.read", "conv.reply", "conv.note",
        "conv.mark_read", "conv.label", "conv.assign",
        "contact.read", "contact.write",
        "canned.use", "canned.manage",
        "agent.list", "agent.invite",
        "routing.manage",
        "flow.read", "flow.edit",
        "broadcast.send",
        "analytics.view",
        "business_hours.manage",
        "labels.manage",
    ],
    "admin": ["*"],  # everything
}
 
 
def has_permission(role: str, action: str) -> bool:
    if role == "admin":
        return True
    return action in PERMISSIONS.get(role, [])
 
 
# ═════════════════════════════════════════════════════════════════
# DEPENDENCY: require_permission("action")
# ═════════════════════════════════════════════════════════════════
 
async def _get_actor_from_request(request: Request) -> Optional[Dict]:
    """Find the acting agent from a header, query string, or cookie.
    Your existing `require_admin` dep probably puts user on request.state.
    This fallback reads a BotSphere-Agent-Id header."""
    agent_id = (request.headers.get("X-BotSphere-Agent-Id")
                or request.query_params.get("_agent_id"))
    if not agent_id:
        return None
    return await with_db_retry(agents_col.find_one)(
        {"agent_id": agent_id, "active": True}, {"_id": 0}
    )
 
 
def require_permission(action: str):
    async def _dep(request: Request) -> Dict:
        actor = await _get_actor_from_request(request)
        if not actor:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                                detail="unknown_agent")
        if not has_permission(actor.get("role", "agent"), action):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                detail={"reason": "missing_permission",
                        "action": action,
                        "role": actor.get("role")},
            )
        request.state.actor = actor
        return actor
    return _dep
 
 
# ═════════════════════════════════════════════════════════════════
# AUDIT LOG
# ═════════════════════════════════════════════════════════════════
 
AUDIT_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
AUDIT_SKIP_PATHS = ("/health", "/webhook/", "/docs", "/openapi")
 
 
async def _write_audit(record: Dict) -> None:
    try:
        await with_db_retry(audit_col.insert_one)(record)
    except Exception:
        logger.exception("audit write failed")
 
 
class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        response = await call_next(request)
 
        try:
            if request.method not in AUDIT_METHODS:
                return response
            if any(request.url.path.startswith(s) for s in AUDIT_SKIP_PATHS):
                return response
 
            actor = getattr(request.state, "actor", None) or {}
            # Only audit successful writes to reduce noise.
            if response.status_code >= 400:
                return response
 
            preview = ""
            if hasattr(request, "_body"):  # if body was buffered
                try:
                    raw = request._body  # type: ignore[attr-defined]
                    preview = raw.decode("utf-8", errors="replace")[:500]
                    # Redact tokens.
                    for key in ("token", "access_token",
                                "password", "secret"):
                        preview = _redact(preview, key)
                except Exception:
                    pass
 
            record = {
                "log_id": str(uuid.uuid4()),
                "phone_number_id": (
                    request.query_params.get("phone_number_id")
                    or actor.get("phone_number_id", "")
                ),
                "actor_agent_id": actor.get("agent_id", ""),
                "actor_role": actor.get("role", ""),
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "payload_preview": preview,
                "ip": request.client.host if request.client else "",
                "user_agent": request.headers.get("user-agent", "")[:200],
                "created_at": datetime.now(timezone.utc),
            }
            await _write_audit(record)
        except Exception:
            logger.exception("audit middleware failed")
 
        return response
 
 
def _redact(s: str, key: str) -> str:
    try:
        data = json.loads(s)
        if isinstance(data, dict) and key in data:
            data[key] = "***"
            return json.dumps(data)
    except Exception:
        pass
    return s
 
 
async def list_audit(phone_number_id: str,
                     limit: int = 200,
                     actor_agent_id: Optional[str] = None) -> List[Dict]:
    q: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if actor_agent_id:
        q["actor_agent_id"] = actor_agent_id
    cur = audit_col.find(q, {"_id": 0}
                         ).sort("created_at", -1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
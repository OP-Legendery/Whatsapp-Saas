"""flow_nodes_ext.py — BotSphere AI Phase 4: Flow Builder Node Types
 
Executable handlers for the new node types:
 
  • condition  — branch on a predicate over collected variables
  • variable   — capture/transform a named slot
  • api_call   — hit a JSON HTTP endpoint and save the response
  • delay      — schedule continuation N minutes/hours later
  • a_b_test   — split traffic by deterministic hash
 
The Phase 1 flow builder stores nodes as
  {node_id, type, ...params}
and edges as
  {from_node, to_node, condition?}
 
Each handler here returns:
  {"next_node_id": str | None,
   "variables": Dict[str, Any],   # updated
   "delay_seconds": int,           # 0 = continue now
   "message": Optional[Dict]}      # optional outbound message payload
 
How to wire: in your existing flow executor, route any node whose
`type` is one of the new ones to `execute_node()` below.
"""
from __future__ import annotations
 
import hashlib
import logging
import operator
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Dict, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
scheduled_col = db["flow_delay_queue"]
 
 
# ═════════════════════════════════════════════════════════════════
# CONDITION
# ═════════════════════════════════════════════════════════════════
 
OPS: Dict[str, Callable[[Any, Any], bool]] = {
    "eq": operator.eq,
    "neq": operator.ne,
    "gt":  lambda a, b: _num(a) > _num(b),
    "gte": lambda a, b: _num(a) >= _num(b),
    "lt":  lambda a, b: _num(a) < _num(b),
    "lte": lambda a, b: _num(a) <= _num(b),
    "contains": lambda a, b: str(b).lower() in str(a).lower(),
    "regex":    lambda a, b: bool(re.search(str(b), str(a),
                                             re.IGNORECASE)),
    "in":       lambda a, b: a in (b if isinstance(b, list) else [b]),
    "is_truthy": lambda a, _: bool(a),
}
 
 
def _num(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0
 
 
def evaluate_condition(node: Dict[str, Any],
                       variables: Dict[str, Any]) -> bool:
    left  = variables.get(node.get("var", ""), node.get("var"))
    op    = node.get("op", "eq")
    right = node.get("value")
    fn    = OPS.get(op)
    if not fn:
        logger.warning("unknown op %s", op)
        return False
    try:
        return fn(left, right)
    except Exception:
        return False
 
 
async def node_condition(node: Dict,
                         variables: Dict[str, Any]) -> Dict:
    ok = evaluate_condition(node, variables)
    next_id = node.get("on_true" if ok else "on_false")
    return {"next_node_id": next_id, "variables": variables,
            "delay_seconds": 0, "message": None}
 
 
# ═════════════════════════════════════════════════════════════════
# VARIABLE CAPTURE
# ═════════════════════════════════════════════════════════════════
 
TYPE_CAST: Dict[str, Callable[[Any], Any]] = {
    "text":   str,
    "number": float,
    "int":    int,
    "bool":   lambda v: str(v).lower() in ("1", "true", "yes", "y"),
}
 
 
def _validate(value: Any, validate: str) -> bool:
    if not validate:
        return True
    try:
        return bool(re.search(validate, str(value)))
    except re.error:
        return False
 
 
async def node_variable(node: Dict,
                        variables: Dict[str, Any],
                        user_input: Any = None) -> Dict:
    """If the node has no captured input yet, we return the prompt
    message and next_node_id=None (wait). If user_input is passed in,
    we cast + validate it and save into variables[name]."""
    name = node.get("name", "value")
    cast = TYPE_CAST.get(node.get("cast", "text"), str)
    validate = node.get("validate", "")
 
    if user_input is None:
        prompt = node.get("prompt", f"Please enter {name}:")
        return {"next_node_id": None, "variables": variables,
                "delay_seconds": 0,
                "message": {"type": "text", "body": prompt}}
 
    try:
        casted = cast(user_input)
    except Exception:
        return {"next_node_id": node.get("on_invalid") or node.get("id"),
                "variables": variables, "delay_seconds": 0,
                "message": {"type": "text",
                            "body": node.get("error_message",
                                              "Invalid input, try again.")}}
 
    if not _validate(casted, validate):
        return {"next_node_id": node.get("on_invalid") or node.get("id"),
                "variables": variables, "delay_seconds": 0,
                "message": {"type": "text",
                            "body": node.get("error_message",
                                              "Invalid input, try again.")}}
 
    variables = {**variables, name: casted}
    return {"next_node_id": node.get("next"), "variables": variables,
            "delay_seconds": 0, "message": None}
 
 
# ═════════════════════════════════════════════════════════════════
# API CALL
# ═════════════════════════════════════════════════════════════════
 
def _render_template(s: str, vars_: Dict[str, Any]) -> str:
    def sub(m: re.Match) -> str:
        return str(vars_.get(m.group(1).strip(), m.group(0)))
    return re.sub(r"\{\{\s*([a-zA-Z0-9_\.]+)\s*\}\}", sub, s or "")
 
 
async def node_api_call(node: Dict,
                        variables: Dict[str, Any]) -> Dict:
    method = node.get("method", "GET").upper()
    url    = _render_template(node.get("url", ""), variables)
    save_as = node.get("save_as", "api_response")
    timeout = float(node.get("timeout", 10))
 
    headers = {k: _render_template(v, variables)
               for k, v in (node.get("headers") or {}).items()}
    body_spec = node.get("body")
    if isinstance(body_spec, dict):
        body = {k: _render_template(str(v), variables)
                for k, v in body_spec.items()}
        json_body: Any = body
    elif isinstance(body_spec, str):
        json_body = _render_template(body_spec, variables)
    else:
        json_body = None
 
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.request(method, url,
                                      headers=headers, json=json_body)
            try:
                data = r.json()
            except Exception:
                data = {"raw": r.text[:1000]}
            variables = {**variables,
                         save_as: {"status": r.status_code, "data": data}}
            next_id = (node.get("on_success") or node.get("next")
                       if r.status_code < 400
                       else node.get("on_error") or node.get("next"))
            return {"next_node_id": next_id, "variables": variables,
                    "delay_seconds": 0, "message": None}
    except Exception as e:
        logger.exception("api_call node failed")
        variables = {**variables, save_as: {"error": str(e)}}
        return {"next_node_id": node.get("on_error") or node.get("next"),
                "variables": variables, "delay_seconds": 0,
                "message": None}
 
 
# ═════════════════════════════════════════════════════════════════
# DELAY
# ═════════════════════════════════════════════════════════════════
 
async def node_delay(node: Dict,
                     variables: Dict[str, Any],
                     flow_id: str,
                     user_phone: str,
                     phone_number_id: str) -> Dict:
    seconds = int(node.get("seconds", 0))
    seconds += 60 * int(node.get("minutes", 0))
    seconds += 3600 * int(node.get("hours", 0))
    seconds += 86400 * int(node.get("days", 0))
    if seconds <= 0:
        return {"next_node_id": node.get("next"),
                "variables": variables, "delay_seconds": 0,
                "message": None}
 
    await with_db_retry(scheduled_col.insert_one)({
        "id": str(uuid.uuid4()),
        "flow_id": flow_id,
        "phone_number_id": phone_number_id,
        "user_phone": user_phone,
        "resume_node_id": node.get("next"),
        "variables": variables,
        "run_after": datetime.now(timezone.utc) +
                     timedelta(seconds=seconds),
        "status": "pending",
    })
    return {"next_node_id": None, "variables": variables,
            "delay_seconds": seconds, "message": None}
 
 
async def drain_delays(max_items: int = 100) -> Dict:
    """Call every ~30 seconds from your scheduler to resume flows
    whose delay window has passed. Returns list of ready items —
    your flow executor then resumes from resume_node_id."""
    now = datetime.now(timezone.utc)
    ready: list = []
    for _ in range(max_items):
        doc = await with_db_retry(scheduled_col.find_one_and_update)(
            {"status": "pending", "run_after": {"$lte": now}},
            {"$set": {"status": "fired"}},
        )
        if not doc:
            break
        ready.append(doc)
    return {"fired": len(ready), "items": [
        {k: v for k, v in d.items() if k != "_id"} for d in ready
    ]}
 
 
# ═════════════════════════════════════════════════════════════════
# A/B TEST
# ═════════════════════════════════════════════════════════════════
 
def _bucket(user_phone: str, node_id: str, weight_a: int = 50) -> str:
    key = f"{user_phone}:{node_id}".encode()
    h = int(hashlib.sha256(key).hexdigest()[:8], 16)
    return "a" if (h % 100) < weight_a else "b"
 
 
async def node_a_b_test(node: Dict,
                        variables: Dict[str, Any],
                        user_phone: str) -> Dict:
    weight_a = int(node.get("weight_a", 50))
    bucket = _bucket(user_phone, node.get("id", ""), weight_a)
    variables = {**variables,
                 f"ab_{node.get('id', 'test')}": bucket}
    next_id = node.get("on_a") if bucket == "a" else node.get("on_b")
    return {"next_node_id": next_id, "variables": variables,
            "delay_seconds": 0, "message": None}
 
 
# ═════════════════════════════════════════════════════════════════
# DISPATCHER
# ═════════════════════════════════════════════════════════════════
 
async def execute_node(node: Dict,
                       variables: Dict[str, Any],
                       *,
                       user_input: Any = None,
                       flow_id: str = "",
                       user_phone: str = "",
                       phone_number_id: str = "") -> Dict:
    t = node.get("type", "")
    if t == "condition":
        return await node_condition(node, variables)
    if t == "variable":
        return await node_variable(node, variables, user_input)
    if t == "api_call":
        return await node_api_call(node, variables)
    if t == "delay":
        return await node_delay(node, variables, flow_id,
                                user_phone, phone_number_id)
    if t == "a_b_test":
        return await node_a_b_test(node, variables, user_phone)
    return {"next_node_id": node.get("next"), "variables": variables,
            "delay_seconds": 0, "message": None,
            "unknown_type": t}
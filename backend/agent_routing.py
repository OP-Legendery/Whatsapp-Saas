"""agent_routing.py — BotSphere AI Phase 4: Agent Assignment & Auto-Routing
 
Features:
  • Agent CRUD (role = admin | manager | agent)
  • Team CRUD (grouping agents for routing)
  • Conversation assignment (manual + round-robin)
  • Auto-assign rules based on keyword regex in inbound message body
  • Agent load dashboard (open conversations per agent)
 
Collections:
  agents            {agent_id, phone_number_id, name, email, role,
                     team_id?, active, last_assigned_at, created_at}
  teams             {team_id, phone_number_id, name, created_at}
  routing_rules     {rule_id, phone_number_id, priority, pattern,
                     target_team_id?, target_agent_id?, created_at}
 
Conversation doc (assumed shape from Phase 1 Inbox):
  {conversation_id, phone_number_id, user_phone,
   assigned_agent_id?, assigned_team_id?, last_agent_at?, ...}
 
If your `conversations` collection is named differently, edit the
constant `CONV_COL_NAME` below.
"""
from __future__ import annotations
 
import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
agents_col        = db["agents"]
teams_col         = db["teams"]
routing_rules_col = db["routing_rules"]
 
CONV_COL_NAME = "conversations"
conversations = db[CONV_COL_NAME]
 
VALID_ROLES = ("admin", "manager", "agent")
 
 
# ═════════════════════════════════════════════════════════════════
# AGENT CRUD
# ═════════════════════════════════════════════════════════════════
 
async def create_agent(phone_number_id: str,
                       name: str,
                       email: str = "",
                       role: str = "agent",
                       team_id: Optional[str] = None) -> Dict[str, Any]:
    if role not in VALID_ROLES:
        return {"ok": False, "reason": "invalid_role",
                "valid": list(VALID_ROLES)}
    agent_id = str(uuid.uuid4())
    doc = {
        "agent_id": agent_id,
        "phone_number_id": phone_number_id,
        "name": name,
        "email": email,
        "role": role,
        "team_id": team_id,
        "active": True,
        "last_assigned_at": None,
        "created_at": datetime.now(timezone.utc),
    }
    await with_db_retry(agents_col.insert_one)(doc)
    return {"ok": True, "agent_id": agent_id}
 
 
async def update_agent(agent_id: str, updates: Dict[str, Any]) -> Dict:
    allowed = {"name", "email", "role", "team_id", "active"}
    patch = {k: v for k, v in updates.items() if k in allowed}
    if not patch:
        return {"ok": False, "reason": "no_valid_fields"}
    if "role" in patch and patch["role"] not in VALID_ROLES:
        return {"ok": False, "reason": "invalid_role"}
    res = await with_db_retry(agents_col.update_one)(
        {"agent_id": agent_id}, {"$set": patch}
    )
    return {"ok": res.matched_count > 0}
 
 
async def delete_agent(agent_id: str) -> Dict:
    res = await with_db_retry(agents_col.update_one)(
        {"agent_id": agent_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
async def list_agents(phone_number_id: str,
                      active_only: bool = True) -> List[Dict]:
    q: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if active_only:
        q["active"] = True
    cur = agents_col.find(q, {"_id": 0}).sort("created_at", 1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
async def get_agent(agent_id: str) -> Optional[Dict]:
    return await with_db_retry(agents_col.find_one)(
        {"agent_id": agent_id}, {"_id": 0}
    )
 
 
# ═════════════════════════════════════════════════════════════════
# TEAM CRUD
# ═════════════════════════════════════════════════════════════════
 
async def create_team(phone_number_id: str, name: str) -> Dict:
    team_id = str(uuid.uuid4())
    await with_db_retry(teams_col.insert_one)({
        "team_id": team_id,
        "phone_number_id": phone_number_id,
        "name": name,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "team_id": team_id}
 
 
async def list_teams(phone_number_id: str) -> List[Dict]:
    cur = teams_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("created_at", 1)
    return await with_db_retry(cur.to_list)(length=200)
 
 
async def delete_team(team_id: str) -> Dict:
    await with_db_retry(agents_col.update_many)(
        {"team_id": team_id}, {"$set": {"team_id": None}}
    )
    res = await with_db_retry(teams_col.delete_one)({"team_id": team_id})
    return {"ok": res.deleted_count > 0}
 
 
# ═════════════════════════════════════════════════════════════════
# CONVERSATION ASSIGNMENT
# ═════════════════════════════════════════════════════════════════
 
async def assign_conversation(conversation_id: str,
                              agent_id: str) -> Dict:
    agent = await get_agent(agent_id)
    if not agent or not agent.get("active"):
        return {"ok": False, "reason": "agent_not_found_or_inactive"}
    res = await with_db_retry(conversations.update_one)(
        {"conversation_id": conversation_id},
        {"$set": {
            "assigned_agent_id": agent_id,
            "assigned_team_id": agent.get("team_id"),
            "assigned_at": datetime.now(timezone.utc),
        }},
    )
    await with_db_retry(agents_col.update_one)(
        {"agent_id": agent_id},
        {"$set": {"last_assigned_at": datetime.now(timezone.utc)}},
    )
    return {"ok": res.matched_count > 0}
 
 
async def unassign_conversation(conversation_id: str) -> Dict:
    res = await with_db_retry(conversations.update_one)(
        {"conversation_id": conversation_id},
        {"$unset": {"assigned_agent_id": "",
                    "assigned_team_id": "",
                    "assigned_at": ""}},
    )
    return {"ok": res.matched_count > 0}
 
 
async def round_robin_assign(phone_number_id: str,
                             conversation_id: str,
                             team_id: Optional[str] = None) -> Dict:
    """Atomic round-robin: pick the active agent with oldest
    last_assigned_at; NULLs sort first so new agents get work."""
    q: Dict[str, Any] = {"phone_number_id": phone_number_id,
                         "active": True}
    if team_id:
        q["team_id"] = team_id
    now = datetime.now(timezone.utc)
    updated = await with_db_retry(agents_col.find_one_and_update)(
        q,
        {"$set": {"last_assigned_at": now}},
        sort=[("last_assigned_at", 1)],
        return_document=True,
    )
    if not updated:
        return {"ok": False, "reason": "no_active_agents"}
    await with_db_retry(conversations.update_one)(
        {"conversation_id": conversation_id},
        {"$set": {
            "assigned_agent_id": updated["agent_id"],
            "assigned_team_id": updated.get("team_id"),
            "assigned_at": now,
        }},
    )
    return {"ok": True, "agent_id": updated["agent_id"],
            "agent_name": updated.get("name")}
 
 
# ═════════════════════════════════════════════════════════════════
# AUTO-ASSIGN RULES (keyword → team/agent)
# ═════════════════════════════════════════════════════════════════
 
async def create_routing_rule(phone_number_id: str,
                              pattern: str,
                              target_team_id: Optional[str] = None,
                              target_agent_id: Optional[str] = None,
                              priority: int = 100) -> Dict:
    if not target_team_id and not target_agent_id:
        return {"ok": False, "reason": "no_target"}
    try:
        re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return {"ok": False, "reason": f"bad_regex: {e}"}
    rule_id = str(uuid.uuid4())
    await with_db_retry(routing_rules_col.insert_one)({
        "rule_id": rule_id,
        "phone_number_id": phone_number_id,
        "pattern": pattern,
        "target_team_id": target_team_id,
        "target_agent_id": target_agent_id,
        "priority": priority,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "rule_id": rule_id}
 
 
async def list_routing_rules(phone_number_id: str) -> List[Dict]:
    cur = routing_rules_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("priority", 1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
async def delete_routing_rule(rule_id: str) -> Dict:
    res = await with_db_retry(routing_rules_col.delete_one)(
        {"rule_id": rule_id}
    )
    return {"ok": res.deleted_count > 0}
 
 
async def try_auto_assign(phone_number_id: str,
                          conversation_id: str,
                          inbound_text: str) -> Dict:
    """Call this from your inbound webhook handler before any
    human agent handles a conversation. Returns {ok, rule_id?, agent_id?}.
    """
    rules = await list_routing_rules(phone_number_id)
    for rule in rules:
        try:
            if re.search(rule["pattern"], inbound_text, re.IGNORECASE):
                if rule.get("target_agent_id"):
                    r = await assign_conversation(conversation_id,
                                                  rule["target_agent_id"])
                    if r.get("ok"):
                        return {"ok": True, "rule_id": rule["rule_id"],
                                "agent_id": rule["target_agent_id"]}
                elif rule.get("target_team_id"):
                    r = await round_robin_assign(
                        phone_number_id, conversation_id,
                        team_id=rule["target_team_id"],
                    )
                    if r.get("ok"):
                        return {"ok": True, "rule_id": rule["rule_id"],
                                "agent_id": r["agent_id"]}
        except re.error:
            continue
    return {"ok": False, "reason": "no_match"}
 
 
# ═════════════════════════════════════════════════════════════════
# LOAD DASHBOARD
# ═════════════════════════════════════════════════════════════════
 
async def get_agent_load(phone_number_id: str) -> List[Dict]:
    """Return each agent plus count of open assigned conversations."""
    agents = await list_agents(phone_number_id, active_only=True)
    rows = []
    for ag in agents:
        n = await with_db_retry(conversations.count_documents)({
            "phone_number_id": phone_number_id,
            "assigned_agent_id": ag["agent_id"],
            "status": {"$ne": "closed"},
        })
        rows.append({**ag, "open_conversations": n})
    rows.sort(key=lambda x: -x["open_conversations"])
    return rows
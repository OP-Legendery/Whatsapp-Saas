"""woocommerce_integration.py — BotSphere AI Phase 4: WooCommerce connector
 
Same shape as shopify_integration.py but for WooCommerce webhooks
(WordPress stores). Payload shape differs slightly — we normalise
in this module.
 
Collections:
  woo_stores   {store_id, phone_number_id, shop_url, consumer_key,
                consumer_secret, connected_at, active}
  woo_events   {event_id, store_id, event_type, order_id, raw,
                processed, created_at}
 
Webhook handlers accept the standard WooCommerce payload:
  order.created   → confirm order
  order.updated   → shipping update when status becomes "completed"
"""
from __future__ import annotations
 
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
stores_col = db["woo_stores"]
events_col = db["woo_events"]
 
TPL_ORDER   = os.getenv("WOO_TPL_ORDER", "")
TPL_SHIPPED = os.getenv("WOO_TPL_SHIPPED", "")
 
 
async def connect_store(phone_number_id: str,
                        shop_url: str,
                        consumer_key: str,
                        consumer_secret: str) -> Dict:
    sid = str(uuid.uuid4())
    await with_db_retry(stores_col.insert_one)({
        "store_id": sid,
        "phone_number_id": phone_number_id,
        "shop_url": shop_url.rstrip("/"),
        "consumer_key": consumer_key,
        "consumer_secret": consumer_secret,
        "connected_at": datetime.now(timezone.utc),
        "active": True,
    })
    return {"ok": True, "store_id": sid}
 
 
async def list_stores(phone_number_id: str) -> List[Dict]:
    cur = stores_col.find(
        {"phone_number_id": phone_number_id},
        {"_id": 0, "consumer_key": 0, "consumer_secret": 0},
    ).sort("connected_at", -1)
    return await with_db_retry(cur.to_list)(length=100)
 
 
async def disconnect_store(store_id: str) -> Dict:
    res = await with_db_retry(stores_col.update_one)(
        {"store_id": store_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
async def _get(store_id: str) -> Optional[Dict]:
    return await with_db_retry(stores_col.find_one)(
        {"store_id": store_id, "active": True}
    )
 
 
def _phone(payload: Dict) -> str:
    bill = payload.get("billing") or {}
    phone = (payload.get("phone") or bill.get("phone") or "")
    return phone.replace(" ", "").replace("-", "")
 
 
async def _enqueue(pid: str, to: str, body: str,
                   template: str = "") -> Dict:
    try:
        from meta_compliance import enqueue_message  # type: ignore
    except Exception:
        logger.info("[woo] no meta_compliance → %s: %s", to, body[:80])
        return {"ok": True, "mock": True}
    return await enqueue_message(
        phone_number_id=pid, access_token="",
        to=to, message_type="text",
        payload={"body": body},
        requires_consent=True,
        template_name=template or None,
    )
 
 
async def handle_order_created(store_id: str, payload: Dict) -> Dict:
    store = await _get(store_id)
    if not store:
        return {"ok": False, "reason": "store_not_found"}
    await with_db_retry(events_col.insert_one)({
        "event_id": str(uuid.uuid4()),
        "store_id": store_id,
        "event_type": "order_created",
        "order_id": str(payload.get("id", "")),
        "raw": payload,
        "processed": False,
        "created_at": datetime.now(timezone.utc),
    })
    phone = _phone(payload)
    if not phone:
        return {"ok": False, "reason": "no_phone"}
    body = (
        f"✅ Order #{payload.get('number', payload.get('id'))} received. "
        f"Total: {payload.get('total', '')} {payload.get('currency', '')}. "
        "We'll notify you when it ships."
    )
    return await _enqueue(store["phone_number_id"], phone, body, TPL_ORDER)
 
 
async def handle_order_updated(store_id: str, payload: Dict) -> Dict:
    store = await _get(store_id)
    if not store:
        return {"ok": False, "reason": "store_not_found"}
    status = payload.get("status", "")
    if status != "completed":
        return {"ok": True, "skipped": status}
    await with_db_retry(events_col.insert_one)({
        "event_id": str(uuid.uuid4()),
        "store_id": store_id,
        "event_type": "order_completed",
        "order_id": str(payload.get("id", "")),
        "raw": payload,
        "processed": False,
        "created_at": datetime.now(timezone.utc),
    })
    phone = _phone(payload)
    if not phone:
        return {"ok": False, "reason": "no_phone"}
    body = (
        f"📦 Order #{payload.get('number', payload.get('id'))} has shipped."
    )
    return await _enqueue(store["phone_number_id"], phone, body, TPL_SHIPPED)
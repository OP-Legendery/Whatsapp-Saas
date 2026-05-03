"""shopify_integration.py — BotSphere AI Phase 4: Shopify connector
 
Hooks Shopify stores into BotSphere so the business owner can:
 
  • send order-confirmation WhatsApp messages automatically
  • send shipping-update WhatsApp messages automatically
  • run abandoned-cart recovery campaigns
 
The module exposes:
 
  connect_store(phone_number_id, shop, access_token)
  list_stores(phone_number_id)
  disconnect_store(store_id)
 
  # Webhooks (register these URLs in Shopify Admin → Notifications)
  handle_order_created(store_id, payload)
  handle_order_fulfilled(store_id, payload)
  handle_checkout_abandoned(store_id, payload)
 
Each handler enqueues a message via `meta_compliance.enqueue_message`.
 
Collections:
  shopify_stores   {store_id, phone_number_id, shop, access_token,
                    connected_at}
  shopify_events   {event_id, store_id, phone_number_id, event_type,
                    order_id, raw, processed, created_at}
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
 
stores_col = db["shopify_stores"]
events_col = db["shopify_events"]
 
META_TPL_ORDER_CONFIRM   = os.getenv("SHOPIFY_TPL_ORDER_CONFIRM", "")
META_TPL_SHIP_UPDATE     = os.getenv("SHOPIFY_TPL_SHIP_UPDATE", "")
META_TPL_ABANDONED_CART  = os.getenv("SHOPIFY_TPL_ABANDONED_CART", "")
 
 
# ═════════════════════════════════════════════════════════════════
# STORE CRUD
# ═════════════════════════════════════════════════════════════════
 
async def connect_store(phone_number_id: str,
                        shop: str,
                        access_token: str) -> Dict:
    store_id = str(uuid.uuid4())
    await with_db_retry(stores_col.insert_one)({
        "store_id": store_id,
        "phone_number_id": phone_number_id,
        "shop": shop,
        "access_token": access_token,
        "connected_at": datetime.now(timezone.utc),
        "active": True,
    })
    return {"ok": True, "store_id": store_id}
 
 
async def list_stores(phone_number_id: str) -> List[Dict]:
    cur = stores_col.find(
        {"phone_number_id": phone_number_id},
        {"_id": 0, "access_token": 0},
    ).sort("connected_at", -1)
    return await with_db_retry(cur.to_list)(length=100)
 
 
async def disconnect_store(store_id: str) -> Dict:
    res = await with_db_retry(stores_col.update_one)(
        {"store_id": store_id}, {"$set": {"active": False}}
    )
    return {"ok": res.matched_count > 0}
 
 
async def get_store(store_id: str) -> Optional[Dict]:
    return await with_db_retry(stores_col.find_one)(
        {"store_id": store_id, "active": True}
    )
 
 
# ═════════════════════════════════════════════════════════════════
# WEBHOOK HANDLERS
# ═════════════════════════════════════════════════════════════════
 
def _phone_from_customer(cust: Dict[str, Any]) -> str:
    phone = cust.get("phone") or cust.get("default_address", {}).get("phone")
    return (phone or "").replace(" ", "").replace("-", "")
 
 
async def _record_event(store: Dict, event_type: str, payload: Dict) -> str:
    eid = str(uuid.uuid4())
    await with_db_retry(events_col.insert_one)({
        "event_id": eid,
        "store_id": store["store_id"],
        "phone_number_id": store["phone_number_id"],
        "event_type": event_type,
        "order_id": str(payload.get("id") or payload.get("order_id") or ""),
        "raw": payload,
        "processed": False,
        "created_at": datetime.now(timezone.utc),
    })
    return eid
 
 
async def _enqueue(pid: str, to: str, body: str,
                   template: str = "") -> Dict:
    # Imported lazily so this module compiles even if meta_compliance
    # isn't on the path (unit tests).
    try:
        from meta_compliance import enqueue_message  # type: ignore
    except Exception:
        logger.info("[shopify] no meta_compliance → would send to %s: %s",
                    to, body[:80])
        return {"ok": True, "mock": True}
    return await enqueue_message(
        phone_number_id=pid,
        access_token="",           # existing token lookup is your side
        to=to,
        message_type="text",
        payload={"body": body},
        requires_consent=True,
        template_name=template or None,
    )
 
 
async def handle_order_created(store_id: str,
                               payload: Dict) -> Dict[str, Any]:
    store = await get_store(store_id)
    if not store:
        return {"ok": False, "reason": "store_not_found"}
    await _record_event(store, "order_created", payload)
    phone = _phone_from_customer(payload.get("customer", {}))
    if not phone:
        return {"ok": False, "reason": "no_phone"}
    body = (
        f"✅ Thanks for your order #{payload.get('name', payload.get('id'))}!\n"
        f"We've received it and will ship soon. "
        f"Total: {payload.get('total_price', '')} "
        f"{payload.get('currency', '')}."
    )
    return await _enqueue(store["phone_number_id"], phone, body,
                          META_TPL_ORDER_CONFIRM)
 
 
async def handle_order_fulfilled(store_id: str,
                                 payload: Dict) -> Dict[str, Any]:
    store = await get_store(store_id)
    if not store:
        return {"ok": False, "reason": "store_not_found"}
    await _record_event(store, "order_fulfilled", payload)
    phone = _phone_from_customer(payload.get("customer", {}))
    if not phone:
        return {"ok": False, "reason": "no_phone"}
    tracking = (payload.get("fulfillments") or [{}])[0] \
               .get("tracking_number", "")
    body = (
        f"📦 Your order #{payload.get('name', payload.get('id'))} has shipped!"
        + (f"\nTracking: {tracking}" if tracking else "")
    )
    return await _enqueue(store["phone_number_id"], phone, body,
                          META_TPL_SHIP_UPDATE)
 
 
async def handle_checkout_abandoned(store_id: str,
                                    payload: Dict) -> Dict[str, Any]:
    store = await get_store(store_id)
    if not store:
        return {"ok": False, "reason": "store_not_found"}
    await _record_event(store, "checkout_abandoned", payload)
    phone = _phone_from_customer(payload.get("customer", {}))
    if not phone:
        return {"ok": False, "reason": "no_phone"}
    recover = payload.get("abandoned_checkout_url", "")
    body = (
        "Hi! We noticed you left some items in your cart. "
        f"Complete your purchase here: {recover}"
    )
    return await _enqueue(store["phone_number_id"], phone, body,
                          META_TPL_ABANDONED_CART)
"""catalog_integration.py — BotSphere AI Phase 4: WhatsApp Product Catalog
 
Lets the bot send interactive product messages from a Meta Commerce
Catalog. Two message shapes:
 
  • single_product_message  — one product card with "view" CTA
  • multi_product_message   — up to 30 products across sections
 
Also mirrors the catalog into Mongo for local browsing/search so
flows can choose products dynamically.
 
Collections:
  catalog_products  {product_id, phone_number_id, catalog_id,
                     retailer_id, name, description, price, currency,
                     image_url, availability, updated_at}
"""
from __future__ import annotations
 
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
 
import httpx
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
products_col = db["catalog_products"]
 
META_GRAPH_BASE = os.getenv("META_GRAPH_BASE",
                            "https://graph.facebook.com/v20.0")
 
 
# ═════════════════════════════════════════════════════════════════
# SYNC FROM META
# ═════════════════════════════════════════════════════════════════
 
async def sync_catalog(phone_number_id: str,
                       catalog_id: str,
                       access_token: str,
                       limit: int = 200) -> Dict[str, Any]:
    url = (f"{META_GRAPH_BASE}/{catalog_id}/products"
           f"?fields=id,retailer_id,name,description,price,currency,"
           f"image_url,availability&limit={limit}")
    fetched = upserted = 0
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            while url:
                r = await client.get(
                    url,
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                if r.status_code >= 300:
                    return {"ok": False, "status": r.status_code,
                            "body": r.text[:400]}
                data = r.json()
                for p in data.get("data", []):
                    fetched += 1
                    await with_db_retry(products_col.update_one)(
                        {"product_id": p.get("id"),
                         "phone_number_id": phone_number_id},
                        {"$set": {
                            "product_id": p.get("id"),
                            "phone_number_id": phone_number_id,
                            "catalog_id": catalog_id,
                            "retailer_id": p.get("retailer_id"),
                            "name": p.get("name"),
                            "description": p.get("description", ""),
                            "price": p.get("price"),
                            "currency": p.get("currency"),
                            "image_url": p.get("image_url"),
                            "availability": p.get("availability"),
                            "updated_at": datetime.now(timezone.utc),
                        }},
                        upsert=True,
                    )
                    upserted += 1
                url = data.get("paging", {}).get("next")
        return {"ok": True, "fetched": fetched, "upserted": upserted}
    except Exception as e:
        logger.exception("catalog sync failed")
        return {"ok": False, "reason": str(e)}
 
 
async def list_products(phone_number_id: str,
                        catalog_id: Optional[str] = None,
                        q: Optional[str] = None,
                        limit: int = 100) -> List[Dict]:
    query: Dict[str, Any] = {"phone_number_id": phone_number_id}
    if catalog_id:
        query["catalog_id"] = catalog_id
    if q:
        query["$or"] = [
            {"name":        {"$regex": q, "$options": "i"}},
            {"description": {"$regex": q, "$options": "i"}},
            {"retailer_id": {"$regex": q, "$options": "i"}},
        ]
    cur = products_col.find(query, {"_id": 0}).sort("name", 1).limit(limit)
    return await with_db_retry(cur.to_list)(length=limit)
 
 
# ═════════════════════════════════════════════════════════════════
# MESSAGE PAYLOAD BUILDERS
# ═════════════════════════════════════════════════════════════════
 
def build_single_product(catalog_id: str,
                         retailer_id: str,
                         body_text: str = "",
                         footer_text: str = "") -> Dict:
    msg: Dict[str, Any] = {
        "type": "interactive",
        "interactive": {
            "type": "product",
            "body": {"text": body_text or "Check this out!"},
            "action": {
                "catalog_id":  catalog_id,
                "product_retailer_id": retailer_id,
            },
        },
    }
    if footer_text:
        msg["interactive"]["footer"] = {"text": footer_text}
    return msg
 
 
def build_multi_product(catalog_id: str,
                        sections: List[Dict[str, Any]],
                        body_text: str = "",
                        header_text: str = "",
                        footer_text: str = "") -> Dict:
    """sections: [{title: str, product_retailer_ids: [str]}]"""
    msg: Dict[str, Any] = {
        "type": "interactive",
        "interactive": {
            "type": "product_list",
            "body": {"text": body_text or "Here are our products"},
            "action": {"catalog_id": catalog_id,
                       "sections": [
                           {"title": s["title"],
                            "product_items": [
                                {"product_retailer_id": rid}
                                for rid in s.get("product_retailer_ids", [])
                            ]}
                           for s in sections
                       ]},
        },
    }
    if header_text:
        msg["interactive"]["header"] = {"type": "text",
                                        "text": header_text}
    if footer_text:
        msg["interactive"]["footer"] = {"text": footer_text}
    return msg
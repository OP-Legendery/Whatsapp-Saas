"""qr_short_links.py — BotSphere AI Phase 4: QR codes + short links + UTM
 
Two capabilities in one module:
 
  1. `create_short_link(...)` — generate a short slug that redirects
     to a `wa.me` deep-link (or any URL). Tracks each click with UTM
     + IP + user-agent. Serves the `/go/{slug}` redirect route.
 
  2. `generate_qr(url, size=320)` — produce a QR PNG that encodes a
     wa.me deep-link with a prefilled message. Uses the `qrcode`
     library if available; falls back to a Google Charts URL.
 
Collections:
  short_links    {slug, phone_number_id, target_url, label,
                  utm_source, utm_medium, utm_campaign,
                  clicks, created_at}
  link_clicks    {click_id, slug, ip, user_agent, referrer,
                  utm_source, utm_medium, utm_campaign, clicked_at}
"""
from __future__ import annotations
 
import logging
import secrets
import urllib.parse
import uuid
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Dict, List, Optional
 
from models import db
from utils import with_db_retry
 
logger = logging.getLogger(__name__)
 
links_col  = db["short_links"]
clicks_col = db["link_clicks"]
 
 
def _slug() -> str:
    return secrets.token_urlsafe(5)
 
 
# ═════════════════════════════════════════════════════════════════
# SHORT LINKS
# ═════════════════════════════════════════════════════════════════
 
async def create_short_link(phone_number_id: str,
                            target_url: str,
                            label: str = "",
                            utm_source: str = "",
                            utm_medium: str = "",
                            utm_campaign: str = "") -> Dict:
    for _ in range(6):
        slug = _slug()
        exists = await with_db_retry(links_col.find_one)({"slug": slug})
        if not exists:
            break
    else:
        return {"ok": False, "reason": "slug_collision"}
 
    await with_db_retry(links_col.insert_one)({
        "slug": slug,
        "phone_number_id": phone_number_id,
        "target_url": target_url,
        "label": label,
        "utm_source": utm_source,
        "utm_medium": utm_medium,
        "utm_campaign": utm_campaign,
        "clicks": 0,
        "created_at": datetime.now(timezone.utc),
    })
    return {"ok": True, "slug": slug}
 
 
async def resolve_click(slug: str,
                        ip: str = "",
                        user_agent: str = "",
                        referrer: str = "") -> Optional[str]:
    doc = await with_db_retry(links_col.find_one)({"slug": slug})
    if not doc:
        return None
    await with_db_retry(clicks_col.insert_one)({
        "click_id": str(uuid.uuid4()),
        "slug": slug,
        "ip": ip,
        "user_agent": user_agent[:300],
        "referrer": referrer[:300],
        "utm_source":   doc.get("utm_source", ""),
        "utm_medium":   doc.get("utm_medium", ""),
        "utm_campaign": doc.get("utm_campaign", ""),
        "clicked_at": datetime.now(timezone.utc),
    })
    await with_db_retry(links_col.update_one)(
        {"slug": slug}, {"$inc": {"clicks": 1}}
    )
    # Append UTM params if missing
    url = doc["target_url"]
    if doc.get("utm_source") and "utm_source=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}utm_source={doc['utm_source']}" \
              f"&utm_medium={doc['utm_medium']}" \
              f"&utm_campaign={doc['utm_campaign']}"
    return url
 
 
async def list_links(phone_number_id: str) -> List[Dict]:
    cur = links_col.find(
        {"phone_number_id": phone_number_id}, {"_id": 0}
    ).sort("created_at", -1)
    return await with_db_retry(cur.to_list)(length=500)
 
 
async def link_stats(slug: str, days: int = 30) -> Dict:
    from datetime import timedelta
    since = datetime.now(timezone.utc) - timedelta(days=days)
    cur = clicks_col.find(
        {"slug": slug, "clicked_at": {"$gte": since}}, {"_id": 0}
    )
    rows = await with_db_retry(cur.to_list)(length=10000)
    return {"slug": slug, "days": days,
            "clicks": len(rows),
            "by_source": _tally(rows, "utm_source"),
            "by_medium": _tally(rows, "utm_medium"),
            "by_campaign": _tally(rows, "utm_campaign")}
 
 
def _tally(rows: List[Dict], key: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for r in rows:
        k = r.get(key) or "(none)"
        out[k] = out.get(k, 0) + 1
    return out
 
 
# ═════════════════════════════════════════════════════════════════
# QR CODES
# ═════════════════════════════════════════════════════════════════
 
def wa_deeplink(phone: str, prefilled: str = "") -> str:
    phone = phone.lstrip("+").replace(" ", "")
    if prefilled:
        return (f"https://wa.me/{phone}?text="
                f"{urllib.parse.quote(prefilled)}")
    return f"https://wa.me/{phone}"
 
 
def generate_qr(url: str, size: int = 320) -> Dict[str, Any]:
    """Returns {ok, png_bytes?, fallback_url?}.
    PNG when `qrcode` lib is installed, else a Google Charts URL."""
    try:
        import qrcode  # type: ignore
        img = qrcode.make(url)
        buf = BytesIO()
        img.save(buf, format="PNG")
        return {"ok": True, "png_bytes": buf.getvalue(),
                "mime": "image/png"}
    except ImportError:
        fallback = (
            "https://chart.googleapis.com/chart"
            f"?cht=qr&chs={size}x{size}&chl={urllib.parse.quote(url)}"
        )
        return {"ok": True, "fallback_url": fallback}
    except Exception as e:
        return {"ok": False, "reason": str(e)}
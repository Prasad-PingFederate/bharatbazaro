# dealbot/cuelinks_client.py
"""Cuelinks Publisher API v3 client & multi-merchant deal/offer importer.

Allows BharatBazaro to run a hybrid monetization model:
- Direct Amazon Associates (`tag=dammaiprasad-21`) stays untouched on all amazon.in links (100% commission).
- Cuelinks monetizes ALL non-Amazon Indian merchants (Flipkart, Myntra, Ajio, Croma, Nykaa,
  TataCliq, Reliance Digital, Vijay Sales, Meesho, Snapdeal, Shopsy, FirstCry, Pepperfry, Lenskart, etc.)
  via Publisher API v3 (https://developers.cuelinks.com/pub_api/v3) and linksredirect.com fallback.
"""
from __future__ import annotations

import json
import logging
import os
import re
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from dealbot.models import Deal

logger = logging.getLogger("dealbot.cuelinks")

CUELINKS_API_BASE = "https://developers.cuelinks.com/pub_api/v3"
DEFAULT_CUELINKS_CHANNEL_ID = "343988"  # Verified BharatBazaro channel on cuelinks.com

# Major Indian merchant domains eligible for Cuelinks monetization (Amazon intentionally excluded here
# so direct Amazon Associates tag keeps 100% commission).
CUELINKS_STORE_DOMAINS: Tuple[Tuple[str, str], ...] = (
    ("flipkart.", "Flipkart"),
    ("fkrt.", "Flipkart"),
    ("myntra.", "Myntra"),
    ("ajiogram.", "Ajio Gram"),
    ("ajio.", "Ajio"),
    ("tatacliq.", "TataCliq"),
    ("nykaa.", "Nykaa"),
    ("croma.", "Croma"),
    ("plumgoodness.", "Plum Goodness"),
    ("oppo.", "Oppo India"),
    ("reliancedigital.", "Reliance Digital"),
    ("vijaysales.", "Vijay Sales"),
    ("meesho.", "Meesho"),
    ("snapdeal.", "Snapdeal"),
    ("shopsy.", "Shopsy"),
    ("firstcry.", "FirstCry"),
    ("pepperfry.", "Pepperfry"),
    ("lenskart.", "Lenskart"),
    ("jiomart.", "JioMart"),
    ("bigbasket.", "BigBasket"),
    ("mamaearth.", "Mamaearth"),
    ("boat-lifestyle.", "boAt"),
    ("puma.", "Puma"),
    ("nike.", "Nike"),
    ("adidas.", "Adidas"),
    ("decathlon.", "Decathlon"),
    ("1mg.", "1mg"),
    ("pharmeasy.", "PharmEasy"),
    ("netmeds.", "Netmeds"),
    ("healthkart.", "HealthKart"),
    ("urbanladder.", "Urban Ladder"),
    ("wakefit.", "Wakefit"),
    ("gonoise.", "Noise"),
    ("realme.", "Realme"),
    ("oneplus.", "OnePlus"),
    ("mi.com", "Xiaomi"),
    ("samsung.", "Samsung"),
    ("ikea.", "IKEA"),
    ("bigrock.", "BigRock"),
    ("bobcard.", "Bank of Baroda Card"),
    ("axis.bank.in", "Axis Bank Card"),
    ("hdfc.bank.in", "HDFC Bank Card"),
    ("sbicard.", "SBI Card"),
    ("scapia.cards", "Scapia Card"),
    ("worldofwarships.", "World of Warships"),
)


def get_cuelinks_config() -> Dict[str, str]:
    """Read Cuelinks credentials cleanly from environment variables.

    Defaults pub_id and channel_id to DEFAULT_CUELINKS_CHANNEL_ID ("343988")
    so keyless linksredirect.com monetization works without CUELINKS_API_KEY.
    """
    return {
        "api_key": os.getenv("CUELINKS_API_KEY", "").strip(),
        "pub_id": (os.getenv("CUELINKS_PUB_ID", "") or DEFAULT_CUELINKS_CHANNEL_ID).strip(),
        "channel_id": (os.getenv("CUELINKS_CHANNEL_ID", "") or DEFAULT_CUELINKS_CHANNEL_ID).strip(),
    }


def _build_seeded_verified_campaigns(cid: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return the verified live-tracking Cuelinks partner stores (keyless cid=343988 fallback).

    Amazon is strictly excluded so direct Amazon Associates tag keeps 100% commission.
    """
    resolved_cid = (cid if cid is not None else get_cuelinks_config()["pub_id"]).strip() or DEFAULT_CUELINKS_CHANNEL_ID
    seed_specs = (
        (7771, "Plum Goodness", "Plum Goodness", "beauty", "15.00% / Sale", 15.0, 0.0, True, True, None, "plum_goodness", "https://plumgoodness.com/", None),
        (2589, "Ajio Gram", "Ajio Gram", "fashion", "9.00% / Sale", 9.0, 0.0, False, False, 46.99, "ajio_gram", "https://ajiogram.ajio.com/", None),
        (4401, "Tata Cliq", "TataCliq", "fashion", "", 0.0, 0.0, True, True, None, "tata_cliq", "https://www.tatacliq.com/", None),
        (4402, "Oppo India", "Oppo India", "electronics", "2.14% / Sale", 2.14, 0.0, True, True, None, "oppo_india", "https://www.oppo.com/in/", None),
        (4403, "RealMe", "Realme", "electronics", "1.05% / Sale", 1.05, 0.0, True, True, None, "realme", "https://www.realme.com/in/", None),
        (4404, "BigRock", "BigRock", "services", "Up to 35.62% / Sale", 35.62, 2.79, True, True, None, "bigrock", "https://www.bigrock.in", f"https://linksredirect.com/?cid={resolved_cid}&source=linkkit&url=https%3A%2F%2Fwww.bigrock.in"),
        (4405, "boAt", "boAt", "electronics", "Official Store Deal", 0.0, 0.0, True, True, None, "boat", "https://www.boat-lifestyle.com/", f"https://linksredirect.com/?cid={resolved_cid}&source=linkkit&url=https%3A%2F%2Fwww.boat-lifestyle.com%2F"),
        (4406, "Pepperfry", "Pepperfry", "home", "Up to ₹262.50 / Sale", 0.0, 0.14, True, True, None, "pepperfry", "https://www.pepperfry.com/", None),
        (4407, "Firstcry", "Firstcry", "grocery", "Up to ₹22.50 / Sale", 0.0, 0.24, True, True, None, "firstcry", "https://www.firstcry.com/", None),
        (4408, "World of Warships", "World of Warships", "gaming", "Free-to-Play PC Game", 0.0, 0.0, True, True, None, "world_of_warships", "https://promo.worldofwarships.asia/glows-34505/asia-en/", f"https://linksredirect.com/?cid={resolved_cid}&source=linkkit&url=https%3A%2F%2Fpromo.worldofwarships.asia%2Fglows-34505%2Fasia-en%2F"),
    )
    rows: List[Dict[str, Any]] = []
    for camp_id, name, merchant, category, payout, payout_num, epc_7d, deeplink, social, val_rate, slug, target, explicit_url in seed_specs:
        tracking_url = explicit_url or build_cuelinks_redirect_url(
            target,
            cid=resolved_cid,
            subid=f"bb_store_{slug}_{camp_id}",
        )
        if not tracking_url:
            continue
        rows.append(
            {
                "id": camp_id,
                "name": name,
                "merchant": merchant,
                "category": category,
                "payout": payout,
                "payout_num": payout_num,
                "epc_7d": epc_7d,
                "cookie_duration": None,
                "deeplink_allowed": deeplink,
                "social_allowed": social,
                "validation_rate": val_rate,
                "tracking_url": tracking_url,
            }
        )
    return rows


def load_or_seed_campaigns(
    campaigns_path: Optional[Path] = None,
    cid: Optional[str] = None,
    write_if_missing: bool = False,
) -> List[Dict[str, Any]]:
    """Load data/cuelinks_campaigns.json safely, falling back to verified live-tracking seeds.

    Defensively filters out any Amazon entry so direct Amazon Associates tag is never affected.
    """
    src = Path(campaigns_path) if campaigns_path else (Path(__file__).resolve().parent.parent / "data" / "cuelinks_campaigns.json")
    if src.exists():
        try:
            raw = json.loads(src.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                filtered = [
                    c for c in raw
                    if isinstance(c, dict)
                    and "amazon" not in str(c.get("name") or "").lower()
                    and "amazon" not in str(c.get("merchant") or "").lower()
                    and not is_amazon_url(str(c.get("tracking_url") or ""))
                ]
                if filtered:
                    return filtered
        except Exception as exc:
            logger.warning("Failed to parse %s, using verified seed campaigns: %s", src, exc)

    seeded = _build_seeded_verified_campaigns(cid=cid)
    if write_if_missing and seeded:
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(json.dumps(seeded, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        logger.info("Seeded %d verified Cuelinks campaigns to %s", len(seeded), src)
    return seeded


def _auth_headers(api_key: str) -> Dict[str, str]:
    return {
        "Authorization": f"Token {api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "BharatBazaro-Cuelinks/1.0",
    }


def is_amazon_url(url: str) -> bool:
    if not url:
        return False
    host = urllib.parse.urlparse(url).netloc.lower().split(":")[0]
    return any(h in host for h in ("amazon.", "amzn.to", "amzn.in", "amzn.eu"))


def is_cuelinks_link(url: str) -> bool:
    if not url:
        return False
    host = urllib.parse.urlparse(url).netloc.lower().split(":")[0]
    return host in ("linksredirect.com", "www.linksredirect.com", "clnk.in", "www.clnk.in")


def detect_cuelinks_merchant(name_or_url: str) -> str:
    """Resolve a human-friendly store name for non-Amazon Indian retailers."""
    raw = (name_or_url or "").strip()
    lower = raw.lower()
    for needle, label in CUELINKS_STORE_DOMAINS:
        if needle in lower or label.lower() in lower:
            return label
    return raw.title() if raw and "://" not in raw else "Store"


def _guess_category(text: str) -> str:
    t = (text or "").lower()
    if any(k in t for k in ("phone", "mobile", "iphone", "galaxy", "oneplus", "redmi", "realme", "laptop", "earbud", "headphone", "watch", "tv", "croma", "reliance digital", "vijay sales", "electronics", "gadget", "boat", "noise")):
        return "electronics"
    if any(k in t for k in ("fashion", "myntra", "ajio", "shoe", "sneaker", "kurta", "shirt", "dress", "jeans", "apparel", "puma", "nike", "adidas", "clothing")):
        return "fashion"
    if any(k in t for k in ("nykaa", "beauty", "skincare", "makeup", "mamaearth", "perfume", "cosmetic", "serum", "lipstick")):
        return "beauty"
    if any(k in t for k in ("kitchen", "home", "mixer", "furniture", "pepperfry", "ikea", "wakefit", "urban ladder", "appliance", "cooker", "bed")):
        return "home"
    if any(k in t for k in ("grocery", "bigbasket", "jiomart", "food", "1mg", "pharmeasy", "netmeds", "healthkart", "medicine", "firstcry")):
        return "grocery"
    return "deals"


def build_cuelinks_redirect_url(
    target_url: str,
    cid: Optional[str] = None,
    subid: str = "bb_web",
    skip_amazon: bool = True,
) -> Optional[str]:
    """Construct a safe linksredirect.com affiliate URL for non-Amazon merchants.

    Returns None if cid is missing, target_url is invalid/empty, already wrapped,
    or target is Amazon with skip_amazon=True (preserves direct 100% Amazon commission).
    """
    clean_url = (target_url or "").strip()
    if not clean_url or not clean_url.lower().startswith(("http://", "https://")):
        return None
    if is_cuelinks_link(clean_url):
        return clean_url
    if skip_amazon and is_amazon_url(clean_url):
        return None
    resolved_cid = (cid if cid is not None else get_cuelinks_config()["pub_id"]).strip()
    if not resolved_cid:
        return None
    safe_subid = re.sub(r"[^a-zA-Z0-9_\-]", "", (subid or "bb_web"))[:40] or "bb_web"
    encoded = urllib.parse.quote(clean_url, safe="")
    return f"https://linksredirect.com/?cid={urllib.parse.quote(resolved_cid, safe='')}&subid={safe_subid}&url={encoded}"


def convert_url_via_api(
    target_url: str,
    subid: str = "bb_web",
    api_key: Optional[str] = None,
    channel_id: Optional[str] = None,
    timeout: float = 8.0,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    """Convert any non-Amazon merchant URL using Cuelinks Publisher API v3 POST /links/convert."""
    clean_url = (target_url or "").strip()
    if not clean_url or is_amazon_url(clean_url):
        return None
    if is_cuelinks_link(clean_url):
        return clean_url

    cfg = get_cuelinks_config()
    key = (api_key if api_key is not None else cfg["api_key"]).strip()
    ch_id = (channel_id if channel_id is not None else cfg["channel_id"]).strip()
    if not key:
        return build_cuelinks_redirect_url(clean_url, cid=cfg["pub_id"], subid=subid)

    payload: Dict[str, Any] = {
        "url": clean_url,
        "subid": re.sub(r"[^a-zA-Z0-9_\-]", "", subid)[:40] or "bb_web",
    }
    if ch_id.isdigit():
        payload["channel_id"] = int(ch_id)

    sess = session or requests.Session()
    try:
        resp = sess.post(
            f"{CUELINKS_API_BASE}/links/convert",
            headers=_auth_headers(key),
            json=payload,
            timeout=timeout,
        )
        if resp.status_code in (200, 201):
            body = resp.json()
            data = body.get("data") if isinstance(body, dict) else None
            if isinstance(data, dict) and data.get("affiliated") is not False:
                short_url = str(data.get("short_url") or "").strip()
                aff_url = str(data.get("aff_url") or "").strip()
                if short_url.startswith("https://"):
                    return short_url
                if aff_url.startswith("https://"):
                    return aff_url
        else:
            logger.warning("Cuelinks /links/convert returned HTTP %s for %s", resp.status_code, clean_url)
    except Exception as exc:
        logger.debug("Cuelinks /links/convert failed for %s: %s", clean_url, exc)

    return build_cuelinks_redirect_url(clean_url, cid=cfg["pub_id"], subid=subid)


def fetch_cuelinks_campaigns(
    api_key: Optional[str] = None,
    access_status: str = "open",
    per_page: int = 50,
    timeout: float = 10.0,
    session: Optional[requests.Session] = None,
) -> List[Dict[str, Any]]:
    """Fetch active campaigns (Flipkart, Myntra, Ajio, Croma, Nykaa, etc.) from Cuelinks API v3."""
    key = (api_key if api_key is not None else get_cuelinks_config()["api_key"]).strip()
    if not key:
        return []

    sess = session or requests.Session()
    try:
        resp = sess.get(
            f"{CUELINKS_API_BASE}/campaigns",
            headers=_auth_headers(key),
            params={
                "access_status": access_status,
                "sort": "epc_7d",
                "order": "desc",
                "per_page": max(1, min(100, int(per_page))),
            },
            timeout=timeout,
        )
        if resp.status_code != 200:
            logger.warning("Cuelinks /campaigns returned HTTP %s", resp.status_code)
            return []
        body = resp.json()
        rows = body.get("data") if isinstance(body, dict) else []
        return rows if isinstance(rows, list) else []
    except Exception as exc:
        logger.warning("Cuelinks /campaigns fetch failed: %s", exc)
        return []


def fetch_cuelinks_offers(
    api_key: Optional[str] = None,
    per_page: int = 50,
    timeout: float = 10.0,
    session: Optional[requests.Session] = None,
) -> List[Dict[str, Any]]:
    """Fetch live deals and coupons across all approved merchants from Cuelinks API v3."""
    key = (api_key if api_key is not None else get_cuelinks_config()["api_key"]).strip()
    if not key:
        return []

    sess = session or requests.Session()
    try:
        resp = sess.get(
            f"{CUELINKS_API_BASE}/offers",
            headers=_auth_headers(key),
            params={"per_page": max(1, min(100, int(per_page)))},
            timeout=timeout,
        )
        if resp.status_code != 200:
            logger.warning("Cuelinks /offers returned HTTP %s", resp.status_code)
            return []
        body = resp.json()
        rows = body.get("data") if isinstance(body, dict) else []
        return rows if isinstance(rows, list) else []
    except Exception as exc:
        logger.warning("Cuelinks /offers fetch failed: %s", exc)
        return []


def _extract_discount_pct(text: str) -> Optional[int]:
    m = re.search(r"(\d{1,2})\s*%\s*off", text or "", re.IGNORECASE)
    if m:
        val = int(m.group(1))
        if 5 <= val <= 95:
            return val
    return None


def map_cuelinks_offers_to_deals(
    offers: List[Dict[str, Any]],
    campaigns_by_id: Optional[Dict[int, Dict[str, Any]]] = None,
    pub_id: Optional[str] = None,
) -> List[Deal]:
    """Convert raw Cuelinks v3 /offers JSON objects into BharatBazaro Deal records.

    Skips Amazon offers so direct Amazon Associates keeps 100% commission.
    """
    campaigns_by_id = campaigns_by_id or {}
    resolved_pub = (pub_id if pub_id is not None else get_cuelinks_config()["pub_id"]).strip()
    deals: List[Deal] = []

    for offer in offers:
        if not isinstance(offer, dict):
            continue
        offer_id = offer.get("id")
        title = str(offer.get("title") or "").strip()
        if not offer_id or not title:
            continue

        desc = str(offer.get("description") or "").strip()
        campaign_id = offer.get("campaign_id")
        campaign = campaigns_by_id.get(campaign_id, {}) if isinstance(campaign_id, int) else {}
        raw_merchant = str(
            offer.get("campaign_name")
            or campaign.get("name")
            or ""
        ).strip()
        tracking_url = str(offer.get("tracking_url") or offer.get("url") or "").strip()
        if not tracking_url.startswith("https://"):
            continue

        if "amazon" in raw_merchant.lower() or is_amazon_url(tracking_url):
            # Keep Amazon strictly on direct Amazon Associates tag
            continue

        store = detect_cuelinks_merchant(raw_merchant or tracking_url)
        final_url = tracking_url
        if not is_cuelinks_link(tracking_url) and resolved_pub:
            subid = re.sub(r"[^a-zA-Z0-9_]", "_", f"bb_cl_{store.lower()}_{offer_id}")[:40]
            wrapped = build_cuelinks_redirect_url(tracking_url, cid=resolved_pub, subid=subid)
            if wrapped:
                final_url = wrapped

        coupon_code = str(offer.get("coupon_code") or "").strip() or None
        disc_pct = _extract_discount_pct(f"{title} {desc}")
        category = _guess_category(f"{store} {title} {desc}")
        slug_store = re.sub(r"[^a-z0-9]+", "", store.lower()) or "cl"
        deal_id = f"cl-{slug_store}-{offer_id}"

        deals.append(
            Deal(
                id=deal_id,
                retailer=store,
                title=title,
                url=final_url,
                description=desc or None,
                discount_percent=disc_pct,
                category=category,
                coupon_code=coupon_code,
                promo_code=coupon_code,
                canonical_product_id=f"cuelinks:{offer_id}",
                source_platform="cuelinks",
                matched_sources=["cuelinks"],
                buy_confidence=78,
            )
        )

    return deals


def _parse_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    m = re.search(r"\d+(?:\.\d+)?", str(value))
    if not m:
        return None
    try:
        return float(m.group(0))
    except ValueError:
        return None


def _parse_bool_flag(value: Any, default: bool = True) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    low = str(value).strip().lower()
    if low in ("false", "0", "no", "n", "disallowed"):
        return False
    if low in ("true", "1", "yes", "y", "allowed"):
        return True
    return default


def normalize_cuelinks_campaigns(
    campaigns: List[Dict[str, Any]],
    pub_id: Optional[str] = None,
    min_validation_rate: float = 0.0,
) -> List[Dict[str, Any]]:
    """Normalize Cuelinks API v3 /campaigns rows for data/cuelinks_campaigns.json & UI store strips.

    Skips Amazon campaigns (kept strictly on direct Amazon Associates tag).
    """
    resolved_pub = (pub_id if pub_id is not None else get_cuelinks_config()["pub_id"]).strip()
    normalized: List[Dict[str, Any]] = []
    seen_ids = set()

    for c in campaigns:
        if not isinstance(c, dict):
            continue
        cid = c.get("id")
        raw_name = str(c.get("name") or "").strip()
        if not cid or not raw_name or cid in seen_ids:
            continue
        tracking_url = str(c.get("tracking_url") or c.get("url") or "").strip()
        if "amazon" in raw_name.lower() or is_amazon_url(tracking_url):
            continue
        if not tracking_url.startswith("https://"):
            continue

        val_rate = _parse_float(c.get("validation_rate"))
        if val_rate is not None and val_rate < min_validation_rate:
            continue

        seen_ids.add(cid)
        store = detect_cuelinks_merchant(raw_name)
        if not is_cuelinks_link(tracking_url) and resolved_pub:
            subid = re.sub(r"[^a-zA-Z0-9_]", "_", f"bb_store_{store.lower()}_{cid}")[:40]
            wrapped = build_cuelinks_redirect_url(tracking_url, cid=resolved_pub, subid=subid)
            if wrapped:
                tracking_url = wrapped

        payout_str = str(c.get("payout") or "").strip()
        payout_num = _parse_float(payout_str) or 0.0
        epc_num = _parse_float(c.get("epc_7d")) or 0.0
        cat_raw = c.get("category") or c.get("categories") or ""
        category = _guess_category(f"{store} {raw_name} {cat_raw}")

        normalized.append(
            {
                "id": int(cid) if str(cid).isdigit() else str(cid),
                "name": raw_name,
                "merchant": store,
                "category": category,
                "payout": payout_str,
                "payout_num": payout_num,
                "epc_7d": epc_num,
                "cookie_duration": str(c.get("cookie_duration") or "").strip() or None,
                "deeplink_allowed": _parse_bool_flag(c.get("deeplink_allowed", c.get("deeplink")), default=True),
                "social_allowed": _parse_bool_flag(c.get("social_allowed", c.get("social")), default=True),
                "validation_rate": val_rate,
                "tracking_url": tracking_url,
            }
        )

    normalized.sort(key=lambda r: (r["epc_7d"], r["payout_num"]), reverse=True)
    return normalized


def sync_cuelinks_campaigns_file(
    output_path: Optional[Path] = None,
    api_key: Optional[str] = None,
    pub_id: Optional[str] = None,
    min_validation_rate: float = 0.0,
    per_page: int = 100,
    session: Optional[requests.Session] = None,
) -> List[Dict[str, Any]]:
    """Fetch open campaigns from Cuelinks API v3 and persist data/cuelinks_campaigns.json."""
    cfg = get_cuelinks_config()
    key = (api_key if api_key is not None else cfg["api_key"]).strip()
    if not key:
        return []

    raw_campaigns = fetch_cuelinks_campaigns(api_key=key, per_page=per_page, session=session)
    normalized = normalize_cuelinks_campaigns(
        raw_campaigns,
        pub_id=pub_id if pub_id is not None else cfg["pub_id"],
        min_validation_rate=min_validation_rate,
    )
    if not normalized:
        return []

    dest = Path(output_path) if output_path else (Path(__file__).resolve().parent.parent / "data" / "cuelinks_campaigns.json")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(normalized, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info("Saved %d Cuelinks partner campaigns to %s", len(normalized), dest)
    return normalized


def fetch_cuelinks_deals(per_page: int = 60) -> List[Deal]:
    """Safe entry point called by dealbot.sources.collect_all_deals().

    Returns [] cleanly when CUELINKS_API_KEY is not configured.
    """
    cfg = get_cuelinks_config()
    if not cfg["api_key"]:
        logger.debug("CUELINKS_API_KEY not set; skipping Cuelinks offers API sync.")
        return []

    campaigns = fetch_cuelinks_campaigns(api_key=cfg["api_key"], per_page=100)
    campaigns_by_id = {
        int(c["id"]): c
        for c in campaigns
        if isinstance(c, dict) and str(c.get("id", "")).isdigit()
    }
    offers = fetch_cuelinks_offers(api_key=cfg["api_key"], per_page=per_page)
    deals = map_cuelinks_offers_to_deals(
        offers,
        campaigns_by_id=campaigns_by_id,
        pub_id=cfg["pub_id"],
    )
    logger.info("Fetched %d non-Amazon Cuelinks offers (%d campaigns indexed).", len(deals), len(campaigns_by_id))
    return deals

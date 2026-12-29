import html
import urllib.parse
from dealbot.ssg_engine import (
    ensure_og_banner,
    load_cuelinks_campaigns,
    pre_render_all_pages,
    render_deal_card_html,
    generate_page_html,
)
"""
Web Feed Exporter for BharatBazaro.com and DealDash AI.
Exports high-value verified live deals and statistics to data/live_deals.json and data/stats.json.
"""

import json
import logging
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from dealbot.models import Deal, parse_rupees
from dealbot.agent import (
    TIER_1_BRANDS,
    TIER_2_BRANDS,
    get_brand_tier,
    classify_category,
    compute_buy_confidence,
)
from dealbot.price_freshness import finalize_price_claims, price_is_fresh
from dealbot.self_hosted_keepa import load_ledger

logger = logging.getLogger(__name__)

AMAZON_ASIN_REGEX = re.compile(r"/(?:dp|gp/product|exec/obidos/ASIN|aw/d)/([A-Z0-9]{10})", re.IGNORECASE)

# Synthetic test ASINs and verified dead HTTP 404 ASINs excluded from exported feeds
BLOCKED_ASINS = frozenset({
    "B000000001", "B000000002", "B000000003",
    "B0BC8P3X64", "B0CYQ4M4N5",
})


def _resolve_campaigns_for_ssg(root_dir: Path, output_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Load persisted Cuelinks campaigns (never skips partner strip even without API key)."""
    campaigns = load_cuelinks_campaigns(root_dir)
    if not campaigns and output_dir and (output_dir / "cuelinks_campaigns.json").exists():
        campaigns = load_cuelinks_campaigns(output_dir.parent)
    if not campaigns:
        try:
            from dealbot.cuelinks_client import load_or_seed_campaigns
            target_path = (output_dir or (root_dir / "data")) / "cuelinks_campaigns.json"
            campaigns = load_or_seed_campaigns(target_path)
        except Exception as e:
            logger.debug(f"load_or_seed_campaigns fallback error: {e}")
    return campaigns


def resolve_telegram_url() -> str:
    """
    Resolve the real Telegram group/channel URL dynamically.
    Checks env vars first, then queries Telegram Bot API getChat/exportChatInviteLink,
    falls back to verified @Flash_Deals_Flipkart_Amazon channel.
    """
    direct_env = (
        os.getenv("TELEGRAM_CHANNEL_URL")
        or os.getenv("TELEGRAM_INVITE_LINK")
        or os.getenv("TELEGRAM_GROUP_URL")
    )
    if direct_env and direct_env.strip():
        return direct_env.strip()

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if token and token != "replace_me" and chat_id:
        try:
            import requests
            resp = requests.get(
                f"https://api.telegram.org/bot{token}/getChat",
                params={"chat_id": chat_id},
                timeout=5,
            )
            if resp.status_code == 200:
                data = resp.json().get("result", {})
                if data.get("username"):
                    return f"https://t.me/{data['username']}"
                if data.get("invite_link"):
                    return data["invite_link"]
                # Try exportChatInviteLink if private
                resp2 = requests.get(
                    f"https://api.telegram.org/bot{token}/exportChatInviteLink",
                    params={"chat_id": chat_id},
                    timeout=5,
                )
                if resp2.status_code == 200:
                    link = resp2.json().get("result")
                    if link:
                        return link
        except Exception as e:
            logger.debug(f"Failed to query Telegram Bot API for chat URL: {e}")

    if chat_id and chat_id.startswith("@"):
        return f"https://t.me/{chat_id.lstrip('@')}"

    return "https://t.me/Flash_Deals_Flipkart_Amazon"


def sync_telegram_deals_from_dealdash(root_dir: Optional[Path] = None, timeout: float = 6.0) -> int:
    """
    Download the latest public SQLite database from DealDash_ai_Bot on GitHub
    (trying data/deals.db first, then falling back to data/state.sqlite3) with a 6s timeout,
    failing silently if offline.
    Merges newer rows from DealDash_ai_Bot's posted_deals and price_sightings tables
    into bharatbazaro/data/deals.db and bharatbazaro/data/state.sqlite3.
    """
    import tempfile
    import urllib.request

    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    urls = [
        "https://raw.githubusercontent.com/Prasad-PingFederate/DealDash_ai_Bot/main/data/state.sqlite3",
        "https://raw.githubusercontent.com/Prasad-PingFederate/DealDash_ai_Bot/main/data/dealbot.sqlite3",
    ]
    raw_bytes = None
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "BharatBazaro-Sync/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    raw_bytes = resp.read()
                    if raw_bytes and len(raw_bytes) > 1024:
                        logger.info(f"Downloaded {len(raw_bytes)} bytes from {url} for Telegram deal sync")
                        break
        except Exception as e:
            logger.debug(f"Could not fetch {url}: {e}")

    if not raw_bytes:
        return 0

    tmp_path = None
    synced_deals_count = 0
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".sqlite3") as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name

        src_conn = sqlite3.connect(tmp_path)
        src_conn.row_factory = sqlite3.Row
        src_cur = src_conn.cursor()

        # Check if posted_deals exists in source
        src_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='posted_deals'")
        if not src_cur.fetchone():
            src_conn.close()
            return 0

        src_cols = {row[1] for row in src_cur.execute("PRAGMA table_info(posted_deals)")}
        optional = ", ".join(c if c in src_cols else f"NULL AS {c}" for c in ("price_verified_at", "verified_mrp", "posted_price"))
        src_cur.execute(
            f"""
            SELECT deal_id, retailer, chat_id, message_id, caption, status, posted_at,
                   last_checked_at, category, discount, agent_score, agent_reason,
                   canonical_product_id, price, consecutive_oos_count, consecutive_spike_count, {optional}
            FROM posted_deals
            """
        )
        deals_rows = src_cur.fetchall()

        # Check if price_sightings exists in source
        src_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='price_sightings'")
        has_sightings = bool(src_cur.fetchone())
        sightings_rows = []
        if has_sightings:
            src_cur.execute(
                """
                SELECT canonical_id, min_price, max_price, avg_price, last_price,
                       sighting_count, first_seen_at, last_seen_at
                FROM price_sightings
                """
            )
            sightings_rows = src_cur.fetchall()
        src_conn.close()

        # Destination databases: data/deals.db and data/state.sqlite3
        data_dir = root_dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)
        dest_dbs = [data_dir / "deals.db", data_dir / "state.sqlite3"]

        ddl_posted_deals = """
            CREATE TABLE IF NOT EXISTS posted_deals (
                deal_id TEXT PRIMARY KEY,
                retailer TEXT,
                chat_id TEXT,
                message_id INTEGER,
                caption TEXT,
                status TEXT DEFAULT 'active',
                posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_checked_at TIMESTAMP,
                category TEXT,
                discount INTEGER,
                agent_score INTEGER,
                agent_reason TEXT,
                canonical_product_id TEXT,
                price INTEGER,
                consecutive_oos_count INTEGER DEFAULT 0,
                consecutive_spike_count INTEGER DEFAULT 0
            )
        """
        ddl_sightings = """
            CREATE TABLE IF NOT EXISTS price_sightings (
                canonical_id TEXT PRIMARY KEY,
                min_price INTEGER NOT NULL,
                max_price INTEGER NOT NULL,
                avg_price REAL NOT NULL,
                last_price INTEGER NOT NULL,
                sighting_count INTEGER NOT NULL DEFAULT 1,
                first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """

        verified_cache = {}
        cache_p = root_dir / "data" / "image_cache.json"
        if cache_p.exists():
            try:
                verified_cache = json.loads(cache_p.read_text(encoding="utf-8"))
            except Exception:
                verified_cache = {}

        for db_file in dest_dbs:
            try:
                with sqlite3.connect(db_file, timeout=10.0) as dst_conn:
                    dst_cur = dst_conn.cursor()
                    dst_cur.execute(ddl_posted_deals)
                    dst_cur.execute(ddl_sightings)
                    dst_cols = {row[1] for row in dst_cur.execute("PRAGMA table_info(posted_deals)")}
                    for col in ("price_verified_at TIMESTAMP", "verified_mrp INTEGER", "posted_price INTEGER"):
                        if col.split()[0] not in dst_cols:
                            dst_cur.execute(f"ALTER TABLE posted_deals ADD COLUMN {col}")

                    for r in deals_rows:
                        raw_did = str(r["deal_id"] if isinstance(r, sqlite3.Row) else r[0]).replace("amz-", "").strip().upper()
                        if verified_cache and raw_did.startswith("B0") and raw_did not in verified_cache:
                            continue
                        dst_cur.execute(
                            """
                            INSERT INTO posted_deals (
                                deal_id, retailer, chat_id, message_id, caption, status, posted_at,
                                last_checked_at, category, discount, agent_score, agent_reason,
                                canonical_product_id, price, consecutive_oos_count, consecutive_spike_count,
                                price_verified_at, verified_mrp, posted_price
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT(deal_id) DO UPDATE SET
                                -- Our own newer Amazon check wins over DealDash's older price and status.
                                status = CASE WHEN posted_deals.price_verified_at > COALESCE(excluded.price_verified_at, '')
                                    THEN posted_deals.status ELSE excluded.status END,
                                price = CASE WHEN posted_deals.price_verified_at > COALESCE(excluded.price_verified_at, '')
                                    THEN posted_deals.price ELSE COALESCE(excluded.price, posted_deals.price) END,
                                verified_mrp = CASE WHEN posted_deals.price_verified_at > COALESCE(excluded.price_verified_at, '')
                                    THEN posted_deals.verified_mrp ELSE excluded.verified_mrp END,
                                price_verified_at = NULLIF(MAX(COALESCE(posted_deals.price_verified_at, ''), COALESCE(excluded.price_verified_at, '')), ''),
                                posted_price = COALESCE(excluded.posted_price, posted_deals.posted_price),
                                last_checked_at = NULLIF(MAX(COALESCE(posted_deals.last_checked_at, ''), COALESCE(excluded.last_checked_at, '')), ''),
                                message_id = COALESCE(excluded.message_id, posted_deals.message_id),
                                chat_id = COALESCE(excluded.chat_id, posted_deals.chat_id)
                            """,
                            tuple(r),
                        )

                    for s in sightings_rows:
                        dst_cur.execute(
                            """
                            INSERT INTO price_sightings (
                                canonical_id, min_price, max_price, avg_price, last_price,
                                sighting_count, first_seen_at, last_seen_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT(canonical_id) DO UPDATE SET
                                min_price = MIN(price_sightings.min_price, excluded.min_price),
                                max_price = MAX(price_sightings.max_price, excluded.max_price),
                                -- The same rows are synced on every run, so counts must not be added up.
                                avg_price = excluded.avg_price,
                                last_price = excluded.last_price,
                                sighting_count = MAX(price_sightings.sighting_count, excluded.sighting_count),
                                last_seen_at = MAX(price_sightings.last_seen_at, excluded.last_seen_at)
                            """,
                            tuple(s),
                        )
                    dst_conn.commit()
            except Exception as e:
                logger.warning(f"Error merging Telegram deals into {db_file}: {e}")

        synced_deals_count = len(deals_rows)
        logger.info(f"Successfully synced {synced_deals_count} Telegram deals from DealDash into BharatBazaro databases.")
    except Exception as e:
        logger.warning(f"Failed to sync DealDash SQLite deals: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass

    return synced_deals_count


def sync_live_deals_json_from_dealdash(output_dir: Path, timeout: float = 6.0) -> int:
    """
    Download latest verified deals from DealDash_ai_Bot live_deals.json on GitHub,
    merging fresh items directly into data/live_deals.json.
    """
    import urllib.request
    url = "https://raw.githubusercontent.com/Prasad-PingFederate/DealDash_ai_Bot/main/data/live_deals.json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "BharatBazaro-Sync/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                raw_text = resp.read().decode("utf-8")
                remote_deals = json.loads(raw_text)
                if isinstance(remote_deals, list) and remote_deals:
                    local_deals_path = output_dir / "live_deals.json"
                    existing_deals = []
                    if local_deals_path.exists():
                        try:
                            with open(local_deals_path, "r", encoding="utf-8") as f:
                                existing_deals = json.load(f)
                        except Exception:
                            pass
                    verified_cache = {}
                    cache_p = output_dir / "image_cache.json"
                    if cache_p.exists():
                        try:
                            verified_cache = json.loads(cache_p.read_text(encoding="utf-8"))
                        except Exception:
                            verified_cache = {}
                    by_asin = {d["asin"]: d for d in existing_deals if isinstance(d, dict) and "asin" in d and (not verified_cache or d["asin"] in verified_cache)}
                    merged_count = 0
                    for rd in remote_deals:
                        asin = str(rd.get("asin") or "").strip().upper()
                        if not asin or (verified_cache and asin not in verified_cache):
                            continue
                        if asin not in by_asin or (rd.get("updated_at") or 0) >= (by_asin[asin].get("updated_at") or 0):
                            by_asin[asin] = rd
                            merged_count += 1
                    merged_list = list(by_asin.values())
                    with open(local_deals_path, "w", encoding="utf-8") as f:
                        json.dump(merged_list, f, indent=2, ensure_ascii=False)
                    logger.info(f"Synced {merged_count} verified deals from DealDash live_deals.json")
                    return merged_count
    except Exception as e:
        logger.debug(f"Could not sync live_deals.json from DealDash: {e}")
    return 0


def append_ascsubtag(base_url: Optional[str], asin: Optional[str], subtag: str = "bb-grid", title: Optional[str] = None) -> str:
    """Cleanly append or replace ascsubtag on base affiliate URL (preserving linkCode=ll1), or fall back to tagged search URL."""
    from dealbot.amazon_link_guard import build_amazon_search_url, extract_asin, is_valid_asin

    try:
        from dealbot.affiliate_tags import get_affiliate_tag_for_asin
        tag = get_affiliate_tag_for_asin(asin)
    except Exception:
        tag = (os.getenv("AMAZON_TAG") or os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21").strip()
    if base_url:
        try:
            _host_low = (urllib.parse.urlsplit(str(base_url)).hostname or "").lower().removeprefix("www.")
        except Exception:
            _host_low = ""
        if _host_low in ("amzn.to", "amzn.in", "amzn.eu", "a.co"):
            return str(base_url)
    if base_url and ("amazon." in base_url or "amzn." in base_url):
        try:
            parsed = urllib.parse.urlsplit(str(base_url))
            query_dict = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
            flat_qs = {k: v[0] if isinstance(v, list) and len(v) == 1 else v for k, v in query_dict.items()}
            flat_qs["tag"] = tag
            if not flat_qs.get("linkCode"):
                flat_qs["linkCode"] = "ll1"
            flat_qs["ascsubtag"] = subtag
            if "tag" not in flat_qs or not flat_qs["tag"]:
                flat_qs["tag"] = tag
            if "/s" in parsed.path.lower() and "linkCode" not in flat_qs:
                flat_qs["linkCode"] = "ll1"
            new_query = urllib.parse.urlencode(flat_qs, doseq=True)
            return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, new_query, parsed.fragment))
        except Exception:
            clean = re.sub(r"[?&]ascsubtag=[^&]*", "", str(base_url)).rstrip("?&")
            sep = "&" if "?" in clean else "?"
            lc = "" if "linkCode=" in clean else "linkCode=ll1&"
            return f"{clean}{sep}{lc}ascsubtag={subtag}"
    clean_asin = extract_asin(asin)
    if clean_asin and is_valid_asin(clean_asin):
        return f"https://www.amazon.in/dp/{clean_asin}?tag={tag}&linkCode=ll1&ascsubtag={subtag}"
    return build_amazon_search_url(title, tag=tag, subtag=subtag)


def fetch_remote_dealdash_feed(
    feed_url: Optional[str] = None,
    timeout: float = 10.0
) -> Optional[List[Dict[str, Any]]]:
    """Fetch deals_feed.json directly from DealDash_ai_Bot on GitHub.

    Controlled by USE_REMOTE_FEED=true and DEALDASH_FEED_URL.
    Returns None on failure to trigger automatic fallback to local ingestion.
    """
    if os.getenv("USE_REMOTE_FEED", "false").lower() != "true":
        return None

    url = (
        feed_url
        or os.getenv("DEALDASH_FEED_URL")
        or "https://raw.githubusercontent.com/Prasad-PingFederate/DealDash_ai_Bot/main/data/deals_feed.json"
    ).strip()

    logger.info("USE_REMOTE_FEED is active. Fetching canonical deals feed from %s", url)

    # 1. Local file path / mock handling for tests and offline builds
    try:
        clean_path = url.replace("file://", "")
        if os.path.exists(clean_path):
            with open(clean_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    logger.info("Successfully loaded %d remote deals from local feed file: %s", len(data), clean_path)
                    return data
    except Exception as e:
        logger.debug("Local path check for remote feed bypassed: %s", e)

    # 2. Remote HTTP fetch from DealDash_ai_Bot
    try:
        import urllib.request
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "BharatBazaro-RemoteFeedIngest/1.0",
                "Accept": "application/json",
            }
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                raw_text = resp.read().decode("utf-8")
                data = json.loads(raw_text)
                if isinstance(data, list) and data:
                    logger.info("Successfully fetched %d deals from %s", len(data), url)
                    return data
                logger.warning("Remote feed at %s was empty or invalid JSON array.", url)
            else:
                logger.warning("Remote feed HTTP status %s from %s", resp.status, url)
    except Exception as e:
        logger.warning("Failed to fetch remote feed from %s (%s). Falling back to existing ingestion logic.", url, e)

    return None


PLACEHOLDER_TITLE_RE = re.compile(
    r"^(?:Amazon\s+Deal|Trending\s+Amazon\s+Deal|Amazon\s+Special\s+Deal|Amazon\s+Verified\s+Deal|Deal\s+on\s+Amazon)[\s\-:]*\(?B0[A-Z0-9]{8}\)?$|^B0[A-Z0-9]{8}$",
    re.IGNORECASE,
)


def is_placeholder_deal_title(title: Optional[str]) -> bool:
    """Return True if title is missing, too short, or matches placeholder patterns like 'Amazon Deal B0XXXXXXXX'."""
    if not title or not isinstance(title, str):
        return True
    clean = html.unescape(title).strip()
    if len(clean) < 8:
        return True
    if PLACEHOLDER_TITLE_RE.match(clean):
        return True
    if re.match(r"^Amazon\s+Deal\s+B0[A-Z0-9]{8}$", clean, re.IGNORECASE):
        return True
    return False


def is_synthetic_mrp(price: int, mrp: int, disc_pct: int = 0) -> bool:
    """Return True if MRP is an unverified synthetic 1.5x or back-calculated price/(1-disc/100) value."""
    if price <= 0 or mrp <= price:
        return True
    synthetic_15x = int(round(price * 1.5))
    calc_disc = int(round(((mrp - price) / mrp) * 100)) if mrp > 0 else 0
    if abs(mrp - synthetic_15x) <= 2 and (disc_pct in (33, 34) or calc_disc in (33, 34)):
        return True
    # Reject back-calculated MRPs like round(price / (1 - disc/100)) that produce non-retail endings
    # (genuine Indian printed MRPs overwhelmingly end in multiples of 5 or ...49/...99).
    check_disc = disc_pct if 10 <= disc_pct < 95 else calc_disc
    if 10 <= check_disc < 95:
        back_calc = int(round(price / (1.0 - check_disc / 100.0)))
        odd_ending = (mrp % 10 != 0) and (mrp % 50 != 49) and (mrp % 100 != 95)
        if odd_ending and abs(mrp - back_calc) <= 2:
            return True
    return False


def is_synthetic_rating(rating: Any, review_count: Any) -> bool:
    """Return True if rating/review_count match the hardcoded 4.2 (1500) fallback."""
    if rating is None or review_count is None:
        return True
    try:
        r_val = float(rating)
        c_val = int(review_count)
    except (TypeError, ValueError):
        return True
    if r_val <= 0 or c_val <= 0:
        return True
    if abs(r_val - 4.2) < 0.01 and c_val == 1500:
        return True
    return False


def load_unified_verified_metadata(root_dir: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """
    Build a unified ASIN -> verified metadata lookup combining:
    1. data/image_cache.json (287+ verified /images/I/ URLs and real product titles)
    2. data/deals.json (171+ curated deals with verified /images/I/ URLs, titles, MRPs, ratings, categories)
    """
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    meta_by_asin: Dict[str, Dict[str, Any]] = {}

    cache_path = root_dir / "data" / "image_cache.json"
    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                raw_cache = json.load(f)
            if isinstance(raw_cache, dict):
                for k, val in raw_cache.items():
                    asin = str(k).strip().upper()
                    if len(asin) == 10 and isinstance(val, dict):
                        entry: Dict[str, Any] = {}
                        img = str(val.get("image_url") or "").strip()
                        if img.startswith("http") and "/images/P/" not in img:
                            entry["image_url"] = img
                        t = str(val.get("title") or "").strip()
                        if t and not is_placeholder_deal_title(t):
                            entry["title"] = html.unescape(t).strip()
                        if entry:
                            meta_by_asin[asin] = entry
        except Exception as e:
            logger.debug(f"Failed loading image_cache.json in load_unified_verified_metadata: {e}")

    deals_path = root_dir / "data" / "deals.json"
    if deals_path.exists():
        try:
            with open(deals_path, "r", encoding="utf-8") as f:
                seed_list = json.load(f)
            if isinstance(seed_list, list):
                for item in seed_list:
                    if not isinstance(item, dict):
                        continue
                    asin = extract_asin(item.get("url") or item.get("canonical_product_id") or item.get("id") or "")
                    if not asin or len(asin) != 10:
                        continue
                    entry = meta_by_asin.setdefault(asin, {})
                    img = str(item.get("image_url") or "").strip()
                    if img.startswith("http") and "/images/P/" not in img:
                        entry["image_url"] = img
                    t = str(item.get("title") or "").strip()
                    if t and not is_placeholder_deal_title(t):
                        entry["title"] = html.unescape(t).strip()
                    orig_p = parse_rupees(item.get("original_price"))
                    curr_p = parse_rupees(item.get("current_price"))
                    if curr_p and curr_p > 0:
                        entry["verified_price"] = curr_p
                    if orig_p and curr_p and orig_p > curr_p:
                        entry["mrp"] = orig_p
                        entry["mrp_verified"] = True
                    if item.get("rating") and item.get("review_count") and not is_synthetic_rating(item.get("rating"), item.get("review_count")):
                        entry["rating"] = float(item["rating"])
                        entry["review_count"] = int(item["review_count"])
                        entry["rating_verified"] = True
                    if item.get("category"):
                        entry["category"] = item.get("category")
                    if item.get("bank_offer"):
                        entry["bank_offer"] = item.get("bank_offer")
                    if item.get("coupon_code"):
                        entry["coupon_code"] = item.get("coupon_code")
        except Exception as e:
            logger.debug(f"Failed loading deals.json in load_unified_verified_metadata: {e}")

    return meta_by_asin


def process_remote_deals_feed(
    remote_deals: List[Dict[str, Any]],
    max_items: int = 250,
    root_dir: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Transform canonical deals_feed.json into BharatBazaro live_deals format, prioritizing verified deals with real images & titles."""
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    verified_meta = load_unified_verified_metadata(root_dir)
    processed_deals: List[Dict[str, Any]] = []
    seen_asins = set()
    now_epoch = int(time.time())
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    now_ist_str = now_ist.strftime("%Y-%m-%d %H:%M IST")

    for item in remote_deals:
        asin = extract_asin(item.get("asin") or item.get("id")) or str(item.get("asin") or "").strip().upper()
        if not asin or len(asin) != 10 or asin in seen_asins or asin in BLOCKED_ASINS:
            continue

        meta = verified_meta.get(asin, {})

        raw_title = str(meta.get("title") or item.get("title") or "").strip()
        # Strictly block unscraped placeholder titles ("Amazon Deal B0XXXXXXXX")
        if is_placeholder_deal_title(raw_title):
            continue

        title = html.unescape(raw_title).strip()

        # Resolve high-res /images/I/ or valid merchant image URL from verified_meta first,
        # allowing valid NEW DealDash ASINs without requiring pre-seeding in image_cache.json.
        raw_img = str(meta.get("image_url") or item.get("image_url") or "").strip()
        if not raw_img or "/images/P/" in raw_img or not raw_img.startswith(("http://", "https://")):
            raw_img = str(meta.get("image_url") or "").strip()

        # Block deals that only have an unverified /images/P/ 1x1 GIF pixel or missing image
        if not raw_img or "/images/P/" in raw_img or not raw_img.startswith(("http://", "https://")):
            continue

        seen_asins.add(asin)

        category = map_ui_category(str(item.get("category") or meta.get("category") or "General"), title)
        brand = detect_brand(title) or "Amazon"
        b_tier_int = get_brand_tier(title)
        tier_map = {1: "tier1", 2: "tier2", 0: "unbranded"}
        brand_tier = tier_map.get(b_tier_int, "unbranded")

        live_price = int(round(float(item.get("live_price") or item.get("effective_price") or item.get("price") or 0)))
        eff_price = int(round(float(item.get("effective_price") or live_price or 0)))
        raw_mrp = int(round(float(item.get("mrp") or 0)))
        raw_disc_pct = int(round(float(item.get("discount_pct") or item.get("effective_discount_pct") or 0)))
        # When this price was read on Amazon; 0 = never. `updated_at` in the feed is only its file time.
        price_verified_epoch = int(item.get("price_verified_at_epoch") or 0)

        # Repair corrupted upstream ₹999 (and dummy ₹1,999 MRP) fallback prices using verified seed prices
        verified_seed_price = int(meta.get("verified_price") or 0)
        is_dummy_999 = not price_verified_epoch and (eff_price == 999 or live_price == 999)
        if is_dummy_999 and verified_seed_price > 0 and verified_seed_price != 999:
            if verified_seed_price < 49:
                # Skip scraping glitch items (e.g. ₹18 pot) that were masked as ₹999
                continue
            live_price = verified_seed_price
            eff_price = verified_seed_price
            if raw_mrp == 1999 and not (meta.get("mrp_verified") and meta.get("mrp")):
                raw_mrp = 0
                raw_disc_pct = 0
        elif is_dummy_999 and raw_mrp >= 4500 and verified_seed_price != 999:
            # Block unverified ₹999 glitch on high-MRP items (e.g. TV/Chimney/Air Fryer)
            continue

        if eff_price < 49:
            continue

        # Strip synthetic 1.5x MRP (33% OFF) and fake 999/1999 pairs; mark mrp_verified=True only when verified
        mrp_verified = False
        if price_verified_epoch:
            # The MRP must come from the same Amazon page as the price, not from our old seed file.
            mrp = raw_mrp if raw_mrp > eff_price else 0
            mrp_verified = mrp > 0
        elif meta.get("mrp_verified") and meta.get("mrp") and int(meta["mrp"]) > eff_price:
            mrp = int(meta["mrp"])
            mrp_verified = True
        elif raw_mrp > eff_price and not is_synthetic_mrp(eff_price, raw_mrp, raw_disc_pct) and not (eff_price == 999 and raw_mrp == 1999):
            mrp = raw_mrp
            mrp_verified = bool(item.get("mrp_verified") is True)
        else:
            mrp = 0
            mrp_verified = False

        if mrp > eff_price:
            disc_pct = int(round(((mrp - live_price) / mrp) * 100)) if mrp > live_price > 0 else int(round(((mrp - eff_price) / mrp) * 100))
            eff_disc_pct = int(round(((mrp - eff_price) / mrp) * 100))
            savings = max(0, mrp - eff_price)
            # Reject impossible >=92% discounts unless verified in seed metadata at the same price
            if eff_disc_pct >= 92 and verified_seed_price != eff_price:
                mrp = 0
                mrp_verified = False
                disc_pct = 0
                eff_disc_pct = 0
                savings = 0
        else:
            mrp = 0
            disc_pct = 0
            eff_disc_pct = 0
            savings = 0

        coupon_disc = int(round(float(item.get("coupon_discount") or 0))) if item.get("coupon_discount") else None

        # Only include rating & review_count when verified (never hardcoded 4.2 / 1500)
        raw_rating = item.get("rating")
        raw_reviews = item.get("review_count")
        rating_verified = False
        rating: Optional[float] = None
        reviews: Optional[int] = None
        if meta.get("rating_verified") and meta.get("rating") and meta.get("review_count"):
            rating = float(meta["rating"])
            reviews = int(meta["review_count"])
            rating_verified = True
        elif not is_synthetic_rating(raw_rating, raw_reviews):
            rating = float(raw_rating)
            reviews = int(raw_reviews)
            rating_verified = True

        try:
            from dealbot.affiliate_tags import get_affiliate_tag_for_asin
            active_tag = get_affiliate_tag_for_asin(asin)
        except Exception:
            active_tag = (os.getenv("AMAZON_TAG") or os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21").strip()
        # Guard against broken/unverified ASINs: tagged search instead of a dead /dp/ page
        from dealbot.amazon_link_guard import build_amazon_search_url, is_valid_asin
        if item.get("link_status") == "fallback_search" or item.get("asin_verified") is False or not is_valid_asin(asin):
            base_url = build_amazon_search_url(title, tag=active_tag, subtag="bb-grid")
        else:
            base_url = f"https://www.amazon.in/dp/{asin}?tag={active_tag}&linkCode=ll1"
        aff_url_grid = append_ascsubtag(base_url, asin, "bb-grid", title=title)
        aff_url_seo = append_ascsubtag(base_url, asin, "bb-seo", title=title)
        aff_url_bazarai = append_ascsubtag(base_url, asin, "bb-bazarai", title=title)
        aff_url_shorts = append_ascsubtag(base_url, asin, "bb-shorts", title=title)

        # Enrich with real self-hosted price ledger history whenever tracked observations exist
        # (no fabricated 0.62*MRP historical averages)
        raw_hist_avg = int(round(float(item.get("historical_avg") or 0))) if item.get("historical_avg") else 0
        realistic_avg = raw_hist_avg if (raw_hist_avg > eff_price and (mrp == 0 or raw_hist_avg < mrp)) else None
        tracked_min = eff_price
        tracked_max = mrp if mrp > eff_price else None
        tracked_days = 1
        try:
            from dealbot.self_hosted_keepa import get_tracked_stats_for_asin
            ts = get_tracked_stats_for_asin(asin, current_price=eff_price, mrp=mrp)
            if ts:
                tracked_days = int(ts.get("tracked_days") or 1)
                tracked_min = min(eff_price, int(ts.get("tracked_min") or eff_price))
                if int(ts.get("tracked_max") or 0) > (tracked_max or 0):
                    tracked_max = int(ts["tracked_max"])
                if tracked_days >= 2 and int(ts.get("tracked_avg") or 0) > 0:
                    realistic_avg = int(ts["tracked_avg"])
        except Exception:
            pass

        # Calibrated loot & all-time-low classification (avoid flagging 70%+ of catalog)
        price_ctx = "all_time_low" if (tracked_days >= 14 and eff_price <= tracked_min) else "real_drop"
        has_coupon_or_bank = bool(coupon_disc or meta.get("coupon_code") or meta.get("bank_offer") or item.get("bank_offer"))

        # Recompute Conversion-First EPC instead of blindly trusting upstream price*rate score
        try:
            from dealbot.profit_ranker import compute_conversion_epc
            epc = compute_conversion_epc(
                deal_price=eff_price,
                category=category,
                title=title,
                discount_pct=eff_disc_pct,
                brand_tier=brand_tier,
                has_coupon_or_bank=has_coupon_or_bank,
                is_loot=bool(eff_disc_pct >= 55 and mrp_verified and savings >= 500),
                is_fresh=True,
                verdict="all-time low" if price_ctx == "all_time_low" else "good buy",
            )
        except Exception:
            epc = float(item.get("epc_score") or item.get("score") or 75.0)

        score = epc if epc > 0 else 78.0
        trending_score = score
        is_loot = bool((eff_disc_pct >= 55 and mrp_verified and savings >= 500) or score >= 85)
        buy_conf = int(min(99, max(75, int(74 + min(24, eff_disc_pct * 0.35 + (6 if brand_tier == "tier1" else 0))))))

        # Parse timestamp safely so last_verified_at_epoch is always a valid int
        item_updated = item.get("last_verified_at_epoch") or item.get("updated_at")
        verified_epoch = parse_posted_epoch(item_updated) if item_updated else now_epoch

        d = {
            "id": f"amazon:{asin}",
            "asin": asin,
            "title": title,
            "brand": brand,
            "brand_tier": brand_tier,
            "category": category,
            "image_url": raw_img,
            "affiliate_tag": active_tag,
            "base_affiliate_url": base_url,
            "affiliate_url": aff_url_grid,
            "affiliate_url_grid": aff_url_grid,
            "affiliate_url_seo": aff_url_seo,
            "affiliate_url_bazarai": aff_url_bazarai,
            "affiliate_url_shorts": aff_url_shorts,
            "mrp": mrp,
            "mrp_verified": mrp_verified,
            "list_price": live_price,
            "effective_price": eff_price,
            "coupon_discount": coupon_disc,
            "coupon_text": f"Apply ₹{coupon_disc:,} coupon" if coupon_disc else None,
            "promo_code": item.get("promo_code") or None,
            "bank_offer": item.get("bank_offer") or None,
            "discount_pct": disc_pct,
            "effective_discount_pct": eff_disc_pct,
            "savings_inr": savings,
            "rating": rating,
            "review_count": reviews,
            "rating_verified": rating_verified,
            "epc_score": epc,
            "score": score,
            "trending_score": trending_score,
            "buy_confidence": buy_conf,
            "price_context": price_ctx,
            "historical_min": tracked_min,
            "historical_avg": realistic_avg,
            "historical_max": tracked_max,
            "tracked_days": tracked_days,
            "is_loot": is_loot,
            "is_diwali_steal": False,
            "is_cookie_magnet": bool(eff_price <= 499),
            "is_daily_essential": bool(category in ("Home & Kitchen", "Personal Care & Grocery")),
            "is_further_drop": False,
            "source_count": 1,
            "extra_offers": [],
            "claim_steps": ["Click affiliate link", "Add to Amazon cart", "Complete purchase"],
            "expired": False,
            "price_spiked": False,
            "posted_to_telegram": True,
            "video_eligible": bool(item.get("video_eligible")),
            "posted_at_epoch": verified_epoch,
            "price_verified_at_epoch": price_verified_epoch,
            "last_verified_at_epoch": verified_epoch,
            "last_verified_at_ist": now_ist_str,
            "age_hours": round(max(0.1, (now_epoch - verified_epoch) / 3600.0), 1),
            "is_new": True,
            "is_fresh": True,
            "updated_at": now_utc_str,
            "updated_at_epoch": verified_epoch,
            "updated_at_ist": now_ist_str,
        }
        try:
            from dealbot.ssg_engine import is_low_roi_or_zero_commission
            if is_low_roi_or_zero_commission(d):
                continue
        except Exception:
            pass
        processed_deals.append(d)

    # Supplement with verified seed deals from data/deals.json so all categories have rich verified products
    local_deals_path = root_dir / "data" / "deals.json"
    if local_deals_path.exists():
        try:
            from dealbot.ssg_engine import is_low_roi_or_zero_commission
            raw_seeds = json.loads(local_deals_path.read_text(encoding="utf-8"))
            if isinstance(raw_seeds, list):
                for sd in raw_seeds:
                    if not isinstance(sd, dict):
                        continue
                    s_asin = extract_asin(str(sd.get("id") or sd.get("url") or ""))
                    if not s_asin or len(s_asin) != 10 or s_asin in seen_asins:
                        continue
                    s_title = str(sd.get("title") or "").strip()
                    s_img = str(sd.get("image_url") or "").strip()
                    if not s_img or "/images/P/" in s_img or is_placeholder_deal_title(s_title):
                        continue
                    s_price = parse_rupees(sd.get("current_price") or sd.get("price") or 0) or 0
                    if s_price <= 0:
                        continue
                    s_mrp_raw = parse_rupees(sd.get("original_price") or 0) or 0
                    s_mrp_ver = bool(s_mrp_raw > s_price and not is_synthetic_mrp(s_price, s_mrp_raw))
                    s_mrp = s_mrp_raw if s_mrp_ver else 0
                    s_disc = int(round(((s_mrp - s_price) / s_mrp) * 100)) if (s_mrp_ver and s_mrp > s_price) else 0
                    s_sav = max(0, s_mrp - s_price) if (s_mrp_ver and s_mrp > s_price) else 0
                    s_brand = detect_brand(s_title) or "Amazon"
                    s_btier_int = get_brand_tier(s_title)
                    s_btier = {1: "tier1", 2: "tier2", 0: "unbranded"}.get(s_btier_int, "unbranded")
                    s_cat = map_ui_category(str(sd.get("category") or "General"), s_title)
                    s_rat = float(sd.get("rating") or 0)
                    s_rev = int(sd.get("review_count") or 0)
                    s_rat_ver = not is_synthetic_rating(s_rat, s_rev)
                    if not s_rat_ver:
                        s_rat = None
                        s_rev = None
                    try:
                        from dealbot.affiliate_tags import get_affiliate_tag_for_asin
                        s_tag = get_affiliate_tag_for_asin(s_asin)
                    except Exception:
                        s_tag = (os.getenv("AMAZON_TAG") or os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21").strip()
                    s_base = f"https://www.amazon.in/dp/{s_asin}?tag={s_tag}&linkCode=ll1"
                    s_score = float(sd.get("agent_score") or 82.0)
                    seed_obj = {
                        "id": f"amazon:{s_asin}",
                        "asin": s_asin,
                        "title": s_title,
                        "brand": s_brand,
                        "brand_tier": s_btier,
                        "category": s_cat,
                        "image_url": s_img,
                        "affiliate_tag": s_tag,
                        "base_affiliate_url": s_base,
                        "affiliate_url": append_ascsubtag(s_base, s_asin, "bb-grid"),
                        "affiliate_url_grid": append_ascsubtag(s_base, s_asin, "bb-grid"),
                        "affiliate_url_seo": append_ascsubtag(s_base, s_asin, "bb-seo"),
                        "affiliate_url_bazarai": append_ascsubtag(s_base, s_asin, "bb-bazarai"),
                        "affiliate_url_shorts": append_ascsubtag(s_base, s_asin, "bb-shorts"),
                        "mrp": s_mrp,
                        "mrp_verified": s_mrp_ver,
                        "list_price": s_price,
                        "effective_price": s_price,
                        "coupon_discount": 0,
                        "coupon_text": None,
                        "promo_code": sd.get("coupon_code") or None,
                        "bank_offer": sd.get("bank_offer") or None,
                        "discount_pct": s_disc,
                        "effective_discount_pct": s_disc,
                        "savings_inr": s_sav,
                        "rating": s_rat,
                        "review_count": s_rev,
                        "rating_verified": s_rat_ver,
                        "epc_score": s_score,
                        "score": s_score,
                        "trending_score": s_score,
                        "buy_confidence": int(min(98, max(78, s_score))),
                        "price_context": "real_drop",
                        "historical_min": s_price,
                        "historical_avg": None,
                        "historical_max": s_mrp if s_mrp > s_price else None,
                        "tracked_days": 1,
                        "is_loot": bool((s_disc >= 55 and s_mrp_ver and s_sav >= 500) or s_score >= 85),
                        "is_diwali_steal": False,
                        "is_cookie_magnet": bool(s_price <= 499),
                        "is_daily_essential": bool(s_cat in ("Home & Kitchen", "Personal Care & Grocery")),
                        "is_further_drop": False,
                        "source_count": 1,
                        "extra_offers": [],
                        "claim_steps": ["Click affiliate link", "Add to Amazon cart", "Complete purchase"],
                        "expired": False,
                        "price_spiked": False,
                        "posted_to_telegram": True,
                        "video_eligible": False,
                        "posted_at_epoch": now_epoch,
                        "price_verified_at_epoch": 0,
                        "last_verified_at_epoch": now_epoch,
                        "last_verified_at_ist": now_ist_str,
                        "age_hours": 0.2,
                        "is_new": True,
                        "is_fresh": True,
                        "updated_at": now_utc_str,
                        "updated_at_epoch": now_epoch,
                        "updated_at_ist": now_ist_str,
                    }
                    if not is_low_roi_or_zero_commission(seed_obj):
                        try:
                            from dealbot.profit_ranker import compute_conversion_epc
                            c_epc = compute_conversion_epc(
                                deal_price=s_price,
                                category=s_cat,
                                title=s_title,
                                discount_pct=s_disc,
                                brand_tier=s_btier,
                                has_coupon_or_bank=bool(sd.get("coupon_code") or sd.get("bank_offer")),
                                is_loot=bool(s_disc >= 50),
                                is_fresh=True,
                            )
                            seed_obj["epc_score"] = c_epc
                            seed_obj["score"] = c_epc
                            seed_obj["trending_score"] = c_epc
                        except Exception:
                            pass
                        seen_asins.add(s_asin)
                        processed_deals.append(seed_obj)
        except Exception as e:
            logger.debug(f"Seed deal enrichment in process_remote_deals_feed skipped: {e}")

    # Primary sort: strong discount (>=25% or loot) + verified MRP + conversion-first EPC
    processed_deals.sort(
        key=lambda x: (
            1 if (int(x.get("effective_discount_pct") or 0) >= 25 or x.get("is_loot")) else 0,
            1 if x.get("mrp_verified") else 0,
            float(x.get("epc_score") or 0.0),
            float(x.get("score") or 0.0),
        ),
        reverse=True,
    )

    # 70/30 Frontpage Merchandising Interleaver:
    # Top 24 slots strictly balance ~70% high-velocity impulse steals (<=₹1,499) + ~30% sweet-spot
    # high-commission anchors (₹1,500-₹9,999), capping any single brand to <=2 slots in Top 12
    # and keeping >₹15,000 heavy appliances out of the immediate fold.
    impulse_pool = [
        x for x in processed_deals
        if (x.get("effective_price") or 0) <= 1499
        and (int(x.get("effective_discount_pct") or 0) >= 30 or x.get("is_loot"))
    ]
    anchor_pool = [
        x for x in processed_deals
        if 1500 <= (x.get("effective_price") or 0) <= 9999
        and (int(x.get("effective_discount_pct") or 0) >= 30 or x.get("is_loot"))
    ]
    picked_asins = set()
    brand_counts: Dict[str, int] = {}
    frontpage: List[Dict[str, Any]] = []

    def _pop_next(pool: List[Dict[str, Any]], enforce_brand_cap: bool) -> Optional[Dict[str, Any]]:
        for item in pool:
            a = item.get("asin")
            if not a or a in picked_asins:
                continue
            b = str(item.get("brand") or "other").lower()
            if enforce_brand_cap and b not in ("other", "amazon") and brand_counts.get(b, 0) >= 2:
                continue
            picked_asins.add(a)
            brand_counts[b] = brand_counts.get(b, 0) + 1
            return item
        return None

    # Pattern per 10 slots: 7 impulse cookie-magnets + 3 mid-ticket anchors (I, I, A, I, I, A, I, I, I, A)
    slot_pattern = ["I", "I", "A", "I", "I", "A", "I", "I", "I", "A"] * 3
    for idx, slot_kind in enumerate(slot_pattern):
        enforce_cap = idx < 12
        primary_pool = impulse_pool if slot_kind == "I" else anchor_pool
        fallback_pool = anchor_pool if slot_kind == "I" else impulse_pool
        chosen = _pop_next(primary_pool, enforce_cap) or _pop_next(fallback_pool, enforce_cap)
        if chosen:
            frontpage.append(chosen)

    remainder = [x for x in processed_deals if x.get("asin") not in picked_asins]
    final_deals = frontpage + remainder
    return final_deals[:max_items]


def extract_asin(deal_or_url: Union[str, Deal]) -> Optional[str]:
    """Extract clean 10-char uppercase Amazon ASIN."""
    if isinstance(deal_or_url, Deal):
        if deal_or_url.id and deal_or_url.id.startswith("amz-"):
            clean = deal_or_url.id.replace("amz-", "").strip().upper()
            if len(clean) == 10:
                return clean
        if getattr(deal_or_url, "canonical_product_id", None) and deal_or_url.canonical_product_id.startswith("amazon:"):
            clean = deal_or_url.canonical_product_id.replace("amazon:", "").strip().upper()
            if len(clean) == 10:
                return clean
        raw_url = deal_or_url.url or ""
    else:
        raw_url = str(deal_or_url or "")

    m = AMAZON_ASIN_REGEX.search(raw_url)
    if m:
        return m.group(1).upper()
    m2 = re.search(r"\b([A-Z0-9]{10})\b", raw_url)
    if m2 and re.match(r"^[A-Z0-9]{10}$", m2.group(1)):
        return m2.group(1).upper()
    return None


def strip_title_prefixes(title: str) -> str:
    """Strip leading brackets [ICICI CC], (Offer), emojis, and promo prefixes."""
    if not title:
        return ""
    t = title.strip()
    while True:
        m = re.match(r"^(?:\[[^\]]*\]|\([^\)]*\)|\{[^\}]*\}|【[^】]*】)\s*", t)
        if m:
            t = t[m.end():].strip()
        else:
            break
    # Strip leading emoji or non-alphanumeric punctuation (except opening brackets)
    t = re.sub(r"^[^\w\[\(\{]+", "", t).strip()
    # Strip prefixes like "Deal:", "Loot:", "Hot Deal -", etc.
    t = re.sub(r"^(?:deal|loot|hot\s+deal|steal\s+deal|special\s+deal|offer)\s*[:\-]\s*", "", t, flags=re.IGNORECASE).strip()
    return t


def detect_brand(title: str) -> Optional[str]:
    """
    Extract brand name from product title.
    Focuses strictly on the first 1-2 words of the product title
    (after stripping bank tags like [ICICI CC], coupon brackets, and prefixes)
    rather than scanning the entire title string, preventing false positive matches
    from feature descriptions (e.g. 'Google Assistant' in Philips bulbs, or 'HP Out' in LG monitors).
    """
    if not title:
        return None
    clean = strip_title_prefixes(title)
    if not clean:
        return None

    raw_words = clean.split()
    words = []
    for w in raw_words:
        cw = w.strip(" ,-:()[]{}\"'`")
        if cw:
            words.append(cw)
    if not words:
        return None

    stop_words = {
        "the", "new", "all", "deal", "loot", "best", "pack", "set", "combo",
        "item", "unit", "buy", "save", "upto", "flat", "special", "super", "mega",
    }
    acronym_brands = {
        "lg": "LG",
        "hp": "HP",
        "jbl": "JBL",
        "ifb": "IFB",
        "wd": "WD",
        "dji": "DJI",
        "boat": "boAt",
        "u.s. polo": "U.S. Polo",
        "us polo": "U.S. Polo",
    }

    start_idx = 1 if words[0].lower() in ("new", "all-new", "latest", "trending", "original", "genuine") and len(words) > 1 else 0
    lead_words = words[start_idx : start_idx + 3]
    lead_str = " ".join(lead_words).lower()
    first_w = lead_words[0].lower().rstrip(".") if lead_words else ""

    all_brands = sorted(list(set(TIER_1_BRANDS + TIER_2_BRANDS)), key=len, reverse=True)
    for b in all_brands:
        if b == "apple" and re.search(r"\b(green\s+apple|apple\s+cider|apple\s+juice|apple\s+flavo?ur)\b", lead_str):
            continue
        if " " in b or "-" in b or "." in b:
            if re.search(r"^\b" + re.escape(b) + r"\b", lead_str):
                return acronym_brands.get(b, b.title())
        else:
            if first_w == b:
                return acronym_brands.get(b, b.title())
            if len(lead_words) > 1 and lead_words[1].lower().rstrip(".") == b and first_w in stop_words:
                return acronym_brands.get(b, b.title())

    # Fallback: first word of title if alphabetic and not a generic stop word
    if len(first_w) >= 3 and first_w.isalpha() and first_w not in stop_words:
        return first_w.title()
    return None


def extract_deal_price(caption: str, db_price: Optional[int] = None) -> Optional[int]:
    """Robustly extract deal price from DB column or various caption formats."""
    if db_price and db_price > 0:
        return db_price
    if not caption:
        return None
    for pat in [
        r"Effective\s+Price:\s*₹?([\d,]+)",
        r"Deal\s+Price:\s*</b>?\s*₹?([\d,]+)",
        r"💰\s*(?:<b>)?(?:Deal\s+Price:\s*)?₹?([\d,]+)",
        r"<b>₹([\d,]+)</b>",
        r"(?:Price|List\s+Price):\s*₹?([\d,]+)",
        r"₹([\d,]+)",
    ]:
        m = re.search(pat, caption, re.I)
        if m:
            val = parse_rupees(m.group(1))
            if val and val > 0:
                return val
    return None


def extract_mrp(caption: str) -> Optional[int]:
    """Robustly extract MRP from various caption formats."""
    if not caption:
        return None
    for pat in [
        r"MRP[:\s]*</b>?\s*<(?:s|del)>₹?([\d,]+)</(?:s|del)>",
        r"<(?:s|del)>\s*MRP[:\s]*₹?([\d,]+)</(?:s|del)>",
        r"<(?:s|del)>₹?([\d,]+)</(?:s|del)>",
        r"MRP[:\s]*₹?([\d,]+)",
    ]:
        m = re.search(pat, caption, re.I)
        if m:
            val = parse_rupees(m.group(1))
            if val and val > 0:
                return val
    return None


def extract_discount_pct(caption: str, price: Optional[int], mrp: Optional[int]) -> Optional[int]:
    """Robustly extract discount percent from caption or calculate from price/MRP."""
    if caption:
        m = re.search(r"(\d{1,2})%\s*OFF", caption, re.I)
        if m:
            return int(m.group(1))
    if mrp and price and mrp > price > 0:
        return int(round((mrp - price) / mrp * 100))
    return None


def extract_bank_offer(text: str) -> Optional[str]:
    """Extract clean bank offer descriptions from title, caption, or deal text."""
    if not text:
        return None
    # Check for bracketed bank tags e.g. [ICICI CC], [AXIS/ICICI CC EMI], [HDFC Bank]
    m_bracket = re.search(r"\[([^\]]*(?:ICICI|HDFC|SBI|AXIS|KOTAK|BOB|ONE\s*CARD|FEDERAL|BANK|CC|DC|EMI)[^\]]*)\]", text, re.I)
    if m_bracket:
        raw_tag = m_bracket.group(1).strip()
        return f"Instant Bank Discount with {raw_tag}"
    m_offer = re.search(r"\b(?:Bank offer|Instant Discount|Bank Discount):\s*([^\n<]+)", text, re.I)
    if m_offer:
        return m_offer.group(1).strip()
    m_named = re.search(r"\b((?:ICICI|HDFC|SBI|AXIS|Kotak|BOB|OneCard)\s+(?:Credit|Debit|CC|Cards?|Bank)\b[^\n<,.]*)", text, re.I)
    if m_named:
        return f"Instant Discount with {m_named.group(1).strip()}"
    return None


def extract_coupon_info(text: str) -> Tuple[Optional[int], Optional[str], Optional[str]]:
    """Extract coupon discount amount, coupon text, and promo code from text/caption."""
    if not text:
        return None, None, None
    coupon_disc = None
    coupon_text = None
    promo_code = None

    # On-page coupon amount
    m_disc = re.search(r"(?:Apply|Clip|Use|Includes)\s+₹?([\d,]+)\s+(?:on-page\s+)?coupon", text, re.I)
    if not m_disc:
        m_disc = re.search(r"(?:extra|flat|save)\s+₹?([\d,]+)\s+off\s+coupon", text, re.I)
    if m_disc:
        coupon_disc = parse_rupees(m_disc.group(1))
        if coupon_disc:
            coupon_text = f"Apply ₹{coupon_disc:,} on-page coupon"

    # Promo code
    m_code = re.search(r"<code>([A-Za-z0-9_-]+)</code>", text)
    if not m_code:
        m_code = re.search(r"(?:Promo Code|Coupon Code|Use Code)\s*:\s*<b>?([A-Za-z0-9_-]+)</b>?", text, re.I)
    if m_code:
        promo_code = m_code.group(1).strip()

    return coupon_disc, coupon_text, promo_code


def map_ui_category(deal_category: str, title: str) -> str:
    """Map internal classification category to consumer-facing BharatBazaro category pill."""
    t = (title or "").lower()
    c = (deal_category or "").lower()

    # Check high-precision title signals first so mislabelled upstream categories get corrected
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("laptop", "laptops", "macbook", "desktop", "monitor", "monitors", "keyboard", "mouse", "ssd", "ram", "hard drive", "processor", "gpu", "graphics card", "gt610", "rtx", "gtx", "printer", "chromebook", "nvme", "gaming pc", "mini pc")):
        return "Laptops & Computing"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("headphone", "headphones", "earphone", "earphones", "earbud", "earbuds", "airdopes", "speaker", "speakers", "soundbar", "tws", "neckband", "bluetooth speaker", "mic", "microphone")):
        return "Audio & Headphones"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("smartphone", "smartphones", "iphone", "galaxy", "power bank", "oneplus", "redmi", "realme", "iqoo", "poco", "motorola", "tempered glass", "phone case", "mobile charger")):
        return "Mobiles & Accessories"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("shampoo", "conditioner", "cream", "serum", "perfume", "soap", "tea", "coffee", "biscuit", "almond", "oil", "chocolate", "snack", "diaper", "face wash", "sunscreen", "lotion", "moisturizer", "cleanser", "ghee", "atta", "compact powder", "lipstick", "kajal", "eyeliner", "foundation", "deodorant", "body wash", "shower gel", "detergent", "dishwash", "protein", "honey", "oats", "masala")):
        return "Personal Care & Grocery"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("shirt", "t-shirt", "tshirt", "shoe", "shoes", "sneaker", "sneakers", "slipper", "slippers", "flip flop", "sandal", "sandals", "loafer", "oxford", "jeans", "saree", "kurta", "jacket", "wallet", "backpack", "watch", "watches", "sling bag", "toiletry bag", "handbag", "dress", "briefs", "boxer", "sunglass", "sunglasses", "luggage", "suitcase", "trolley", "duffle")):
        return "Fashion & Footwear"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("cooker", "fryer", "air fryer", "pan", "cookware", "dinner set", "tawa", "kadhai", "cutting board", "chopping board", "oil dispenser", "bottle", "flask", "shaker", "purifier", "vacuum", "mixer", "grinder", "kitchen", "kettle", "bedsheet", "curtain", "furniture", "sofa", "bed", "mattress", "pillow", "chair", "table", "shelf", "rack", "drying stand", "appliance", "blender", "iron", "toaster", "lunch box", "geyser", "water heater", "induction", "chimney", "exhaust fan", "ceiling fan", "led lamp", "bulb", "fairy light", "string light", "plant pot", "planter", "yoga mat", "dumbbell", "mop", "storage", "organizer", "towel", "blanket", "pichkari", "scooter", "bicycle", "mountain bike")):
        return "Home & Kitchen"
    if any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("tv", "television", "qled", "camera", "dash cam", "drone", "trimmer", "smartwatch", "smart watch", "gadget", "router", "webcam", "projector", "rfid")):
        return "Electronics & Audio"

    # Fall back to upstream category tag
    if c in ("mobiles", "mobile", "smartphones", "smartphone") or any(re.search(r"\b" + re.escape(w) + r"\b", t) for w in ("phone", "phones", "mobile", "mobiles", "charger", "chargers", "cable", "cables")):
        return "Mobiles & Accessories"
    if c in ("audio", "headphones"):
        return "Audio & Headphones"
    if c in ("computers", "laptops", "laptop"):
        return "Laptops & Computing"
    if c in ("home", "kitchen", "appliances"):
        return "Home & Kitchen"
    if c == "fashion":
        return "Fashion & Footwear"
    if c in ("beauty", "grocery"):
        return "Personal Care & Grocery"
    if c == "electronics":
        return "Electronics & Audio"
    return "Home & Kitchen"


def parse_posted_epoch(posted_at: Union[str, int, float, None]) -> int:
    """Safely convert SQLite datetime string or epoch timestamp to epoch seconds."""
    if not posted_at:
        return int(time.time())
    if isinstance(posted_at, (int, float)):
        return int(posted_at)
    val = str(posted_at).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            dt = datetime.strptime(val, fmt)
            return int(dt.replace(tzinfo=timezone.utc).timestamp())
        except Exception:
            pass
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return int(dt.timestamp())
    except Exception:
        pass
    return int(time.time())


def deal_to_web_json(
    deal: Deal,
    score: int = 70,
    price_sightings: Optional[Dict[str, Any]] = None,
    partner_tag: str = "dammaiprasad-21",
    posted_to_telegram: bool = True,
    expired: bool = False,
    price_spiked: bool = False,
    posted_epoch: Optional[int] = None,
    last_verified_epoch: Optional[int] = None,
    price_verified_epoch: Optional[int] = None,
    img_cache: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Transform an internal Deal object into the standard BharatBazaro live_deals.json item."""
    asin = extract_asin(deal)
    if not asin:
        asin = "B0UNKNOWN0"

    now_epoch = int(time.time())
    post_time = posted_epoch or now_epoch
    verified_time = last_verified_epoch or post_time
    age_hours = round(max(0.0, (now_epoch - verified_time) / 3600.0), 1)
    decay = max(0.0, (age_hours - 2.0) * 2.5)
    trending_score = round(max(10.0, float(score or 70) - decay), 1)
    is_new = bool(age_hours <= 2.0)
    is_fresh = bool(age_hours <= 24.0)

    # Use verified timestamp for updated_at display
    verif_dt = datetime.fromtimestamp(verified_time, tz=timezone(timedelta(hours=5, minutes=30)))
    updated_at_ist = verif_dt.strftime("%Y-%m-%d %H:%M IST")
    updated_at_epoch = verified_time

    mrp = parse_rupees(deal.original_price)
    list_p = parse_rupees(deal.current_price)
    eff_p = getattr(deal, "effective_price", None) or list_p or 0
    if list_p and not eff_p:
        eff_p = list_p

    coupon_disc = getattr(deal, "coupon_discount", None)
    coupon_text = getattr(deal, "coupon_text", None)
    promo_code = getattr(deal, "promo_code", None) or deal.coupon_code
    bank_offer = deal.bank_offer or extract_bank_offer(deal.title or "")

    # Coupon extraction fallback
    if not coupon_disc:
        extracted_disc, extracted_txt, extracted_promo = extract_coupon_info(deal.title or "")
        if extracted_disc:
            coupon_disc = extracted_disc
            coupon_text = extracted_txt
            if not eff_p or eff_p == list_p:
                eff_p = max(1, (list_p or 0) - coupon_disc)
        if not promo_code and extracted_promo:
            promo_code = extracted_promo

    if coupon_disc and not coupon_text:
        coupon_text = f"Apply ₹{coupon_disc:,} on-page coupon"

    disc_pct = deal.discount_percent
    eff_disc_pct = getattr(deal, "effective_discount_pct", None) or disc_pct
    if mrp and eff_p and mrp > eff_p > 0 and not eff_disc_pct:
        eff_disc_pct = int(round((mrp - eff_p) / mrp * 100))

    brand = detect_brand(deal.title or "")
    b_tier_int = get_brand_tier(deal.title or "")
    tier_map = {1: "tier1", 2: "tier2", 3: "tier3"}
    brand_tier = tier_map.get(b_tier_int, "unbranded")

    # Sanity cap for discount percentage to eliminate fake-MRP unbranded outliers (Requirement 5)
    if price_verified_epoch:
        pass  # discount and MRP were read on the Amazon page: never replace them with estimates
    elif brand_tier == "unbranded" and (eff_disc_pct or 0) > 85:
        eff_disc_pct = 85
        if mrp and eff_p:
            mrp = int(round(eff_p / (1 - 0.85)))
    elif (eff_disc_pct or 0) > 89:
        eff_disc_pct = 89
        if mrp and eff_p:
            mrp = int(round(eff_p / (1 - 0.89)))

    if not price_verified_epoch and disc_pct and disc_pct > 89 and brand_tier == "unbranded":
        disc_pct = 85

    savings_inr = (mrp - eff_p) if (mrp and eff_p and mrp > eff_p) else 0

    ui_category = map_ui_category(getattr(deal, "category", "") or "", deal.title or "")

    # Historical price context from price_sightings
    h_min, h_avg, h_max = None, None, None
    if price_sightings:
        h_min = price_sightings.get("min_price")
        h_avg = int(round(price_sightings.get("avg_price", 0))) or None
        h_max = price_sightings.get("max_price")

    price_ctx = getattr(deal, "price_context", None) or "normal"
    if not price_ctx or price_ctx == "normal":
        if h_min and eff_p <= h_min:
            price_ctx = "all_time_low"
        elif h_avg and eff_p <= int(h_avg * 0.85):
            price_ctx = "real_drop"
        elif (eff_disc_pct or 0) >= 60 and brand_tier in ("tier1", "tier2"):
            price_ctx = "all_time_low"
        elif (eff_disc_pct or 0) >= 50 and brand_tier == "tier1":
            price_ctx = "real_drop"

    buy_conf = getattr(deal, "buy_confidence", None)
    if not buy_conf:
        buy_conf = compute_buy_confidence(deal, score=score)

    # Calibrated is_loot (Requirement 5):
    # Only genuine screamers (~15-25% of live deals):
    # - Tier-1 brands with >= 55% discount and >= ₹1,200 savings (score >= 82)
    # - Tier-2 brands with >= 65% discount and >= ₹2,000 savings (score >= 82)
    # - Deals with score >= 84 and massive savings >= ₹4,000
    # - Elite deals with score >= 88, discount >= 50%, and savings >= ₹2,000
    is_loot = bool(
        (brand_tier == "tier1" and (eff_disc_pct or 0) >= 55 and savings_inr >= 1200 and score >= 82)
        or (brand_tier == "tier2" and (eff_disc_pct or 0) >= 65 and savings_inr >= 2000 and score >= 82)
        or (score >= 84 and savings_inr >= 4000)
        or (score >= 88 and (eff_disc_pct or 0) >= 50 and savings_inr >= 2000)
        or (getattr(deal, "is_loot", False) and score >= 82 and (eff_disc_pct or 0) >= 40)
    )

    # High-converting Price Drop check:
    is_diwali_steal = bool(
        savings_inr >= 1000
        or (eff_p >= 2500 and (eff_disc_pct or 0) >= 25)
        or ((getattr(deal, "review_count", None) or 0) >= 1000 and (eff_disc_pct or 0) >= 30)
        or is_loot
    )

    # Cookie-Magnet / Daily Essential Steal Identification (Requirement 1 & 3)
    t_lower = (deal.title or "").lower()
    is_vp = any(vp in t_lower for vp in (
        "1l", "1 l", "1 litre", "1000ml", "2l", "2 l", "2 litre", "5kg", "5 kg",
        "pack of 2", "pack of 3", "pack of 4", "pack of 6", "pack of 8", "pack of 10",
        "combo pack", "value pack", "refill pack", "mega pack"
    ))
    fmcg_brands = (
        "dove", "nivea", "pears", "cetaphil", "minimalist", "derma co", "plum", "l'oreal", "loreal",
        "garnier", "chemist at play", "tresemme", "vaseline", "lakme", "beardo", "colgate", "dettol",
        "savlon", "listerine", "whisper", "surf excel", "ariel", "vim", "comfort", "harpic", "lizol",
        "presto", "cadbury", "ferrero", "happilo", "tata sampann", "nescafe", "davidoff"
    )
    is_fmcg = any(b in t_lower for b in fmcg_brands) or ui_category == "Personal Care & Grocery"
    is_cookie_magnet = bool(
        getattr(deal, "is_cookie_magnet", False)
        or (is_fmcg and eff_p and eff_p <= 499 and (eff_disc_pct or 0) >= 30)
        or (is_vp and eff_p and eff_p <= 499 and (eff_disc_pct or 0) >= 35)
    )

    extra_offers = list(getattr(deal, "extra_offers", []) or [])

    # Build Step-by-Step "How to Claim" Checklist (Requirement 3)
    claim_steps = []
    claim_steps.append("🛒 Click 'Grab Deal' to open the official Amazon India product page.")
    if coupon_disc or coupon_text:
        c_label = coupon_text or f"Apply ₹{coupon_disc:,} coupon"
        claim_steps.append(f"☑️ Look below the price on Amazon and check the '{c_label}' box.")
    if promo_code:
        claim_steps.append(f"📋 At checkout, paste promo code '{promo_code}' in the Gift Cards & Promo Codes box.")
    if bank_offer:
        claim_steps.append(f"💳 Select eligible card/payment for instant bank discount: {bank_offer}.")
    for off in extra_offers:
        if "Subscribe & Save" in off or "S&S" in off:
            claim_steps.append("🔄 For recurring items, select 'Subscribe & Save' to unlock an extra 5%–10% off.")
        elif "Cashback" in off or "UPI" in off:
            claim_steps.append(f"💸 Pay via Amazon Pay UPI to receive your cashback: {off}.")
        elif "Buy" in off:
            claim_steps.append(f"📦 Add qualifying combo items to your cart: {off}.")
    claim_steps.append("🎉 Complete checkout on Amazon (the price shown on Amazon at time of purchase applies).")

    from dealbot.amazon_link_guard import build_amazon_search_url, is_valid_asin
    clean_aff_url = f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1&ascsubtag=bb-grid"
    cached_entry = (img_cache or {}).get(asin, {}) if isinstance(img_cache, dict) else {}

    image_url = deal.image_url
    if not image_url or "/images/P/" in image_url:
        if cached_entry.get("image_url") and "/images/P/" not in cached_entry["image_url"]:
            image_url = cached_entry["image_url"]
        else:
            image_url = image_url or ""

    resolved_title = deal.title or ""
    if is_placeholder_deal_title(resolved_title):
        if cached_entry.get("title") and not is_placeholder_deal_title(cached_entry["title"]):
            resolved_title = cached_entry["title"]

    # Re-detect brand and category if title was recovered from cache
    if resolved_title and not is_placeholder_deal_title(resolved_title):
        brand = detect_brand(resolved_title) or brand
        ui_category = map_ui_category(getattr(deal, "category", "") or cached_entry.get("category") or "", resolved_title)

    # Verify MRP & strip synthetic 1.5x (33% OFF)
    mrp_verified = False
    if price_verified_epoch and mrp and eff_p and mrp > eff_p:
        mrp_verified = True
        disc_pct = int(round((mrp - (list_p or eff_p)) / mrp * 100))
        eff_disc_pct = int(round((mrp - eff_p) / mrp * 100))
    elif not price_verified_epoch and mrp and eff_p and mrp > eff_p and not is_synthetic_mrp(eff_p, mrp, eff_disc_pct or disc_pct or 0):
        mrp_verified = True
    elif not price_verified_epoch and cached_entry.get("mrp_verified") and cached_entry.get("mrp") and int(cached_entry["mrp"]) > eff_p:
        mrp = int(cached_entry["mrp"])
        mrp_verified = True
        disc_pct = int(round(((mrp - (list_p or eff_p)) / mrp) * 100))
        eff_disc_pct = int(round(((mrp - eff_p) / mrp) * 100))
        savings_inr = max(0, mrp - eff_p)
    else:
        mrp = 0
        disc_pct = 0
        eff_disc_pct = 0
        savings_inr = 0
        mrp_verified = False

    # Verify Rating & strip synthetic 4.2 (1500)
    raw_rating = getattr(deal, "rating", None)
    raw_reviews = getattr(deal, "review_count", None)
    rating_val = None
    reviews_val = None
    rating_verified = False
    if not is_synthetic_rating(raw_rating, raw_reviews):
        rating_val = float(raw_rating)
        reviews_val = int(raw_reviews)
        rating_verified = True
    elif cached_entry.get("rating_verified") and not is_synthetic_rating(cached_entry.get("rating"), cached_entry.get("review_count")):
        rating_val = float(cached_entry["rating"])
        reviews_val = int(cached_entry["review_count"])
        rating_verified = True

    deal_url_str = str(getattr(deal, "url", "") or "")
    is_search_fallback = (
        getattr(deal, "link_status", None) == "fallback_search"
        or "amazon.in/s?" in deal_url_str.lower()
        or not is_valid_asin(asin)
    )
    if is_search_fallback:
        clean_aff_url = build_amazon_search_url(resolved_title, tag=partner_tag, subtag="bb-grid")
        link_status = "fallback_search"
        asin_verified = False
    else:
        clean_aff_url = f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1&ascsubtag=bb-grid"
        link_status = getattr(deal, "link_status", None) or "unverified"
        asin_verified = getattr(deal, "asin_verified", None)

    return {
        "id": f"amazon:{asin}",
        "asin": asin,
        "title": html.unescape(resolved_title).strip(),
        "brand": brand,
        "brand_tier": brand_tier,
        "category": ui_category,
        "image_url": image_url,
        "affiliate_url": clean_aff_url,
        "link_status": link_status,
        "asin_verified": asin_verified,
        "mrp": mrp,
        "mrp_verified": mrp_verified,
        "list_price": list_p,
        "effective_price": eff_p,
        "coupon_discount": coupon_disc,
        "coupon_text": coupon_text,
        "promo_code": promo_code,
        "bank_offer": bank_offer,
        "discount_pct": disc_pct,
        "effective_discount_pct": eff_disc_pct,
        "savings_inr": savings_inr,
        "rating": rating_val,
        "review_count": reviews_val,
        "rating_verified": rating_verified,
        "score": score,
        "buy_confidence": buy_conf,
        "price_context": price_ctx,
        "historical_min": h_min,
        "historical_avg": h_avg,
        "historical_max": h_max,
        "is_loot": is_loot,
        "is_price_drop": getattr(deal, "is_price_drop", False) or is_diwali_steal,
        "is_diwali_steal": False,
        "is_cookie_magnet": is_cookie_magnet,
        "is_daily_essential": is_fmcg,
        "is_further_drop": getattr(deal, "is_further_price_drop", False),
        "source_count": getattr(deal, "source_count", 1),
        "extra_offers": extra_offers,
        "claim_steps": claim_steps,
        "expired": expired,
        "price_spiked": price_spiked,
        "posted_to_telegram": posted_to_telegram,
        "posted_at_epoch": post_time,
        # When this price was read on Amazon; 0 = never. The only time that allows showing the price.
        "price_verified_at_epoch": int(price_verified_epoch or 0),
        "last_verified_at_epoch": verified_time,
        "last_verified_at_ist": updated_at_ist,
        "age_hours": age_hours,
        "trending_score": trending_score,
        "is_new": is_new,
        "is_fresh": is_fresh,
        "updated_at": updated_at_epoch,
        "updated_at_epoch": updated_at_epoch,
        "updated_at_ist": updated_at_ist,
    }


def sync_price_sightings_cache(conn: sqlite3.Connection) -> None:
    """Backfill price_sightings table from price_seen and posted_deals if empty or sparse."""
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM price_sightings")
        count = cur.fetchone()[0]
        if count == 0:
            # Aggregation from price_seen (schema uses product_id, not deal_id)
            cur.execute("""
                INSERT OR IGNORE INTO price_sightings (canonical_id, min_price, max_price, avg_price, last_price, sighting_count, first_seen_at, last_seen_at)
                SELECT 
                    CASE 
                        WHEN product_id LIKE 'amz-%' THEN 'amazon:' || SUBSTR(product_id, 5)
                        ELSE product_id 
                    END as canonical_id,
                    MIN(price) as min_price,
                    MAX(price) as max_price,
                    AVG(price) as avg_price,
                    price as last_price,
                    COUNT(*) as sighting_count,
                    MIN(seen_at) as first_seen_at,
                    MAX(seen_at) as last_seen_at
                FROM price_seen
                WHERE price IS NOT NULL AND price > 0 AND product_id IS NOT NULL
                GROUP BY canonical_id
            """)
            # Also insert from posted_deals for any missing
            cur.execute("""
                INSERT OR IGNORE INTO price_sightings (canonical_id, min_price, max_price, avg_price, last_price, sighting_count, first_seen_at, last_seen_at)
                SELECT 
                    COALESCE(canonical_product_id, 'amazon:' || SUBSTR(deal_id, 5)) as canonical_id,
                    price as min_price,
                    price as max_price,
                    price as avg_price,
                    price as last_price,
                    1 as sighting_count,
                    posted_at as first_seen_at,
                    posted_at as last_seen_at
                FROM posted_deals
                WHERE price IS NOT NULL
                  AND canonical_id IS NOT NULL
                GROUP BY canonical_id
            """)
            conn.commit()
    except Exception as e:
        logger.debug(f"sync_price_sightings_cache error: {e}")



def export_ai_briefing(
    deals: List[Dict[str, Any]],
    stats: Dict[str, Any],
    output_dir: Path
) -> Dict[str, Any]:
    """Generate hourly AI market briefing at data/ai_briefing.json for BazarAI."""
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))

    # Prices and savings only when they were confirmed on Amazon in the last 24 h
    confirmed = [d for d in deals if price_is_fresh(d)]

    def _shown_price(d: Dict[str, Any]) -> Optional[int]:
        return (d.get("effective_price") or d.get("list_price")) if price_is_fresh(d) else None

    # 1. Top loot summary (top 5 loots)
    loots = [d for d in deals if d.get("is_loot")]
    top_loots = loots[:5] if loots else deals[:5]
    top_loot_summary = [
        {
            "asin": d.get("asin"),
            "title": d.get("title"),
            "effective_price": _shown_price(d),
            "price_verified_at_epoch": d.get("price_verified_at_epoch") or 0,
            "mrp": d.get("mrp"),
            "discount_pct": d.get("effective_discount_pct") or d.get("discount_pct"),
            "savings_inr": d.get("savings_inr"),
            "brand": d.get("brand"),
            "category": d.get("category"),
            "affiliate_url": d.get("affiliate_url"),
            "deal_url": f"https://bharatbazaro.com/deal/{d.get('asin')}.html",
            "coupon_text": d.get("coupon_text"),
        }
        for d in top_loots
    ]

    # 2. Best coupon deal
    coupon_deals = [
        d for d in deals
        if (d.get("coupon_discount") and d.get("coupon_discount") > 0)
        or d.get("coupon_text")
        or d.get("promo_code")
    ]
    best_coupon = coupon_deals[0] if coupon_deals else None

    # 3. Best deal under ₹299
    under_299_deals = [d for d in confirmed if (d.get("effective_price") or d.get("list_price") or 999999) <= 299]
    best_under_299 = under_299_deals[0] if under_299_deals else None

    # 4. Best Tier 1 brand deal
    tier1_deals = [d for d in deals if d.get("brand_tier") == "tier1"]
    best_tier1 = tier1_deals[0] if tier1_deals else None

    # 5. Category highlights
    category_highlights = {}
    categories = ["mobiles", "electronics", "home", "fashion", "grocery"]
    for cat in categories:
        for d in deals:
            d_cat = (d.get("category") or "").lower()
            if cat in d_cat or (cat == "electronics" and ("audio" in d_cat or "laptop" in d_cat)):
                category_highlights[cat] = {
                    "asin": d.get("asin"),
                    "title": d.get("title"),
                    "effective_price": _shown_price(d),
                    "price_verified_at_epoch": d.get("price_verified_at_epoch") or 0,
                    "discount_pct": d.get("effective_discount_pct") or d.get("discount_pct"),
                    "deal_url": f"https://bharatbazaro.com/deal/{d.get('asin')}.html",
                }
                break

    briefing = {
        "generated_at_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "generated_at_epoch": int(time.time()),
        "top_loot_summary": top_loot_summary,
        "best_coupon_deal": best_coupon,
        "best_under_299": best_under_299,
        "best_tier1_deal": best_tier1,
        "category_highlights": category_highlights,
        "market_stats": {
            "total_deals": stats.get("total_live_deals", len(deals)),
            "loot_count": stats.get("loot_count", 0),
            "max_discount_pct": stats.get("max_discount_pct", 0),
            "total_savings_inr": stats.get("total_savings_available", 0),
        }
    }

    briefing_path = output_dir / "ai_briefing.json"
    with open(briefing_path, "w", encoding="utf-8") as f:
        json.dump(briefing, f, indent=2, ensure_ascii=False)
    logger.info(f"Exported AI market briefing to {briefing_path}")
    return briefing


def export_web_feed(
    store: Optional[Any] = None,
    current_cycle_deals: Optional[List[Deal]] = None,
    output_dir: Optional[Union[str, Path]] = None,
    max_items: int = 250,
) -> Dict[str, Any]:
    """Export current live verified deals to live_deals.json and stats.json."""
    root_dir = Path(__file__).resolve().parent.parent

    if output_dir is None:
        output_dir = root_dir / "data"
    else:
        output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # ==============================================================================
    # 0. Feature-Flagged Remote Feed Ingestion (USE_REMOTE_FEED=true)
    # ==============================================================================
    if os.getenv("USE_REMOTE_FEED", "false").lower() == "true":
        logger.info("USE_REMOTE_FEED is active. Attempting to ingest canonical deals_feed.json...")
        remote_data = fetch_remote_dealdash_feed()
        if remote_data:
            try:
                processed_deals = process_remote_deals_feed(remote_data, max_items=max_items, root_dir=root_dir)
                if processed_deals:
                    final_deals = finalize_price_claims(processed_deals, load_ledger()["series"])

                    # Write data/live_deals.json
                    live_deals_path = output_dir / "live_deals.json"
                    with open(live_deals_path, "w", encoding="utf-8") as f:
                        json.dump(final_deals, f, indent=2, ensure_ascii=False)
                    logger.info("Exported %d canonical remote deals to %s (sorted by epc_score)", len(final_deals), live_deals_path)

                    # Compute statistics
                    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
                    tg_url = resolve_telegram_url()
                    fresh_deals = [d for d in final_deals if d.get("is_fresh", True)]
                    older_deals = [d for d in final_deals if not d.get("is_fresh", True)]
                    stats = {
                        "last_updated_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
                        "last_updated_epoch": int(time.time()),
                        "total_live_deals": len(fresh_deals),
                        "total_all_deals": len(final_deals),
                        "fresh_deals_count": len(fresh_deals),
                        "older_deals_count": len(older_deals),
                        "loot_count": sum(1 for d in fresh_deals if d.get("is_loot")),
                        "coupon_deals_count": sum(1 for d in fresh_deals if (d.get("coupon_discount") or d.get("coupon_text") or d.get("promo_code") or d.get("bank_offer"))),
                        "all_time_lows_count": sum(1 for d in fresh_deals if (d.get("price_context") == "all_time_low" or d.get("is_further_drop"))),
                        "max_discount_pct": max((d.get("effective_discount_pct") or d.get("discount_pct") or 0 for d in fresh_deals), default=0),
                        "total_savings_available": sum(d.get("savings_inr") or 0 for d in fresh_deals),
                        "telegram_url": tg_url,
                    }

                    stats_path = output_dir / "stats.json"
                    with open(stats_path, "w", encoding="utf-8") as f:
                        json.dump(stats, f, indent=2, ensure_ascii=False)
                    logger.info("Exported stats to %s", stats_path)

                    # Export hourly AI market briefing for BazarAI prioritizing highest-EPC deals
                    try:
                        export_ai_briefing(final_deals, stats, output_dir=output_dir)
                    except Exception as e:
                        logger.error(f"Error exporting AI briefing: {e}", exc_info=True)

                    # SSG Pre-rendering of index.html and all standalone category landing pages
                    try:
                        ensure_og_banner(root_dir)
                        resolved_campaigns = _resolve_campaigns_for_ssg(root_dir, output_dir)
                        pre_render_all_pages(final_deals, stats, root_dir=root_dir, campaigns=resolved_campaigns)
                    except Exception as e:
                        logger.error(f"Error pre-rendering SSG HTML pages: {e}", exc_info=True)

                    return {"deals_count": len(final_deals), "stats": stats, "source": "remote_feed"}
            except Exception as e:
                logger.warning("Error processing remote deals feed (%s). Falling back to existing ingestion logic.", e)
        else:
            logger.warning("Remote feed fetch returned no data. Falling back to existing Telegram/SQLite ingestion logic.")

    if store is None:
        try:
            from dealbot.publisher import StateStore
            from dealbot.session import database_path
            db_p = database_path()
            if not db_p.exists():
                alt_p = root_dir / "data" / "deals.db"
                if alt_p.exists():
                    db_p = alt_p
                else:
                    alt_p2 = root_dir / "data" / "state.sqlite3"
                    if alt_p2.exists():
                        db_p = alt_p2
            store = StateStore(str(db_p))
        except Exception as e:
            logger.warning(f"Failed to initialize StateStore in export_web_feed fallback: {e}")
            store = None

    try:
        sync_telegram_deals_from_dealdash(root_dir)
    except Exception as e:
        logger.warning(f"sync_telegram_deals_from_dealdash error: {e}")

    partner_tag = (
        os.getenv("AMAZON_TAG")
        or os.getenv("AMAZON_AFFILIATE_TAG")
        or os.getenv("AMAZON_PARTNER_TAG")
        or "dammaiprasad-21"
    ).strip()

    # Backfill and load price sightings for historical stats lookup
    sightings: Dict[str, Dict[str, Any]] = {}
    if store is not None:
        with store._connect() as conn:
            sync_price_sightings_cache(conn)
            conn.row_factory = sqlite3.Row
            try:
                cur = conn.execute("SELECT canonical_id, min_price, max_price, avg_price FROM price_sightings")
                for row in cur.fetchall():
                    sightings[row["canonical_id"]] = dict(row)
            except sqlite3.OperationalError:
                pass

    deals_by_asin: Dict[str, Dict[str, Any]] = {}

    # Load unified verified metadata (image_cache.json + deals.json) for robust title/image/MRP/rating enrichment
    img_cache: Dict[str, Dict[str, Any]] = load_unified_verified_metadata(root_dir)

    # 1. Ingest deals from SQLite posted_deals (active, within last 48 hours)
    with store._connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(
            """
            SELECT deal_id, retailer, chat_id, message_id, caption, status, posted_at, last_verified_at, price_verified_at, verified_mrp,
                   category, discount, agent_score, agent_reason, canonical_product_id, price, rating, review_count
            FROM posted_deals
            WHERE status = 'active'
              AND (posted_at >= datetime('now', '-72 hours') OR last_verified_at >= datetime('now', '-72 hours') OR posted_at IS NOT NULL)
            ORDER BY COALESCE(last_verified_at, posted_at) DESC
            LIMIT ?
            """,
            (max_items * 2,),
        )
        for row in cur.fetchall():
            d_dict = dict(row)
            deal_id = d_dict["deal_id"]
            canon_id = d_dict.get("canonical_product_id") or ""
            asin = None
            if deal_id.startswith("amz-"):
                asin = deal_id.replace("amz-", "").strip().upper()
            elif canon_id.startswith("amazon:"):
                asin = canon_id.replace("amazon:", "").strip().upper()

            if not asin or len(asin) != 10 or asin in BLOCKED_ASINS:
                continue

            caption = d_dict.get("caption") or ""
            title = ""
            for line in caption.split("\n"):
                m = re.match(r"^<b>([^<]+)</b>$", line.strip())
                if m and "deal" not in m.group(1).lower() and "loot" not in m.group(1).lower():
                    title = m.group(1).strip()
                    break
            if not title:
                m_sub = re.search(r"<b>([^<]{5,80})</b>", caption)
                if m_sub and not is_placeholder_deal_title(m_sub.group(1).strip()):
                    title = m_sub.group(1).strip()

            # Robust fallback: check unified verified metadata or URL slug before accepting
            if is_placeholder_deal_title(title):
                if asin in img_cache and img_cache[asin].get("title"):
                    c_title = img_cache[asin]["title"]
                    if not is_placeholder_deal_title(c_title):
                        title = c_title

                if is_placeholder_deal_title(title):
                    url_m = re.search(r'https?://(?:www\.)?amazon\.in/[^\s<>"]+', caption)
                    if url_m:
                        try:
                            from dealbot.sources import extract_title_from_amazon_url_slug
                            slug_t = extract_title_from_amazon_url_slug(url_m.group(0))
                            if slug_t and not is_placeholder_deal_title(slug_t):
                                title = slug_t
                        except Exception:
                            pass

            # Strictly block unscraped placeholder titles ("Amazon Deal B0XXXXXXXX")
            if is_placeholder_deal_title(title):
                continue

            # Extract coupon & promo code from caption and title
            c_disc, c_text, p_code = extract_coupon_info(f"{title}\n{caption}")

            # Extract price, mrp, bank offer from caption or database
            final_price = extract_deal_price(caption, d_dict.get("price"))
            if not final_price or final_price <= 0:
                logger.warning(f"Skipping deal {deal_id} ({asin}) because no valid price could be resolved.")
                continue

            mrp_price = extract_mrp(caption)
            discount_pct = d_dict.get("discount") or extract_discount_pct(caption, final_price, mrp_price)
            bank_offer = extract_bank_offer(f"{title}\n{caption}")
            verified_at = d_dict.get("price_verified_at")
            if verified_at:
                mrp_price = d_dict.get("verified_mrp")  # from the same Amazon page as the price
            if verified_at and verified_at > (d_dict.get("posted_at") or ""):
                # Price was rechecked after posting: the caption's coupon and discount belong to the old price.
                c_disc = c_text = p_code = bank_offer = None
                discount_pct = extract_discount_pct("", final_price, mrp_price)

            post_epoch = parse_posted_epoch(d_dict.get("posted_at"))
            verif_epoch = parse_posted_epoch(d_dict.get("last_verified_at")) if d_dict.get("last_verified_at") else post_epoch

            deal_obj = Deal(
                id=deal_id,
                retailer="Amazon",
                title=title,
                url=f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1",
                current_price=f"₹{final_price}" if final_price else None,
                original_price=f"₹{mrp_price}" if mrp_price else None,
                discount_percent=discount_pct,
                canonical_product_id=f"amazon:{asin}",
                category=d_dict.get("category"),
                coupon_code=p_code,
                bank_offer=bank_offer,
                rating=d_dict.get("rating"),
                review_count=d_dict.get("review_count"),
            )
            extra_offers = []
            c_text_val = c_text
            for line in caption.split("\n"):
                if "Bonus Offer:" in line:
                    off_text = re.sub(r"🎁\s*<b>Bonus Offer:</b>\s*", "", line).strip()
                    if off_text and off_text not in extra_offers:
                        extra_offers.append(off_text)
                elif "Coupon Trick:" in line:
                    c_tick = re.search(r'Tick\s*<i>"?([^"<]+)"?</i>', line)
                    if c_tick and not c_text_val:
                        c_text_val = c_tick.group(1).strip()
            deal_obj.coupon_text = c_text_val
            deal_obj.extra_offers = extra_offers

            if c_disc:
                deal_obj.coupon_discount = c_disc
                deal_obj.effective_price = max(1, (final_price or 0) - c_disc)

            score = d_dict.get("agent_score") or 70
            s_ctx = sightings.get(f"amazon:{asin}") or sightings.get(deal_id)
            w_json = deal_to_web_json(
                deal_obj,
                score=score,
                price_sightings=s_ctx,
                partner_tag=partner_tag,
                posted_to_telegram=bool(d_dict.get("message_id") or d_dict.get("chat_id") or True),
                expired=(d_dict.get("status") == "expired"),
                price_spiked=(d_dict.get("status") == "price_spiked"),
                posted_epoch=post_epoch,
                last_verified_epoch=verif_epoch,
                price_verified_epoch=parse_posted_epoch(verified_at) if verified_at else 0,
                img_cache=img_cache,
            )
            if (
                w_json
                and not is_placeholder_deal_title(w_json.get("title"))
                and w_json.get("image_url")
                and "/images/P/" not in str(w_json.get("image_url"))
            ):
                deals_by_asin[asin] = w_json

    # 2. Layer in freshly verified deals from the current cycle
    if current_cycle_deals:
        for d in current_cycle_deals:
            asin = extract_asin(d)
            if not asin or len(asin) != 10 or asin in BLOCKED_ASINS:
                continue
            if not d.price_verified and price_is_fresh(deals_by_asin.get(asin) or {}):
                continue  # a feed price must not replace the price we confirmed on Amazon
            s_ctx = sightings.get(f"amazon:{asin}") or sightings.get(d.id)
            score = getattr(d, "agent_score", None) or 75
            w_json = deal_to_web_json(
                d,
                score=score,
                price_sightings=s_ctx,
                partner_tag=partner_tag,
                posted_to_telegram=False,
                posted_epoch=int(time.time()),
                price_verified_epoch=int(time.time()) if d.price_verified else 0,
                img_cache=img_cache,
            )
            if (
                w_json
                and not is_placeholder_deal_title(w_json.get("title"))
                and w_json.get("image_url")
                and "/images/P/" not in str(w_json.get("image_url"))
            ):
                deals_by_asin[asin] = w_json

    # 3. Layer in curated seed deals to guarantee minimum 15 products per category
    local_deals_path = root_dir / "data" / "deals.json"
    if output_dir == (root_dir / "data") and local_deals_path.exists():
        try:
            from dealbot.sources import load_local_deals
            seed_deals = load_local_deals(local_deals_path)
            for sd in seed_deals:
                s_asin = extract_asin(sd)
                if not s_asin or len(s_asin) != 10 or s_asin in BLOCKED_ASINS:
                    continue
                if s_asin not in deals_by_asin:
                    score = getattr(sd, "agent_score", None) or 75
                    s_ctx = sightings.get(f"amazon:{s_asin}") or sightings.get(sd.id)
                    w_json = deal_to_web_json(
                        sd,
                        score=score,
                        price_sightings=s_ctx,
                        partner_tag=partner_tag,
                        posted_to_telegram=False,
                        posted_epoch=int(time.time()),
                        last_verified_epoch=int(time.time()),
                        img_cache=img_cache,
                    )
                    if (
                        w_json
                        and not is_placeholder_deal_title(w_json.get("title"))
                        and w_json.get("image_url")
                        and "/images/P/" not in str(w_json.get("image_url"))
                    ):
                        deals_by_asin[s_asin] = w_json
        except Exception as e:
            logger.warning(f"Error loading seed deals in web_exporter: {e}")

    # Guard: Strictly filter out anomalies with zero/missing price, blocked synthetic/dead ASINs,
    # placeholder titles, or /images/P/ dummy URLs
    deal_list = [
        d for d in deals_by_asin.values()
        if (d.get("effective_price") or 0) > 0
        and str(d.get("asin") or "").strip().upper() not in BLOCKED_ASINS
        and not is_placeholder_deal_title(d.get("title"))
        and d.get("image_url")
        and "/images/P/" not in str(d.get("image_url"))
    ]

    # Filter out 0% commission smartphones and capped laptops > 35,000 so feeds focus on high-commission (5%-9%) items
    from dealbot.ssg_engine import is_low_roi_or_zero_commission
    deal_list = [d for d in deal_list if not is_low_roi_or_zero_commission(d)]

    # Category Balancing (Requirement 1):
    # Ensure every target high-commission category maintains at least 15 active verified deals if available
    TARGET_CATEGORIES = [
        "Home & Kitchen",
        "Personal Care & Grocery",
        "Fashion & Footwear",
        "Audio & Headphones",
        "Electronics & Audio",
    ]
    balanced_deals = []
    selected_asins = set()

    # Sort candidates strictly by recency, trending score, buy confidence
    deal_list.sort(
        key=lambda x: (
            1 if x.get("is_fresh", True) else 0,
            x.get("last_verified_at_epoch") or x.get("posted_at_epoch") or x.get("updated_at") or 0,
            x.get("trending_score") or x.get("score") or 0,
            x.get("buy_confidence") or 0
        ),
        reverse=True
    )

    # 1. Guarantee minimum 15 deals per target category
    for cat in TARGET_CATEGORIES:
        cat_items = [d for d in deal_list if d.get("category") == cat]
        for it in cat_items[:15]:
            if it.get("asin") not in selected_asins:
                selected_asins.add(it.get("asin"))
                balanced_deals.append(it)

    # 2. Backfill remaining slots up to max_items with top ranked deals
    for d in deal_list:
        if len(balanced_deals) >= max_items:
            break
        if d.get("asin") not in selected_asins:
            selected_asins.add(d.get("asin"))
            balanced_deals.append(d)

    # Final re-sort: fresh deals first, newest verified timestamp first, then score
    balanced_deals.sort(
        key=lambda x: (
            1 if x.get("is_fresh", True) else 0,
            x.get("last_verified_at_epoch") or x.get("posted_at_epoch") or x.get("updated_at") or 0,
            x.get("trending_score") or x.get("score") or 0,
            x.get("buy_confidence") or 0
        ),
        reverse=True
    )
    final_deals = balanced_deals[:max_items]

    # Resolve and ensure high-res images and non-blank photos
    root_dir = Path(__file__).resolve().parent.parent
    try:
        from dealbot.image_resolver import resolve_deal_images
        final_deals = resolve_deal_images(final_deals, root_dir=root_dir)
    except Exception as e:
        logger.warning(f"resolve_deal_images error: {e}")

    final_deals = finalize_price_claims(final_deals, load_ledger()["series"])

    # Write data/live_deals.json
    live_deals_path = output_dir / "live_deals.json"
    with open(live_deals_path, "w", encoding="utf-8") as f:
        json.dump(final_deals, f, indent=2, ensure_ascii=False)
    logger.info(f"Exported {len(final_deals)} deals to {live_deals_path}")

    # Compute stats
    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    tg_url = resolve_telegram_url()
    fresh_deals = [d for d in final_deals if d.get("is_fresh", True)]
    older_deals = [d for d in final_deals if not d.get("is_fresh", True)]
    stats = {
        "last_updated_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "last_updated_epoch": int(time.time()),
        "total_live_deals": len(fresh_deals),
        "total_all_deals": len(final_deals),
        "fresh_deals_count": len(fresh_deals),
        "older_deals_count": len(older_deals),
        "loot_count": sum(1 for d in fresh_deals if d.get("is_loot")),
        "coupon_deals_count": sum(1 for d in fresh_deals if (d.get("coupon_discount") or d.get("coupon_text") or d.get("promo_code") or d.get("bank_offer"))),
        "all_time_lows_count": sum(1 for d in fresh_deals if (d.get("price_context") == "all_time_low" or d.get("is_further_drop"))),
        "max_discount_pct": max((d.get("effective_discount_pct") or d.get("discount_pct") or 0 for d in fresh_deals), default=0),
        "total_savings_available": sum(d.get("savings_inr") or 0 for d in fresh_deals),
        "telegram_url": tg_url,
    }

    stats_path = output_dir / "stats.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    logger.info(f"Exported stats to {stats_path}")

    # Export hourly AI market briefing for BazarAI
    try:
        export_ai_briefing(final_deals, stats, output_dir=output_dir)
    except Exception as e:
        logger.error(f"Error exporting AI briefing: {e}", exc_info=True)

    # Sync verified Cuelinks partner store campaigns (Ajio, Tata Cliq, Plum Goodness, Flipkart, Myntra, etc.)
    try:
        from dealbot.cuelinks_client import sync_cuelinks_campaigns_file
        sync_cuelinks_campaigns_file(output_path=output_dir / "cuelinks_campaigns.json")
    except Exception as e:
        logger.warning(f"Cuelinks campaigns sync error: {e}")

    # SSG Pre-rendering of index.html and all 6 standalone category landing pages
    root_dir = Path(__file__).resolve().parent.parent
    try:
        ensure_og_banner(root_dir)
        resolved_campaigns = _resolve_campaigns_for_ssg(root_dir, output_dir)
        pre_render_all_pages(final_deals, stats, root_dir=root_dir, campaigns=resolved_campaigns)
    except Exception as e:
        logger.error(f"Error pre-rendering SSG HTML pages: {e}", exc_info=True)

    return {"deals_count": len(final_deals), "stats": stats}


def export_web_data(store=None, **kwargs):
    """
    Export live web data and pre-render all 7 SSG pages.
    Can be invoked with a StateStore or standalone.
    """
    root_dir = Path(__file__).resolve().parent.parent
    try:
        sync_telegram_deals_from_dealdash(root_dir)
    except Exception as e:
        logger.warning(f"sync_telegram_deals_from_dealdash error: {e}")

    if store is None:
        try:
            from dealbot.publisher import StateStore
            from dealbot.session import database_path
            db_p = database_path()
            if not db_p.exists():
                alt_p = root_dir / "data" / "deals.db"
                if alt_p.exists():
                    db_p = alt_p
                else:
                    alt_p2 = root_dir / "data" / "state.sqlite3"
                    if alt_p2.exists():
                        db_p = alt_p2
            store = StateStore(str(db_p))
        except Exception as e:
            logger.warning(f"Failed to initialize StateStore in export_web_data: {e}")
            store = None

    if store is not None:
        return export_web_feed(store, **kwargs)

    root_dir = Path(__file__).resolve().parent.parent
    output_dir = kwargs.get("output_dir") or (root_dir / "data")
    output_dir = Path(output_dir)
    live_deals_path = output_dir / "live_deals.json"
    stats_path = output_dir / "stats.json"
    raw_deals = []
    if live_deals_path.exists():
        with open(live_deals_path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            raw_deals = loaded.get("deals", []) if isinstance(loaded, dict) else (loaded if isinstance(loaded, list) else [])

    deals = process_remote_deals_feed(raw_deals, root_dir=root_dir, max_items=250)
    with open(live_deals_path, "w", encoding="utf-8") as f:
        json.dump(deals, f, indent=2, ensure_ascii=False)

    now_ist = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    tg_url = resolve_telegram_url()
    stats = {
        "last_updated_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "last_updated_epoch": int(time.time()),
        "total_live_deals": len(deals),
        "total_all_deals": len(deals),
        "fresh_deals_count": len(deals),
        "older_deals_count": 0,
        "loot_count": sum(1 for d in deals if d.get("is_loot")),
        "coupon_deals_count": sum(1 for d in deals if (d.get("coupon_discount") or d.get("coupon_text") or d.get("promo_code") or d.get("bank_offer"))),
        "all_time_lows_count": sum(1 for d in deals if (d.get("price_context") == "all_time_low" or d.get("is_further_drop"))),
        "max_discount_pct": max((d.get("effective_discount_pct") or d.get("discount_pct") or 0 for d in deals), default=0),
        "total_savings_available": sum(d.get("savings_inr") or 0 for d in deals),
        "telegram_url": tg_url,
    }
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    try:
        from dealbot.cuelinks_client import sync_cuelinks_campaigns_file
        sync_cuelinks_campaigns_file(output_path=output_dir / "cuelinks_campaigns.json")
    except Exception:
        pass
    try:
        export_ai_briefing(deals, stats, output_dir=output_dir)
    except Exception:
        pass
    ensure_og_banner(root_dir)
    resolved_campaigns = _resolve_campaigns_for_ssg(root_dir, output_dir)
    pre_render_all_pages(deals, stats, root_dir=root_dir, campaigns=resolved_campaigns)
    return {"deals_count": len(deals), "stats": stats}

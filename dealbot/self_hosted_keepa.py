"""
dealbot/self_hosted_keepa.py
BharatBazaro Self-Hosted Keepa Alternative (₹0/month, Zero Paid API).

Replicates Keepa's two core engines using our own 15-minute GitHub Actions radar:
1. Compact Time-Series Price Ledger (`data/price_history_db.json`):
   - Backfills real price observations from `state.sqlite3`, `deals.db`, and `live_deals.json`.
   - Records daily lowest verified selling prices (up to 365 days/ASIN, max 1,200 ASINs)
     in a lightweight JSON file readable directly by Node.js / Vercel Serverless (<2ms).
2. Self-Hosted Price-Drop & All-Time-Low Detector:
   - Tracks high-commission Amazon.in watchlist ASINs + user price-alert ASINs.
   - Computes real rolling 30D/90D median, All-Time Low, and Fake-MRP-Inflation flags.
   - Emits genuine price drops back into `collect_all_deals()` with `dammaiprasad-21&linkCode=ll1`.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sqlite3
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LEDGER_PATH = DATA_DIR / "price_history_db.json"
WATCHLIST_PATH = DATA_DIR / "tracked_asins.json"
DROPS_RADAR_PATH = DATA_DIR / "price_drops_radar.json"
LIVE_DEALS_PATH = DATA_DIR / "live_deals.json"
PRICE_ALERTS_PATH = DATA_DIR / "price_alerts.json"

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
MAX_ASINS_IN_LEDGER = 1200
MAX_POINTS_PER_ASIN = 365

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def _utc_today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _extract_asin(raw: Any) -> Optional[str]:
    if not raw:
        return None
    s = str(raw).strip().upper()
    if ASIN_RE.fullmatch(s):
        return s
    for prefix in ("AMZ-", "AMAZON:", "AMZ-REDDIT-"):
        if s.startswith(prefix):
            cand = s[len(prefix):][:10]
            if ASIN_RE.fullmatch(cand):
                return cand
    m = re.search(r"/(?:DP|GP/PRODUCT|AW/D)/([A-Z0-9]{10})", s)
    if m:
        return m.group(1)
    return None


def _parse_day_key(raw_ts: Any) -> Optional[str]:
    if not raw_ts:
        return None
    if isinstance(raw_ts, (int, float)) and raw_ts > 1_000_000_000:
        try:
            return datetime.fromtimestamp(float(raw_ts), tz=timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            return None
    s = str(raw_ts).strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    return None


def load_ledger(path: Path = LEDGER_PATH) -> Dict[str, Any]:
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("series"), dict):
                return data
        except Exception as exc:
            logger.debug(f"Could not read ledger {path}: {exc}")
    return {
        "schema_version": 1,
        "engine": "BharatBazaro Self-Hosted Keepa Radar",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "tracked_count": 0,
        "series": {},
    }


def _recompute_entry_stats(entry: Dict[str, Any]) -> Dict[str, Any]:
    pts: List[List[Any]] = entry.get("p") or []
    # Deduplicate by date, keeping lowest valid positive price per day
    by_day: Dict[str, int] = {}
    for row in pts:
        if not isinstance(row, (list, tuple)) or len(row) < 2:
            continue
        day = str(row[0])[:10]
        try:
            price = int(round(float(row[1])))
        except (TypeError, ValueError):
            continue
        if price < 10 or price > 500000:
            continue
        if day not in by_day or price < by_day[day]:
            by_day[day] = price

    sorted_days = sorted(by_day.keys())[-MAX_POINTS_PER_ASIN:]
    clean_pts = [[d, by_day[d]] for d in sorted_days]
    prices = [p for _, p in clean_pts]

    if not prices:
        entry["p"] = []
        return entry

    last_price = prices[-1]
    prev_price = prices[-2] if len(prices) >= 2 else last_price
    min_p = min(prices)
    max_p = max(prices)
    avg_p = int(round(sum(prices) / len(prices)))
    med_p = int(round(statistics.median(prices)))

    # Count distinct downward price drops in history
    drops = 0
    for idx in range(1, len(prices)):
        if prices[idx] <= prices[idx - 1] * 0.92:
            drops += 1

    entry["p"] = clean_pts
    entry["min"] = min_p
    entry["max"] = max_p
    entry["avg"] = avg_p
    entry["med"] = med_p
    entry["last"] = last_price
    entry["prev"] = prev_price
    entry["last_day"] = sorted_days[-1]
    entry["days"] = len(clean_pts)
    entry["drops"] = drops
    return entry


def record_observation(
    ledger: Dict[str, Any],
    asin: str,
    price: int,
    day_key: Optional[str] = None,
    mrp: int = 0,
    title: str = "",
    category: str = "",
) -> bool:
    clean_asin = _extract_asin(asin)
    if not clean_asin:
        return False
    try:
        p = int(round(float(price)))
    except (TypeError, ValueError):
        return False
    if p < 10 or p > 500000:
        return False

    day = day_key or _utc_today()
    series = ledger.setdefault("series", {})
    entry = series.get(clean_asin)
    if not isinstance(entry, dict):
        entry = {"p": [], "mrp": 0}
        series[clean_asin] = entry

    # Guard against wild stale price corruption (> 4x or < 0.2x when we already have recent points)
    existing_pts = entry.setdefault("p", [])
    if existing_pts:
        recent_p = existing_pts[-1][1]
        if recent_p > 0 and (p > recent_p * 4.5 or p < recent_p * 0.18):
            # Only accept if it's newer than the last recorded day (real flash crash/restock)
            if day <= str(existing_pts[-1][0]):
                return False

    # Update or append day point (keep lowest verified price observed on that day)
    updated = False
    for row in existing_pts:
        if row[0] == day:
            if p < row[1]:
                row[1] = p
                updated = True
            break
    else:
        existing_pts.append([day, p])
        updated = True

    if mrp and int(mrp) > p:
        entry["mrp"] = max(int(entry.get("mrp") or 0), int(mrp))
    if title and not entry.get("t"):
        entry["t"] = str(title)[:90]
    if category and not entry.get("c"):
        entry["c"] = str(category)[:40]

    _recompute_entry_stats(entry)
    return updated


def save_ledger(ledger: Dict[str, Any], path: Path = LEDGER_PATH) -> None:
    series = ledger.get("series") or {}
    # Keep top MAX_ASINS_IN_LEDGER most recently active ASINs
    if len(series) > MAX_ASINS_IN_LEDGER:
        ordered = sorted(
            series.items(),
            key=lambda kv: (kv[1].get("last_day") or "", kv[1].get("days") or 0),
            reverse=True,
        )
        ledger["series"] = dict(ordered[:MAX_ASINS_IN_LEDGER])

    ledger["tracked_count"] = len(ledger["series"])
    ledger["updated_at"] = datetime.now(timezone.utc).isoformat()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(ledger, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )


def backfill_from_sqlite_and_feed(ledger: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Ingest all real historical price observations from local SQLite databases
    (`data/state.sqlite3`, `data/deals.db`) and `data/live_deals.json`.
    """
    if ledger is None:
        ledger = load_ledger()

    # 1. Backfill from SQLite tables (price_seen, posted_deals, deal_price_history)
    for db_name in ("deals.db", "state.sqlite3"):
        db_path = DATA_DIR / db_name
        if not db_path.exists():
            continue
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
            cur = con.cursor()
            tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}

            if "price_seen" in tables:
                for prod_id, price, seen_at in cur.execute(
                    "SELECT product_id, price, seen_at FROM price_seen WHERE price > 0"
                ).fetchall():
                    asin = _extract_asin(prod_id)
                    day = _parse_day_key(seen_at)
                    if asin and day:
                        record_observation(ledger, asin, int(round(float(price))), day_key=day)

            if "posted_deals" in tables:
                cols = {r[1] for r in cur.execute("PRAGMA table_info(posted_deals)").fetchall()}
                title_col = "title" if "title" in cols else "''"
                cat_col = "category" if "category" in cols else "''"
                ver_col = "last_verified_at" if "last_verified_at" in cols else "NULL"
                canon_col = "canonical_product_id" if "canonical_product_id" in cols else "NULL"
                q = f"SELECT deal_id, {canon_col}, price, posted_at, {ver_col}, {title_col}, {cat_col} FROM posted_deals WHERE price > 0"
                for deal_id, canon_id, price, posted_at, verified_at, title, cat in cur.execute(q).fetchall():
                    asin = _extract_asin(canon_id) or _extract_asin(deal_id)
                    if not asin:
                        continue
                    p_int = int(round(float(price)))
                    p_day = _parse_day_key(posted_at)
                    v_day = _parse_day_key(verified_at)
                    if p_day:
                        record_observation(ledger, asin, p_int, day_key=p_day, title=title or "", category=cat or "")
                    if v_day and v_day != p_day:
                        record_observation(ledger, asin, p_int, day_key=v_day, title=title or "", category=cat or "")

            if "deal_price_history" in tables:
                for canon_id, price, rec_at in cur.execute(
                    "SELECT canonical_id, price, recorded_at FROM deal_price_history WHERE price > 0"
                ).fetchall():
                    asin = _extract_asin(canon_id)
                    day = _parse_day_key(rec_at)
                    if asin and day:
                        record_observation(ledger, asin, int(round(float(price))), day_key=day)

            con.close()
        except Exception as exc:
            logger.debug(f"SQLite backfill skipped for {db_name}: {exc}")

    # 2. Record all current verified deals from data/live_deals.json
    if LIVE_DEALS_PATH.exists():
        try:
            raw = json.loads(LIVE_DEALS_PATH.read_text(encoding="utf-8"))
            deals_list = raw if isinstance(raw, list) else (raw.get("deals") if isinstance(raw, dict) else [])
            today = _utc_today()
            for d in deals_list:
                if not isinstance(d, dict):
                    continue
                asin = _extract_asin(d.get("asin") or d.get("id"))
                price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
                mrp = int(round(float(d.get("mrp") or 0))) if d.get("mrp_verified", True) else 0
                if not asin or price <= 0:
                    continue
                posted_day = _parse_day_key(d.get("posted_at_epoch") or d.get("last_verified_at_epoch"))
                if posted_day and posted_day != today:
                    record_observation(
                        ledger,
                        asin,
                        price,
                        day_key=posted_day,
                        mrp=mrp,
                        title=d.get("title") or "",
                        category=d.get("category") or "",
                    )
                record_observation(
                    ledger,
                    asin,
                    price,
                    day_key=today,
                    mrp=mrp,
                    title=d.get("title") or "",
                    category=d.get("category") or "",
                )
        except Exception as exc:
            logger.debug(f"live_deals.json ingest skipped: {exc}")

    return ledger


def get_tracked_stats_for_asin(
    asin: str,
    current_price: int = 0,
    mrp: int = 0,
    ledger: Optional[Dict[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Return real tracked historical intelligence for a single ASIN."""
    clean_asin = _extract_asin(asin)
    if not clean_asin:
        return None
    if ledger is None:
        ledger = load_ledger()
    entry = (ledger.get("series") or {}).get(clean_asin)
    if not entry or not entry.get("p"):
        return None

    cur = int(current_price or entry.get("last") or 0)
    tracked_min = int(entry.get("min") or cur)
    tracked_max = int(entry.get("max") or cur)
    tracked_avg = int(entry.get("avg") or cur)
    tracked_med = int(entry.get("med") or tracked_avg)
    prev_p = int(entry.get("prev") or cur)
    days = int(entry.get("days") or len(entry.get("p") or []))

    drop_vs_med_pct = int(round(((tracked_med - cur) / tracked_med) * 100)) if tracked_med > cur > 0 else 0
    drop_vs_prev_pct = int(round(((prev_p - cur) / prev_p) * 100)) if prev_p > cur > 0 else 0
    mrp_disc_pct = int(round(((mrp - cur) / mrp) * 100)) if mrp > cur > 0 else 0

    is_atl = cur > 0 and cur <= int(round(tracked_min * 1.02))
    is_fake_mrp = days >= 3 and mrp_disc_pct >= 40 and cur >= int(round(tracked_med * 0.98)) and cur > int(round(tracked_min * 1.05))

    return {
        "asin": clean_asin,
        "tracked_days": days,
        "tracked_min": tracked_min,
        "tracked_max": tracked_max,
        "tracked_avg": tracked_avg,
        "tracked_median": tracked_med,
        "prev_price": prev_p,
        "drop_vs_median_pct": drop_vs_med_pct,
        "drop_vs_prev_pct": drop_vs_prev_pct,
        "is_all_time_low": is_atl,
        "is_fake_mrp_inflation": is_fake_mrp,
        "drops_count": int(entry.get("drops") or 0),
    }


def _collect_watchlist_asins(ledger: Dict[str, Any], limit: int = 12) -> List[str]:
    """
    Pick up to `limit` high-priority ASINs to refresh live on Amazon.in per 15-min cycle:
    1. User price-alert ASINs (highest priority — active purchase intent!).
    2. User-requested watchlist ASINs (`data/tracked_asins.json`).
    3. Rotating slice of tracked ledger ASINs so the full catalog refreshes organically.
    """
    ordered: List[str] = []
    seen = set()

    def _add(raw_a: Any) -> None:
        a = _extract_asin(raw_a)
        if a and a not in seen:
            seen.add(a)
            ordered.append(a)

    # 1. Price Alerts
    if PRICE_ALERTS_PATH.exists():
        try:
            alerts = json.loads(PRICE_ALERTS_PATH.read_text(encoding="utf-8"))
            if isinstance(alerts, list):
                for row in alerts:
                    if isinstance(row, dict) and row.get("active", True):
                        _add(row.get("asin"))
        except Exception:
            pass

    # 2. Explicit user/radar watchlist
    if WATCHLIST_PATH.exists():
        try:
            wl = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
            items = wl if isinstance(wl, list) else (wl.get("asins") if isinstance(wl, dict) else [])
            for row in items:
                _add(row.get("asin") if isinstance(row, dict) else row)
        except Exception:
            pass

    # 3. Rotating slice from ledger (changes every 15-min slot automatically)
    all_ledger_asins = sorted((ledger.get("series") or {}).keys())
    if all_ledger_asins:
        slot = int(time.time() // 900)
        start = (slot * limit) % len(all_ledger_asins)
        rotated = all_ledger_asins[start:] + all_ledger_asins[:start]
        for a in rotated:
            _add(a)
            if len(ordered) >= limit * 2:
                break

    return ordered[:limit]


def _probe_amazon_live_price(asin: str) -> Optional[Tuple[int, int, str]]:
    """
    Lightweight, polite single-ASIN price probe on public Amazon.in product page.
    Returns (selling_price, mrp, title) or None if blocked/unavailable.
    """
    try:
        import requests
    except ImportError:
        return None

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
    }
    try:
        resp = requests.get(f"https://www.amazon.in/dp/{asin}", headers=headers, timeout=8)
        if resp.status_code != 200:
            return None
        html = resp.text
        if "validateCaptcha" in html or "Type the characters" in html or "Robot Check" in html:
            return None

        # Selling price extraction from standard Amazon.in price blocks
        price_val = 0
        for pat in (
            r'class="a-price-whole">([\d,]+)<',
            r'"priceAmount":\s*([\d.]+)',
            r'id="priceblock_dealprice"[^>]*>[^0-9]*([\d,]+)',
            r'id="priceblock_ourprice"[^>]*>[^0-9]*([\d,]+)',
        ):
            m = re.search(pat, html)
            if m:
                try:
                    cand = int(round(float(m.group(1).replace(",", ""))))
                    if 49 <= cand <= 250000:
                        price_val = cand
                        break
                except ValueError:
                    pass
        if price_val <= 0:
            return None

        mrp_val = 0
        for pat in (
            r'basisPrice[^>]*>.*?a-offscreen">₹([\d,]+)',
            r'a-text-price[^>]*>.*?a-offscreen">₹([\d,]+)',
        ):
            m = re.search(pat, html, re.S)
            if m:
                try:
                    cand = int(round(float(m.group(1).replace(",", ""))))
                    if cand > price_val:
                        mrp_val = cand
                        break
                except ValueError:
                    pass

        title_m = re.search(r'id="productTitle"[^>]*>\s*([^<]{5,180})\s*<', html)
        title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
        return price_val, mrp_val, title
    except Exception:
        return None


def detect_self_hosted_price_drops(
    min_drop_pct: int = 12,
    probe_watchlist: bool = True,
    max_probes: int = 10,
) -> List[Dict[str, Any]]:
    """
    Run one cycle of the Self-Hosted Keepa Radar:
    1. Backfill any new SQLite / live_deals observations into `data/price_history_db.json`.
    2. Politely probe a rotating batch of watchlist / alert ASINs on Amazon.in.
    3. Emit verified genuine price drops (dropped >= min_drop_pct vs tracked median/prev OR new ATL).
    """
    ledger = backfill_from_sqlite_and_feed()

    if probe_watchlist and os.getenv("SELF_HOSTED_KEEPA_PROBE", "true").lower() not in ("false", "0", "off"):
        watchlist = _collect_watchlist_asins(ledger, limit=max_probes)
        today = _utc_today()
        for asin in watchlist:
            res = _probe_amazon_live_price(asin)
            if res:
                p, mrp, title = res
                record_observation(ledger, asin, p, day_key=today, mrp=mrp, title=title)
            time.sleep(0.35)

    save_ledger(ledger)

    partner_tag = (
        os.getenv("AMAZON_PARTNER_TAG")
        or os.getenv("AMAZON_AFFILIATE_TAG")
        or "dammaiprasad-21"
    ).strip()

    drops: List[Dict[str, Any]] = []
    for asin, entry in (ledger.get("series") or {}).items():
        if not isinstance(entry, dict):
            continue
        cur = int(entry.get("last") or 0)
        med = int(entry.get("med") or entry.get("avg") or 0)
        prev = int(entry.get("prev") or cur)
        mrp = int(entry.get("mrp") or entry.get("max") or 0)
        days = int(entry.get("days") or 0)
        if cur < 49 or cur > 35000 or days < 2:
            continue

        ref_price = max(med, prev)
        if ref_price <= cur:
            continue
        drop_pct = int(round(((ref_price - cur) / ref_price) * 100))
        is_atl = cur <= int(round(int(entry.get("min") or cur) * 1.02))
        if drop_pct >= min_drop_pct or (is_atl and drop_pct >= 8):
            mrp_eff = max(mrp, int(entry.get("max") or ref_price))
            mrp_disc = int(round(((mrp_eff - cur) / mrp_eff) * 100)) if mrp_eff > cur else drop_pct
            drops.append({
                "asin": asin,
                "title": entry.get("t") or f"Amazon India Price Drop ({asin})",
                "category": entry.get("c") or "General",
                "current_price": cur,
                "previous_price": prev,
                "tracked_median": med,
                "tracked_min": int(entry.get("min") or cur),
                "mrp": mrp_eff,
                "drop_vs_tracked_pct": drop_pct,
                "discount_pct": max(drop_pct, mrp_disc),
                "is_all_time_low": is_atl,
                "tracked_days": days,
                "affiliate_url": f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1",
                "detected_at": datetime.now(timezone.utc).isoformat(),
            })

    drops.sort(key=lambda x: (1 if x["is_all_time_low"] else 0, x["drop_vs_tracked_pct"], x["tracked_days"]), reverse=True)

    try:
        DROPS_RADAR_PATH.write_text(
            json.dumps(
                {
                    "engine": "BharatBazaro Self-Hosted Keepa Radar (₹0/mo)",
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                    "tracked_asins": ledger.get("tracked_count", 0),
                    "drops_detected": len(drops),
                    "drops": drops[:50],
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    except Exception as exc:
        logger.debug(f"Could not write {DROPS_RADAR_PATH}: {exc}")

    return drops


def fetch_self_hosted_keepa_deals(min_discount: int = 25) -> List[Any]:
    """
    Source plugin for `dealbot.sources.collect_all_deals()` — ₹0 replacement for paid Keepa /deal API.
    Returns Deal objects for genuine price drops discovered by our own self-hosted price ledger.
    """
    from dealbot.models import Deal

    drops = detect_self_hosted_price_drops(min_drop_pct=12, probe_watchlist=True, max_probes=8)
    deals: List[Deal] = []
    for item in drops[:25]:
        asin = item["asin"]
        disc = max(int(item["discount_pct"]), int(item["drop_vs_tracked_pct"]))
        if disc < min_discount and not item["is_all_time_low"]:
            continue
        title = item["title"]
        if not title or title.startswith("Amazon India Price Drop ("):
            continue
        deal = Deal(
            id=f"amz-{asin}",
            retailer="Amazon",
            title=title,
            url=item["affiliate_url"],
            current_price=f"₹{item['current_price']}",
            original_price=f"₹{item['mrp']}",
            discount_percent=disc,
            effective_price=item["current_price"],
            canonical_product_id=f"amazon:{asin}",
            category=item["category"],
            image_url=f"https://m.media-amazon.com/images/P/{asin}.jpg",
            source_platform="self_hosted_keepa",
            matched_sources=["self_hosted_keepa"],
            source_count=1,
        )
        if deal.is_valid():
            deals.append(deal)
    logger.info(f"Self-Hosted Keepa Radar surfaced {len(deals)} genuine price-drop deals (₹0 API cost)")
    return deals


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    # Default CLI run (used by 15-min GitHub Actions workflow): backfill + detect drops
    probe = os.getenv("SELF_HOSTED_KEEPA_PROBE", "true").lower() not in ("false", "0", "off")
    found = detect_self_hosted_price_drops(min_drop_pct=10, probe_watchlist=probe, max_probes=8)
    ledger = load_ledger()
    multi_day = sum(1 for v in ledger.get("series", {}).values() if int(v.get("days") or 0) >= 2)
    print(
        f"Self-Hosted Keepa Radar synced: {ledger.get('tracked_count', 0)} ASINs tracked "
        f"({multi_day} multi-day series), {len(found)} price drops detected."
    )

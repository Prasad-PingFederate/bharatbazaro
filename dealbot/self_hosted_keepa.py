"""
dealbot/self_hosted_keepa.py
BharatBazaro price ledger (no paid API).

1. Ledger (`data/confirmed_price_history.json`): one price per product and day, readable by the
   Node functions. Only prices that were read on the product's own Amazon page are recorded:
   confirmed rows from our databases, confirmed deals in `live_deals.json` and our own checks.
   The older `price_history_db.json` also holds unchecked feed prices, so it is not used any more.
2. Price-drop detector: compares today's confirmed price with the earlier confirmed ones and
   hands real drops to `collect_all_deals()`.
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

from dealbot.expiry_checker import enrich_amazon_deal
from dealbot.price_freshness import parse_epoch, price_epoch, price_is_fresh

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LEDGER_PATH = DATA_DIR / "confirmed_price_history.json"
WATCHLIST_PATH = DATA_DIR / "tracked_asins.json"
DROPS_RADAR_PATH = DATA_DIR / "price_drops_radar.json"
LIVE_DEALS_PATH = DATA_DIR / "live_deals.json"
PRICE_ALERTS_PATH = DATA_DIR / "price_alerts.json"

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
MAX_ASINS_IN_LEDGER = 1200
MAX_POINTS_PER_ASIN = 365


def _utc_day(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%d")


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
    # One price per day; the last check of the day counts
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
    checked_at: float,
    mrp: int = 0,
    title: str = "",
    category: str = "",
) -> bool:
    """Record one price that was read on Amazon at `checked_at` (epoch seconds)."""
    clean_asin = _extract_asin(asin)
    if not clean_asin or not checked_at or checked_at > time.time() + 600:
        return False
    try:
        p = int(round(float(price)))
    except (TypeError, ValueError):
        return False
    if p < 10 or p > 500000:
        return False

    entry = ledger.setdefault("series", {}).setdefault(clean_asin, {"p": [], "mrp": 0, "ts": 0})
    day = _utc_day(checked_at)
    newest = checked_at >= int(entry.get("ts") or 0)
    points = entry.setdefault("p", [])
    known_day = any(row[0] == day for row in points)
    if known_day and not newest:
        return False
    entry["p"] = sorted([row for row in points if row[0] != day] + [[day, p]])
    if newest:
        entry["ts"] = int(checked_at)
        entry["mrp"] = int(mrp) if mrp and int(mrp) > p else 0
    if title:
        entry["t"] = str(title)[:90]
    if category and not entry.get("c"):
        entry["c"] = str(category)[:40]

    _recompute_entry_stats(entry)
    return True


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
    """Add the confirmed prices from our databases and `data/live_deals.json` to the ledger."""
    if ledger is None:
        ledger = load_ledger()

    for db_name in ("deals.db", "state.sqlite3"):
        db_path = DATA_DIR / db_name
        if not db_path.exists():
            continue
        try:
            con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=2.0)
            try:
                rows = con.execute(
                    "SELECT COALESCE(canonical_product_id, deal_id), price, price_verified_at, verified_mrp, category "
                    "FROM posted_deals WHERE price > 0 AND price_verified_at > '' ORDER BY price_verified_at"
                ).fetchall()
            finally:
                con.close()
            for raw_id, price, verified_at, mrp, category in rows:
                record_observation(ledger, raw_id, price, parse_epoch(verified_at), mrp=mrp or 0, category=category or "")
        except Exception as exc:
            logger.debug(f"SQLite backfill skipped for {db_name}: {exc}")

    for d in _live_deals():
        record_observation(
            ledger,
            d.get("asin") or d.get("id"),
            d.get("list_price") or d.get("effective_price") or 0,
            price_epoch(d),
            mrp=d.get("mrp") or 0,
            title=d.get("title") or "",
            category=d.get("category") or "",
        )
    return ledger


def _live_deals() -> List[Dict[str, Any]]:
    try:
        raw = json.loads(LIVE_DEALS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    deals = raw.get("deals") if isinstance(raw, dict) else raw
    return [d for d in deals or [] if isinstance(d, dict)]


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
    3. Rotating slice of the products on the site, so each one is checked regularly.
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

    # 3. Rotating slice (changes every 15-min slot automatically)
    rotation = sorted({a for a in (_extract_asin(d.get("asin")) for d in _live_deals()) if a})
    rotation = rotation or sorted((ledger.get("series") or {}).keys())
    if rotation:
        slot = int(time.time() // 900)
        start = (slot * limit) % len(rotation)
        rotated = rotation[start:] + rotation[:start]
        for a in rotated:
            _add(a)
            if len(ordered) >= limit * 2:
                break

    return ordered[:limit]


def _probe_amazon_live_price(
    asin: str,
    diag_counts: Optional[Dict[str, int]] = None,
) -> Optional[Tuple[int, int, str]]:
    """(price, mrp, title) from the product's own price block, or None when Amazon shows no price to us."""
    info = enrich_amazon_deal(f"https://www.amazon.in/dp/{asin}")
    if diag_counts is not None:
        reason = info.get("diag_reason") or ("ok" if info.get("live_price") else "unknown")
        diag_counts[reason] = diag_counts.get(reason, 0) + 1
    if info.get("stock_status") == "out_of_stock" or not info.get("live_price"):
        return None
    return info["live_price"], info.get("mrp") or 0, info.get("live_title") or ""


def detect_self_hosted_price_drops(
    min_drop_pct: int = 12,
    probe_watchlist: bool = True,
    max_probes: int = 10,
    diag_counts: Optional[Dict[str, int]] = None,
) -> List[Dict[str, Any]]:
    """
    Run one cycle of the Self-Hosted Keepa Radar:
    1. Add new confirmed prices from SQLite / live_deals to the ledger.
    2. Politely probe a rotating batch of watchlist / alert ASINs on Amazon.in.
    3. Emit verified genuine price drops (dropped >= min_drop_pct vs tracked median/prev OR new ATL).
    """
    ledger = backfill_from_sqlite_and_feed()

    if probe_watchlist and os.getenv("SELF_HOSTED_KEEPA_PROBE", "true").lower() not in ("false", "0", "off"):
        watchlist = _collect_watchlist_asins(ledger, limit=max_probes)
        probe_diag: Dict[str, int] = diag_counts if diag_counts is not None else {}
        for asin in watchlist:
            res = _probe_amazon_live_price(asin, diag_counts=probe_diag)
            if res:
                p, mrp, title = res
                record_observation(ledger, asin, p, time.time(), mrp=mrp, title=title)
            time.sleep(0.35)
        if watchlist:
            summary = ", ".join(f"{k}={v}" for k, v in sorted(probe_diag.items()))
            logger.info(f"Keepa probe breakdown ({len(watchlist)} probes): {summary}")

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
        mrp = int(entry.get("mrp") or 0)
        days = int(entry.get("days") or 0)
        if cur < 49 or cur > 35000 or days < 2:
            continue
        if not price_is_fresh({"price_verified_at_epoch": entry.get("ts")}):
            continue

        ref_price = max(med, prev)
        if ref_price <= cur:
            continue
        drop_pct = int(round(((ref_price - cur) / ref_price) * 100))
        is_atl = cur <= int(round(int(entry.get("min") or cur) * 1.02))
        if drop_pct >= min_drop_pct or (is_atl and drop_pct >= 8):
            mrp_eff = mrp if mrp > cur else ref_price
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
    probe_diag: Dict[str, int] = {}
    found = detect_self_hosted_price_drops(min_drop_pct=10, probe_watchlist=probe, max_probes=8, diag_counts=probe_diag)
    ledger = load_ledger()
    multi_day = sum(1 for v in ledger.get("series", {}).values() if int(v.get("days") or 0) >= 2)
    diag_str = ", ".join(f"{k}={v}" for k, v in sorted(probe_diag.items())) if probe_diag else "none"
    print(
        f"Self-Hosted Keepa Radar synced: {ledger.get('tracked_count', 0)} ASINs tracked "
        f"({multi_day} multi-day series), {len(found)} price drops detected. ProbeDiag: {diag_str}"
    )

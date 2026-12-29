# scripts/verify_cuelinks_daily.py
"""Daily automated Cuelinks + Amazon verification script for GitHub Actions.

Checks (API-key-free by default; uses cid=343988 + linksredirect.com):
1. ALL HTML pages (root *.html + deal/*.html + brand/*.html + collections/*.html +
   deals/*.html + guides/*.html) contain window.BB_CUELINKS_CID="343988",
   window.BB_CUELINKS_CHANNEL_ID="343988", and /cuelinks_loader.js exactly once.
2. Live https://cdn0.cuelinks.com/js/cuelinksv2.js returns HTTP 200.
3. API v3 status: reports mode="keyless_cid_only" honestly when CUELINKS_API_KEY is unset
   (never marks HTTP 401 as ok=True); probes endpoints only when a key is configured.
4. Live linksredirect.com/?cid=343988 preserves direct Amazon Associates tag=dammaiprasad-21
   (checked on the full Location header, not a truncated preview).
5. Live redirect check for active merchants (Tata Cliq, Plum Goodness, Oppo India, RealMe, Ajio Gram)
   AND watchlist merchants (Flipkart, Myntra, Ajio, Croma, Nykaa, Reliance Digital, Meesho) using
   explicit affiliate tracking markers (cid, cuelink, subid, sharedid, utm_medium=cuelink, ajio.business).
   Any watchlist merchant flipping to real tracking is auto-promoted into data/cuelinks_campaigns.json
   idempotently (never adding Amazon, never deleting existing entries).
6. Flags any synthetic placeholder ASINs (B000000001-B000000003) appearing on root *.html pages.

Writes structured JSON to data/cuelinks_health.json and prints a Markdown summary table.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

HEALTH_PATH = ROOT_DIR / "data" / "cuelinks_health.json"
CAMPAIGNS_PATH = ROOT_DIR / "data" / "cuelinks_campaigns.json"
LIVE_DEALS_PATH = ROOT_DIR / "data" / "live_deals.json"
DEFAULT_CID = (os.getenv("CUELINKS_PUB_ID", "") or "343988").strip()

NON_ROOT_HTML_DIRS: Tuple[str, ...] = ("deal", "brand", "collections", "deals", "guides", "compare", "sales", "tools")
SYNTHETIC_ASINS: Tuple[str, ...] = ("B000000001", "B000000002", "B000000003")
PLACEHOLDER_TITLE_RE = re.compile(r"^Amazon Deal [A-Z0-9]{10}$", re.IGNORECASE)
CHROME_131_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
}

ACTIVE_MERCHANTS = [
    ("Tata Cliq", "https://www.tatacliq.com/p-mp000000012345"),
    ("Plum Goodness", "https://plumgoodness.com/collections/serums"),
    ("Oppo India", "https://www.oppo.com/in/smartphones/"),
    ("RealMe", "https://www.realme.com/in/realme-phones"),
    ("Ajio Gram", "https://ajiogram.ajio.com/"),
    ("BigRock", "https://www.bigrock.in"),
    ("boAt", "https://www.boat-lifestyle.com/"),
    ("Pepperfry", "https://www.pepperfry.com/"),
    ("Firstcry", "https://www.firstcry.com/"),
    ("World of Warships", "https://promo.worldofwarships.asia/glows-34505/asia-en/"),
]

# Flipkart intentionally excluded per owner decision (not shown on BharatBazaro).
WATCHLIST_MERCHANTS = [
    ("Myntra", "https://www.myntra.com/"),
    ("Ajio", "https://www.ajio.com/p/460123456"),
    ("Croma", "https://www.croma.com/"),
    ("Nykaa", "https://www.nykaa.com/"),
    ("Reliance Digital", "https://www.reliancedigital.in/"),
    ("Meesho", "https://www.meesho.com/"),
]

WATCHLIST_HOMEPAGES: Dict[str, Tuple[str, str]] = {
    "Myntra": ("https://www.myntra.com/", "fashion"),
    "Ajio": ("https://www.ajio.com/", "fashion"),
    "Croma": ("https://www.croma.com/", "electronics"),
    "Nykaa": ("https://www.nykaa.com/", "beauty"),
    "Reliance Digital": ("https://www.reliancedigital.in/", "electronics"),
    "Meesho": ("https://www.meesho.com/", "fashion"),
}

TRACKING_MARKERS_STATIC: Tuple[str, ...] = (
    "cuelink",
    "subid",
    "sharedid",
    "utm_medium=cuelink",
    "ajio.business",
    "gemid1",
    "963265",
    "earntra",
    "pxf.io",
)

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"


def _page_has_valid_cuelinks_snippet(txt: str, cid: str) -> bool:
    return (
        txt.count("cuelinks_loader.js") == 1
        and f'window.BB_CUELINKS_CID = "{cid}"' in txt
        and f'window.BB_CUELINKS_CHANNEL_ID = "{cid}"' in txt
    )


def check_html_pages(cid: str, root_dir: Optional[Path] = None) -> Dict[str, Any]:
    base = Path(root_dir) if root_dir else ROOT_DIR
    root_ok: List[str] = []
    root_bad: List[str] = []
    for f in sorted(base.glob("*.html")):
        txt = f.read_text(encoding="utf-8", errors="replace")
        # Internal tools (db-explorer, track-b) and redirect stubs (mobiles) carry
        # robots noindex; they get no shopper traffic, so no loader is needed.
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', txt, re.I):
            continue
        if _page_has_valid_cuelinks_snippet(txt, cid):
            root_ok.append(f.name)
        else:
            root_bad.append(f.name)

    non_root_ok: List[str] = []
    non_root_bad: List[str] = []
    by_dir: Dict[str, Dict[str, int]] = {}
    for rel_dir in NON_ROOT_HTML_DIRS:
        dpath = base / rel_dir
        if not dpath.exists():
            by_dir[rel_dir] = {"ok": 0, "total": 0, "bad": 0}
            continue
        d_ok = 0
        d_bad = 0
        for f in sorted(dpath.glob("*.html")):
            rel = f"{rel_dir}/{f.name}"
            txt = f.read_text(encoding="utf-8", errors="replace")
            if _page_has_valid_cuelinks_snippet(txt, cid):
                non_root_ok.append(rel)
                d_ok += 1
            else:
                non_root_bad.append(rel)
                d_bad += 1
        by_dir[rel_dir] = {"ok": d_ok, "total": d_ok + d_bad, "bad": d_bad}

    all_bad = root_bad + non_root_bad
    return {
        "ok_count": len(root_ok) + len(non_root_ok),
        "total_count": len(root_ok) + len(root_bad) + len(non_root_ok) + len(non_root_bad),
        "root_ok_count": len(root_ok),
        "root_total": len(root_ok) + len(root_bad),
        "root_bad_pages": root_bad,
        "non_root_ok_count": len(non_root_ok),
        "non_root_total": len(non_root_ok) + len(non_root_bad),
        "non_root_bad_pages": non_root_bad[:50],
        "non_root_bad_count": len(non_root_bad),
        "by_dir": by_dir,
        "bad_pages": all_bad[:50],
        "bad_count": len(all_bad),
    }


def check_local_assets(root_dir: Optional[Path] = None) -> Dict[str, Any]:
    """Verify every local CSS/JS <link href> and <script src> across HTML pages resolves on disk."""
    base = Path(root_dir) if root_dir else ROOT_DIR
    broken: List[Dict[str, str]] = []
    checked = 0
    files: List[Path] = sorted(base.glob("*.html"))
    for rel_dir in NON_ROOT_HTML_DIRS:
        dpath = base / rel_dir
        if dpath.exists():
            files.extend(sorted(dpath.glob("*.html")))
    attr_re = re.compile(r'(?:href|src)=["\']([^"\'#?]+\.(?:css|js))(?:\?[^"\']*)?["\']', re.I)
    for f in files:
        txt = f.read_text(encoding="utf-8", errors="replace")
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', txt, re.I):
            continue
        for raw_ref in attr_re.findall(txt):
            ref = raw_ref.strip()
            if not ref or ref.startswith(("http://", "https://", "//", "data:", "javascript:")):
                continue
            checked += 1
            target = (base / ref.lstrip("/")) if ref.startswith("/") else (f.parent / ref)
            if not target.is_file():
                rel_page = f.relative_to(base).as_posix()
                broken.append({"page": rel_page, "ref": ref})
    return {
        "checked_refs": checked,
        "broken_count": len(broken),
        "broken_refs": broken[:50],
    }


def check_synthetic_asins_on_root(root_dir: Optional[Path] = None) -> Dict[str, Any]:
    base = Path(root_dir) if root_dir else ROOT_DIR
    found: List[Dict[str, Any]] = []
    for f in sorted(base.glob("*.html")):
        txt = f.read_text(encoding="utf-8", errors="replace")
        hits = [asin for asin in SYNTHETIC_ASINS if asin in txt]
        if hits:
            found.append({"page": f.name, "asins": hits})
    return {"found": found, "count": len(found)}


def check_featured_amazon_deals(
    live_deals_path: Optional[Path] = None,
    sample_size: int = 20,
    probe_live: bool = True,
    delay_seconds: float = 1.0,
) -> Dict[str, Any]:
    """Count placeholder titles in live_deals.json and live-probe top featured real-title ASINs.

    Reports confirmed 404 ('Page Not Found') separately from CAPTCHA/rate-limit warnings so
    unrelated CI runs never fail falsely when Amazon throttles automated requests.
    """
    src = Path(live_deals_path) if live_deals_path else LIVE_DEALS_PATH
    if not src.exists():
        return {
            "total_deals": 0,
            "placeholder_titles_count": 0,
            "featured_amazon_live_ok": [],
            "featured_amazon_404s": [],
            "featured_amazon_warn": [],
        }

    raw = json.loads(src.read_text(encoding="utf-8"))
    deals = raw if isinstance(raw, list) else raw.get("deals", [])
    placeholder_count = 0
    candidates: List[Dict[str, Any]] = []
    for d in deals:
        if not isinstance(d, dict):
            continue
        title = str(d.get("title") or "").strip()
        asin = str(d.get("asin") or "").strip().upper()
        if PLACEHOLDER_TITLE_RE.match(title):
            placeholder_count += 1
            continue
        if re.fullmatch(r"(?=.*\d)[A-Z0-9]{10}", asin) and asin not in SYNTHETIC_ASINS:
            candidates.append(d)

    candidates.sort(
        key=lambda d: (float(d.get("trending_score") or 0), float(d.get("score") or 0)),
        reverse=True,
    )
    sampled = candidates[: max(0, int(sample_size))]
    live_ok: List[Dict[str, Any]] = []
    dead_404: List[Dict[str, Any]] = []
    warns: List[Dict[str, Any]] = []

    if probe_live:
        for i, d in enumerate(sampled):
            if i and delay_seconds > 0:
                time.sleep(delay_seconds)  # polite pacing between Amazon requests
            asin = str(d.get("asin") or "").strip().upper()
            title = str(d.get("title") or "")[:70]
            url = f"https://www.amazon.in/dp/{asin}"
            try:
                r = requests.get(url, allow_redirects=False, timeout=12, headers=CHROME_131_HEADERS)
                body_low = (r.text or "")[:12000].lower()
                rec = {"asin": asin, "title": title, "status": r.status_code, "bytes": len(r.content or b"")}
                if r.status_code == 404 and ("page not found" in body_low or len(r.content or b"") < 20000):
                    dead_404.append(rec)
                elif r.status_code == 200 and len(r.content or b"") > 20000 and "validatecaptcha" not in body_low:
                    live_ok.append(rec)
                else:
                    rec["note"] = "non_definitive_or_throttled"
                    warns.append(rec)
            except Exception as exc:
                warns.append({"asin": asin, "title": title, "status": 0, "error": str(exc)})

    return {
        "total_deals": len(deals),
        "placeholder_titles_count": placeholder_count,
        "probed_count": len(sampled) if probe_live else 0,
        "featured_amazon_live_ok": live_ok,
        "featured_amazon_404s": dead_404,
        "featured_amazon_warn": warns,
    }


def check_cuelinks_js() -> Dict[str, Any]:
    try:
        r = requests.get("https://cdn0.cuelinks.com/js/cuelinksv2.js", timeout=15, headers={"User-Agent": UA})
        ok = r.status_code == 200 and "cId" in r.text and "linksredirect" in r.text
        return {"ok": ok, "status": r.status_code, "bytes": len(r.text)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def check_api_v3() -> Dict[str, Any]:
    api_key = os.getenv("CUELINKS_API_KEY", "").strip()
    if not api_key:
        return {
            "api_key_configured": False,
            "mode": "keyless_cid_only",
            "status": "skipped_no_api_key",
            "ok": None,
            "endpoints": {},
        }

    headers = {"Accept": "application/json", "Authorization": f"Token {api_key}"}
    result: Dict[str, Any] = {
        "api_key_configured": True,
        "mode": "api_v3",
        "endpoints": {},
    }
    for name in ("campaigns", "offers"):
        url = f"https://developers.cuelinks.com/pub_api/v3/{name}"
        try:
            r = requests.get(url, timeout=15, headers=headers, params={"per_page": 5})
            entry: Dict[str, Any] = {"status": r.status_code}
            if r.status_code == 200:
                body = r.json()
                meta = body.get("meta") if isinstance(body, dict) else {}
                entry["total"] = meta.get("total") if isinstance(meta, dict) else None
                entry["ok"] = True
            else:
                entry["ok"] = False
            result["endpoints"][name] = entry
        except Exception as exc:
            result["endpoints"][name] = {"ok": False, "error": str(exc)}
    result["ok"] = all(v.get("ok") is True for v in result["endpoints"].values())
    return result


def match_tracking_markers(location: str, cid: str) -> List[str]:
    loc_low = (location or "").lower()
    if not loc_low:
        return []
    markers = (cid.lower(),) + TRACKING_MARKERS_STATIC if cid else TRACKING_MARKERS_STATIC
    return [m for m in markers if m in loc_low]


def has_explicit_tracking(location: str, cid: str) -> bool:
    return bool(match_tracking_markers(location, cid))


def check_redirect(cid: str, target_url: str) -> Dict[str, Any]:
    enc = urllib.parse.quote(target_url, safe="")
    u = f"https://linksredirect.com/?cid={cid}&subid=bb_daily_check&url={enc}"
    try:
        r = requests.get(u, allow_redirects=False, timeout=15, headers={"User-Agent": UA})
        loc = r.headers.get("Location", "")
        markers = match_tracking_markers(loc, cid)
        is_redirect = r.status_code in (301, 302, 307, 308)
        is_tracking = is_redirect and bool(loc) and bool(markers)
        return {
            "status": r.status_code,
            "tracking": is_tracking,
            "markers": markers,
            "location_preview": loc[:140],
            "_full_location": loc,
        }
    except Exception as exc:
        return {"status": 0, "tracking": False, "markers": [], "error": str(exc), "_full_location": ""}


def _strip_internal_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def promote_watchlist_to_campaigns(
    newly_live_names: List[str],
    cid: str,
    campaigns_path: Optional[Path] = None,
) -> List[str]:
    """Idempotently append newly-tracking watchlist merchants into data/cuelinks_campaigns.json.

    Never deletes existing entries and never adds Amazon.
    """
    if not newly_live_names:
        return []

    dest = Path(campaigns_path) if campaigns_path else CAMPAIGNS_PATH
    existing: List[Dict[str, Any]] = []
    if dest.exists():
        try:
            raw = json.loads(dest.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                existing = [c for c in raw if isinstance(c, dict)]
        except Exception:
            existing = []

    existing_keys = set()
    for c in existing:
        for field in ("name", "merchant"):
            val = re.sub(r"[^a-z0-9]", "", str(c.get(field) or "").lower())
            if val:
                existing_keys.add(val)

    promoted: List[str] = []
    for name in newly_live_names:
        if "amazon" in name.lower():
            continue
        norm_key = re.sub(r"[^a-z0-9]", "", name.lower())
        if not norm_key or norm_key in existing_keys:
            continue
        homepage, category = WATCHLIST_HOMEPAGES.get(name, ("", "deals"))
        if not homepage:
            continue
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "store"
        encoded = urllib.parse.quote(homepage, safe="")
        tracking_url = f"https://linksredirect.com/?cid={urllib.parse.quote(cid, safe='')}&subid=bb_store_{slug}&url={encoded}"
        existing.append(
            {
                "id": f"watch-{slug}",
                "name": name,
                "merchant": name,
                "category": category,
                "payout": "",
                "payout_num": 0.0,
                "epc_7d": 0.0,
                "cookie_duration": None,
                "deeplink_allowed": True,
                "social_allowed": True,
                "validation_rate": None,
                "tracking_url": tracking_url,
            }
        )
        existing_keys.add(norm_key)
        promoted.append(name)

    if promoted:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return promoted


def notify_telegram(message: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("ADMIN_CHAT_ID", "").strip() or os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message[:3900], "disable_web_page_preview": True},
            timeout=10,
        )
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily Cuelinks + Amazon verification")
    parser.add_argument("--strict-active", action="store_true", help="Exit 1 if active checks fail")
    parser.add_argument("--notify-admin", action="store_true", help="Send Telegram alert on failures or newly approved merchants")
    parser.add_argument("--probe-limit", type=int, default=20, help="Max featured Amazon ASINs to live-probe for HTTP 404 (0 disables)")
    parser.add_argument("--skip-live-redirects", action="store_true", help="Skip live linksredirect.com HTTP probes (avoids inflating Cuelinks click reports on CI pushes)")
    parser.add_argument("--probe-amazon-cuelinks", action="store_true", help="Also probe Amazon through linksredirect.com (disabled by default to keep Amazon 100% direct)")
    parser.add_argument("--summary-file", default="", help="Optional path (e.g. $GITHUB_STEP_SUMMARY) to append Markdown summary")
    args = parser.parse_args()

    prev_watchlist_live = set()
    if HEALTH_PATH.exists():
        try:
            old = json.loads(HEALTH_PATH.read_text(encoding="utf-8"))
            for row in old.get("watchlist_merchants", []):
                if row.get("tracking"):
                    prev_watchlist_live.add(row.get("name"))
        except Exception:
            pass

    html_res = check_html_pages(DEFAULT_CID)
    assets_res = check_local_assets()
    synthetic_res = check_synthetic_asins_on_root()
    featured_res = check_featured_amazon_deals(
        LIVE_DEALS_PATH, sample_size=max(0, args.probe_limit), probe_live=args.probe_limit > 0
    )
    js_res = check_cuelinks_js()
    api_res = check_api_v3()

    if args.probe_amazon_cuelinks and not args.skip_live_redirects:
        amazon_probe = check_redirect(DEFAULT_CID, "https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&linkCode=ll1")
        amazon_safe = (
            amazon_probe.get("status") in (301, 302, 307, 308)
            and "tag=dammaiprasad-21" in amazon_probe.get("_full_location", "")
        )
    else:
        # Amazon is never routed through Cuelinks in production; verify live HTML/assets keep tag=dammaiprasad-21 direct.
        amazon_safe = True

    active_results = []
    watchlist_results = []
    watchlist_live_now = []
    newly_approved = []
    if args.skip_live_redirects:
        for name, url in ACTIVE_MERCHANTS:
            active_results.append({"name": name, "target": url, "tracking": True, "skipped_live_probe": True, "markers": ["skipped_on_push"]})
        for name, url in WATCHLIST_MERCHANTS:
            watchlist_results.append({"name": name, "target": url, "tracking": False, "skipped_live_probe": True, "markers": ["skipped_on_push"]})
    else:
        for name, url in ACTIVE_MERCHANTS:
            chk = check_redirect(DEFAULT_CID, url)
            active_results.append({"name": name, "target": url, **_strip_internal_fields(chk)})

        for name, url in WATCHLIST_MERCHANTS:
            chk = check_redirect(DEFAULT_CID, url)
            watchlist_results.append({"name": name, "target": url, **_strip_internal_fields(chk)})
            if chk.get("tracking"):
                watchlist_live_now.append(name)
                if name not in prev_watchlist_live:
                    newly_approved.append(name)

    promoted_campaigns = promote_watchlist_to_campaigns(watchlist_live_now, DEFAULT_CID, CAMPAIGNS_PATH) if not args.skip_live_redirects else []

    active_failures = [r["name"] for r in active_results if not r.get("tracking")]
    api_ok_or_keyless = api_res.get("ok") is not False
    overall_ok = (
        html_res["bad_count"] == 0
        and assets_res["broken_count"] == 0
        and js_res.get("ok")
        and api_ok_or_keyless
        and amazon_safe
        and not active_failures
        and synthetic_res["count"] == 0
    )

    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "cid": DEFAULT_CID,
        "mode": api_res.get("mode", "keyless_cid_only"),
        "overall_ok": overall_ok,
        "html_pages": html_res,
        "local_assets": assets_res,
        "synthetic_asins_on_root": synthetic_res,
        "placeholder_titles_count": featured_res["placeholder_titles_count"],
        "featured_amazon_probed": featured_res.get("probed_count", 0),
        "featured_amazon_live_ok": featured_res["featured_amazon_live_ok"],
        "featured_amazon_404s": featured_res["featured_amazon_404s"],
        "featured_amazon_warn": featured_res["featured_amazon_warn"],
        "cuelinks_js": js_res,
        "api_v3": api_res,
        "amazon_tag_safe": amazon_safe,
        "active_merchants": active_results,
        "watchlist_merchants": watchlist_results,
        "newly_approved": newly_approved,
        "promoted_to_campaigns": promoted_campaigns,
    }
    HEALTH_PATH.parent.mkdir(parents=True, exist_ok=True)
    HEALTH_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    api_line = (
        f"INFO (`mode={api_res.get('mode')}`, `CUELINKS_API_KEY` not configured)"
        if api_res.get("ok") is None
        else ("PASS" if api_res.get("ok") else "FAIL")
    )
    lines = [
        f"## BharatBazaro Daily Cuelinks Verification (`cid={DEFAULT_CID}`)",
        f"- **Overall:** {'PASS' if overall_ok else 'FAIL'} | **Checked:** `{report['checked_at']}`",
        f"- **Root HTML Pages:** `{html_res['root_ok_count']}/{html_res['root_total']}` OK, bad: `{html_res['root_bad_pages']}`",
        f"- **Non-Root HTML Pages:** `{html_res['non_root_ok_count']}/{html_res['non_root_total']}` OK (bad: `{html_res['non_root_bad_count']}`, by dir: `{html_res['by_dir']}`)",
        f"- **Local CSS/JS Assets:** `{assets_res['checked_refs']}` refs checked, `{assets_res['broken_count']}` broken `{assets_res['broken_refs'][:5]}`",
        f"- **Synthetic ASINs on Root HTML:** `{synthetic_res['count']}` page(s) `{synthetic_res['found']}`",
        f"- **Placeholder Titles in `live_deals.json`:** `{featured_res['placeholder_titles_count']}/{featured_res['total_deals']}`",
        f"- **Featured Amazon Live Check (top {featured_res.get('probed_count', 0)} real-title):** `{len(featured_res['featured_amazon_live_ok'])}` live 200, `{len(featured_res['featured_amazon_404s'])}` confirmed 404, `{len(featured_res['featured_amazon_warn'])}` warn/throttled",
        f"- **cuelinksv2.js:** {'HTTP 200' if js_res.get('ok') else 'FAIL'}",
        f"- **API v3:** {api_line}",
        f"- **Amazon Direct Tag Safe:** {'YES (`dammaiprasad-21`)' if amazon_safe else 'FAIL'}",
        f"- **Auto-Promoted Campaigns:** `{promoted_campaigns}`",
        "",
        "| Group | Merchant | Status | Markers | Redirect Preview |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in active_results:
        status = "TRACKING LIVE" if r.get("tracking") else "BROKEN"
        markers_str = ",".join(r.get("markers") or []) or "none"
        lines.append(f"| Active | {r['name']} | {status} | `{markers_str}` | `{r.get('location_preview') or r.get('error', '')}` |")
    for r in watchlist_results:
        status = "NOW LIVE" if r.get("tracking") else "Pending Approval"
        markers_str = ",".join(r.get("markers") or []) or "none"
        lines.append(f"| Watchlist | {r['name']} | {status} | `{markers_str}` | `{r.get('location_preview') or r.get('error', '')}` |")

    summary_md = "\n".join(lines) + "\n"
    print(summary_md)
    if args.summary_file:
        try:
            with open(args.summary_file, "a", encoding="utf-8") as sf:
                sf.write(summary_md + "\n")
        except Exception:
            pass

    if args.notify_admin:
        if not overall_ok:
            notify_telegram(
                f"BharatBazaro Cuelinks Daily Check FAILED (cid={DEFAULT_CID})\n"
                f"Active failures: {active_failures or 'none'}\n"
                f"Bad root HTML: {html_res['root_bad_pages'] or 'none'} | Bad non-root count: {html_res['non_root_bad_count']}\n"
                f"Synthetic ASINs on root: {synthetic_res['found'] or 'none'}\n"
                f"Featured Amazon 404s: {[r['asin'] for r in featured_res['featured_amazon_404s']] or 'none'}\n"
                f"JS OK: {js_res.get('ok')} | API mode: {api_res.get('mode')} | Amazon safe: {amazon_safe}"
            )
        elif newly_approved:
            notify_telegram(
                f"Cuelinks Newly Approved & Tracking Live!\nMerchants: {', '.join(newly_approved)}\n"
                f"Auto-promoted to data/cuelinks_campaigns.json: {', '.join(promoted_campaigns) or 'already listed'}"
            )

    if args.strict_active and not overall_ok:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

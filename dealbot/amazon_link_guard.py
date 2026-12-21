"""Amazon.in Link Validation & Safe Fallback Guard (amazon_link_guard.py).

Ensures:
1. No LLM or pipeline ever emits an unverified, hallucinated, or 404 Amazon.in /dp/<ASIN> URL.
2. Each https://www.amazon.in/dp/<ASIN> URL is verified to return HTTP 200 and NOT contain
   soft-404 markers ("not a functioning page" or "Looking for something?").
3. Whenever an ASIN fails validation or is missing, automatically falls back to a tagged
   Amazon.in search URL:
   https://www.amazon.in/s?k=<url-encoded product title>&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=<subtag>
4. Non-destructive scanning and repair of JSON deal payloads and SQLite databases.
"""
from __future__ import annotations

import concurrent.futures
import html as html_lib
import json
import logging
import os
import re
import sqlite3
import time
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import requests

logger = logging.getLogger("dealbot.amazon_link_guard")

DEFAULT_AFFILIATE_TAG = "dammaiprasad-21"

BROKEN_PAGE_MARKERS: Tuple[str, ...] = (
    "not a functioning page",
    "looking for something?",
)

CAPTCHA_MARKERS: Tuple[str, ...] = (
    "validatecaptcha",
    "type the characters you see in this image",
    "enter the characters you see below",
    "api-services-support@amazon.com",
)

DESKTOP_HEADERS: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    "Upgrade-Insecure-Requests": "1",
    "Cookie": "i18n-prefs=INR; lc-acbin=en_IN",
}

MOBILE_HEADERS: Dict[str, str] = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cookie": "i18n-prefs=INR; lc-acbin=en_IN",
}

_ASIN_PATH_RE = re.compile(
    r"/(?:dp|gp/product|gp/aw/d|exec/obidos/ASIN|d)/([A-Z0-9]{10})(?:[/?#]|$)",
    re.IGNORECASE,
)
_ASIN_VALID_RE = re.compile(r"^[A-Z0-9]{10}$")
_PLACEHOLDER_ASINS = {"B0UNKNOWN0", "B000000000"}

# Process-local TTL cache: asin -> (LinkCheckResult, expires_at_monotonic)
_VALIDATION_CACHE: Dict[str, Tuple["LinkCheckResult", float]] = {}
DEFAULT_CACHE_TTL_SECONDS = 3600


@dataclass
class LinkCheckResult:
    asin: Optional[str]
    url: str
    valid: bool
    status_code: Optional[int]
    reason: str
    checked_url: str = ""


def get_affiliate_tag(explicit_tag: Optional[str] = None) -> str:
    if explicit_tag and explicit_tag.strip():
        return explicit_tag.strip()
    return (
        os.getenv("AMAZON_AFFILIATE_TAG")
        or os.getenv("AMAZON_PARTNER_TAG")
        or os.getenv("AMAZON_TAG")
        or DEFAULT_AFFILIATE_TAG
    ).strip() or DEFAULT_AFFILIATE_TAG


def is_valid_asin(asin: Optional[str]) -> bool:
    """Return True if asin is a syntactically valid 10-character Amazon ASIN (not a placeholder or word)."""
    if not asin or not isinstance(asin, str):
        return False
    cleaned = asin.strip().upper()
    if cleaned in _PLACEHOLDER_ASINS:
        return False
    if not _ASIN_VALID_RE.match(cleaned):
        return False
    if not any(ch.isdigit() for ch in cleaned):
        return False
    return True


def extract_asin(value: Optional[str]) -> Optional[str]:
    """Extract a syntactically valid 10-char Amazon ASIN from a URL or raw ASIN string."""
    if not value or not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None

    if is_valid_asin(raw):
        return raw.upper()

    m_path = _ASIN_PATH_RE.search(raw)
    if m_path:
        cand = m_path.group(1).upper()
        if is_valid_asin(cand):
            return cand

    try:
        parsed = urllib.parse.urlparse(raw)
        qs = urllib.parse.parse_qs(parsed.query)
        for q_asin in qs.get("asin", []):
            if is_valid_asin(q_asin):
                return q_asin.strip().upper()
    except Exception:
        pass

    return None


def clean_search_query(title: Optional[str]) -> str:
    """Normalize a product title into a clean Amazon.in search query."""
    if not title or not isinstance(title, str):
        return "Amazon India Deals"
    text = html_lib.unescape(title).strip()
    # Strip placeholder titles like 'Amazon Deal B0XXXXXX' or 'Amazon Deal (B0XXXXXX)'
    if re.fullmatch(r"(?:Trending\s+)?Amazon\s+Deal(?:\s*\(?[A-Z0-9]{10}\)?)?", text, re.IGNORECASE):
        return "Amazon India Deals"
    # Strip leading promo brackets like [ICICI CC], [Loot], etc.
    while True:
        m = re.match(r"^(?:\[[^\]]*\]|\([^\)]*\)|\{[^\}]*\})\s*", text)
        if m:
            text = text[m.end():].strip()
        else:
            break
    text = re.sub(
        r"^(?:deal|loot|hot\s+deal|steal\s+deal|special\s+deal|offer)\s*[:\-]\s*",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    # Remove trailing noise such as '- Amazon' or 'Rs. 999'
    text = re.sub(r"\s*-\s*Amazon(?:\.in)?\s*$", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) < 3:
        return "Amazon India Deals"
    return text[:140]


def build_amazon_dp_url(
    asin: str,
    tag: Optional[str] = None,
    subtag: Optional[str] = "bb-grid",
) -> str:
    """Build a canonical Amazon.in /dp/<ASIN> affiliate URL."""
    clean_asin = str(asin).strip().upper()
    aff_tag = get_affiliate_tag(tag)
    base = f"https://www.amazon.in/dp/{clean_asin}?tag={urllib.parse.quote(aff_tag)}&linkCode=ll1"
    if subtag:
        clean_sub = re.sub(r"[^a-zA-Z0-9_\-]", "", str(subtag))[:50]
        if clean_sub:
            base += f"&ascsubtag={urllib.parse.quote(clean_sub)}"
    return base


def build_amazon_search_url(
    title: Optional[str],
    tag: Optional[str] = None,
    subtag: Optional[str] = "bb-fallback",
) -> str:
    """Build the canonical tagged Amazon.in search fallback URL."""
    aff_tag = get_affiliate_tag(tag)
    clean_sub = re.sub(r"[^a-zA-Z0-9_\-]", "", str(subtag or "bb-fallback"))[:50] or "bb-fallback"
    query = clean_search_query(title)
    encoded_q = urllib.parse.quote_plus(query)
    return (
        f"https://www.amazon.in/s?k={encoded_q}"
        f"&tag={urllib.parse.quote(aff_tag)}&linkCode=ll1&ascsubtag={urllib.parse.quote(clean_sub)}"
    )


def _has_broken_marker(body: str) -> bool:
    low = (body or "")[:120000].lower()
    return any(marker in low for marker in BROKEN_PAGE_MARKERS)


def _has_captcha_marker(body: str) -> bool:
    low = (body or "")[:80000].lower()
    return any(marker in low for marker in CAPTCHA_MARKERS)


def validate_amazon_dp_url(
    asin_or_url: Optional[str],
    timeout: float = 8.0,
    session: Optional[requests.Session] = None,
    allow_mobile_fallback: bool = True,
    fail_closed_on_block: bool = True,
    cache: Optional[Dict[str, LinkCheckResult]] = None,
    use_global_cache: bool = True,
    cache_ttl_seconds: int = DEFAULT_CACHE_TTL_SECONDS,
) -> LinkCheckResult:
    """Verify https://www.amazon.in/dp/<ASIN> returns HTTP 200 without soft-404 markers.

    Checks:
    - HTTP status == 200
    - Body does NOT contain "not a functioning page" or "Looking for something?"
    """
    asin = extract_asin(asin_or_url)
    if not asin:
        reason = "missing_asin" if not asin_or_url else "invalid_asin"
        return LinkCheckResult(asin=None, url="", valid=False, status_code=None, reason=reason, checked_url="")

    if cache is not None and asin in cache:
        return cache[asin]

    if use_global_cache and session is None and asin in _VALIDATION_CACHE:
        cached_res, expires_at = _VALIDATION_CACHE[asin]
        if expires_at > time.monotonic():
            return cached_res
        del _VALIDATION_CACHE[asin]

    dp_url = f"https://www.amazon.in/dp/{asin}"
    requester = session or requests

    def _store_and_return(res: LinkCheckResult) -> LinkCheckResult:
        if cache is not None:
            cache[asin] = res
        if use_global_cache and session is None and res.reason in ("ok", "http_404", "http_410", "soft_404"):
            _VALIDATION_CACHE[asin] = (res, time.monotonic() + cache_ttl_seconds)
        return res

    try:
        resp = requester.get(dp_url, headers=DESKTOP_HEADERS, timeout=timeout, allow_redirects=True)
        status = getattr(resp, "status_code", None)
        body = getattr(resp, "text", "") or ""

        if status == 200:
            if _has_broken_marker(body):
                return _store_and_return(
                    LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=200, reason="soft_404", checked_url=dp_url)
                )
            if not _has_captcha_marker(body):
                return _store_and_return(
                    LinkCheckResult(asin=asin, url=dp_url, valid=True, status_code=200, reason="ok", checked_url=dp_url)
                )
            # Desktop returned CAPTCHA interstitial; optionally probe mobile endpoint
            if allow_mobile_fallback:
                mob_url = f"https://www.amazon.in/gp/aw/d/{asin}"
                try:
                    mob_resp = requester.get(mob_url, headers=MOBILE_HEADERS, timeout=timeout, allow_redirects=True)
                    mob_status = getattr(mob_resp, "status_code", None)
                    mob_body = getattr(mob_resp, "text", "") or ""
                    if mob_status in (404, 410):
                        return _store_and_return(
                            LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=mob_status, reason=f"http_{mob_status}", checked_url=mob_url)
                        )
                    if mob_status == 200:
                        if _has_broken_marker(mob_body):
                            return _store_and_return(
                                LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=200, reason="soft_404", checked_url=mob_url)
                            )
                        if not _has_captcha_marker(mob_body):
                            return _store_and_return(
                                LinkCheckResult(asin=asin, url=dp_url, valid=True, status_code=200, reason="ok", checked_url=mob_url)
                            )
                except requests.RequestException:
                    pass
            return _store_and_return(
                LinkCheckResult(
                    asin=asin,
                    url=dp_url,
                    valid=(not fail_closed_on_block),
                    status_code=200,
                    reason="captcha_blocked",
                    checked_url=dp_url,
                )
            )

        if status in (404, 410):
            return _store_and_return(
                LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=status, reason=f"http_{status}", checked_url=dp_url)
            )

        if status in (403, 429, 503) and allow_mobile_fallback:
            mob_url = f"https://www.amazon.in/gp/aw/d/{asin}"
            try:
                mob_resp = requester.get(mob_url, headers=MOBILE_HEADERS, timeout=timeout, allow_redirects=True)
                mob_status = getattr(mob_resp, "status_code", None)
                mob_body = getattr(mob_resp, "text", "") or ""
                if mob_status in (404, 410):
                    return _store_and_return(
                        LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=mob_status, reason=f"http_{mob_status}", checked_url=mob_url)
                    )
                if mob_status == 200 and _has_broken_marker(mob_body):
                    return _store_and_return(
                        LinkCheckResult(asin=asin, url=dp_url, valid=False, status_code=200, reason="soft_404", checked_url=mob_url)
                    )
                if mob_status == 200 and not _has_captcha_marker(mob_body):
                    return _store_and_return(
                        LinkCheckResult(asin=asin, url=dp_url, valid=True, status_code=200, reason="ok", checked_url=mob_url)
                    )
            except requests.RequestException:
                pass

        return _store_and_return(
            LinkCheckResult(
                asin=asin,
                url=dp_url,
                valid=False if fail_closed_on_block else (status not in (404, 410)),
                status_code=status,
                reason=f"http_{status}",
                checked_url=dp_url,
            )
        )
    except requests.RequestException as exc:
        logger.debug("Link validation network error for %s: %s", dp_url, exc)
        return LinkCheckResult(
            asin=asin,
            url=dp_url,
            valid=(not fail_closed_on_block),
            status_code=None,
            reason="network_error",
            checked_url=dp_url,
        )


def guard_amazon_link(
    url_or_asin: Optional[str] = None,
    title: Optional[str] = None,
    subtag: str = "bb-grid",
    tag: Optional[str] = None,
    verify_live: bool = True,
    timeout: float = 8.0,
    session: Optional[requests.Session] = None,
    cache: Optional[Dict[str, LinkCheckResult]] = None,
    fail_closed_on_block: bool = True,
) -> Dict[str, Any]:
    """Validate an Amazon ASIN/URL and fall back to a tagged Amazon.in search URL if invalid/missing."""
    aff_tag = get_affiliate_tag(tag)

    # Preserve existing search fallback URLs cleanly with tag/linkCode/subtag enforced
    if isinstance(url_or_asin, str) and "amazon.in/s" in url_or_asin.lower():
        parsed = urllib.parse.urlparse(url_or_asin)
        qs = urllib.parse.parse_qs(parsed.query)
        q_title = (qs.get("k") or [None])[0] or title
        search_url = build_amazon_search_url(q_title, tag=aff_tag, subtag=subtag)
        return {
            "url": search_url,
            "asin": None,
            "is_valid_dp": False,
            "is_fallback": True,
            "reason": "existing_search_fallback",
            "status_code": None,
        }

    asin = extract_asin(url_or_asin)
    if not asin:
        search_url = build_amazon_search_url(title, tag=aff_tag, subtag=subtag)
        return {
            "url": search_url,
            "asin": None,
            "is_valid_dp": False,
            "is_fallback": True,
            "reason": "missing_or_invalid_asin",
            "status_code": None,
        }

    if verify_live:
        check = validate_amazon_dp_url(
            asin,
            timeout=timeout,
            session=session,
            fail_closed_on_block=fail_closed_on_block,
            cache=cache,
        )
        if not check.valid:
            search_url = build_amazon_search_url(title, tag=aff_tag, subtag=subtag)
            return {
                "url": search_url,
                "asin": asin,
                "is_valid_dp": False,
                "is_fallback": True,
                "reason": check.reason,
                "status_code": check.status_code,
            }

    return {
        "url": build_amazon_dp_url(asin, tag=aff_tag, subtag=subtag),
        "asin": asin,
        "is_valid_dp": True,
        "is_fallback": False,
        "reason": "ok" if verify_live else "format_ok",
        "status_code": 200 if verify_live else None,
    }


def resolve_deal_affiliate_url(
    deal_or_dict: Any,
    subtag: str = "bb-grid",
    tag: Optional[str] = None,
) -> str:
    """Offline-safe resolver used by exporters and SSG renderers.

    Never generates /dp/B0UNKNOWN0 or overwrites an existing search fallback URL.
    """
    if isinstance(deal_or_dict, dict):
        title = deal_or_dict.get("title")
        link_status = deal_or_dict.get("link_status")
        asin_verified = deal_or_dict.get("asin_verified")
        raw_aff = (
            deal_or_dict.get("affiliate_url")
            or deal_or_dict.get("base_affiliate_url")
            or deal_or_dict.get("url")
            or ""
        )
        raw_asin = deal_or_dict.get("asin")
    else:
        title = getattr(deal_or_dict, "title", None)
        link_status = getattr(deal_or_dict, "link_status", None)
        asin_verified = getattr(deal_or_dict, "asin_verified", None)
        raw_aff = getattr(deal_or_dict, "url", None) or ""
        raw_asin = extract_asin(raw_aff) or extract_asin(getattr(deal_or_dict, "id", None))

    if link_status == "fallback_search" or asin_verified is False:
        return build_amazon_search_url(title, tag=tag, subtag=subtag)

    if isinstance(raw_aff, str) and "amazon.in/s?" in raw_aff.lower():
        parsed = urllib.parse.urlparse(raw_aff)
        qs = urllib.parse.parse_qs(parsed.query)
        q_title = (qs.get("k") or [None])[0] or title
        return build_amazon_search_url(q_title, tag=tag, subtag=subtag)

    asin = extract_asin(raw_asin) or extract_asin(raw_aff)
    if not asin:
        return build_amazon_search_url(title, tag=tag, subtag=subtag)

    return build_amazon_dp_url(asin, tag=tag, subtag=subtag)


def is_broken_deal_record(record: Dict[str, Any]) -> bool:
    return record.get("link_status") == "fallback_search" or record.get("asin_verified") is False


def _replace_broken_dp_in_text(text: str, title: Optional[str], broken_asins: set[str], tag: str) -> Tuple[str, int]:
    """Replace broken https://www.amazon.in/dp/<ASIN>... links in HTML/caption strings."""
    if not text:
        return text, 0
    replaced = 0
    pattern = re.compile(
        r"https?://(?:www\.)?amazon\.in/(?:[^\"'\s<>]*/)?dp/([A-Z0-9]{10})(?:[^\"'\s<>]*)",
        re.IGNORECASE,
    )

    def _sub(match: re.Match[str]) -> str:
        nonlocal replaced
        full_url = match.group(0)
        asin = match.group(1).upper()
        if asin not in broken_asins and is_valid_asin(asin):
            return full_url
        subtag = "bb-telegram"
        m_sub = re.search(r"ascsubtag=([a-zA-Z0-9_\-]+)", full_url)
        if m_sub:
            subtag = m_sub.group(1)
        replaced += 1
        return build_amazon_search_url(title, tag=tag, subtag=subtag)

    new_text = pattern.sub(_sub, text)
    return new_text, replaced


def _extract_title_from_caption(caption: str, fallback_asin: str) -> str:
    if caption:
        for pat in (r"🏷️\s*<b>([^<]+)</b>", r"^<b>([^<]+)</b>", r"<b>([^<]{6,120})</b>"):
            m = re.search(pat, caption, re.MULTILINE)
            if m:
                cand = html_lib.unescape(m.group(1)).strip()
                if cand and not cand.lower().startswith(("loot", "deal", "amazon deal")):
                    return cand
    return f"Amazon {fallback_asin}"


def scan_and_repair_datasets(
    root_dir: Optional[Path] = None,
    timeout: float = 8.0,
    pace_seconds: float = 0.15,
    apply_changes: bool = True,
    session: Optional[requests.Session] = None,
    cache: Optional[Dict[str, LinkCheckResult]] = None,
    max_workers: int = 4,
) -> Dict[str, Any]:
    """Scan all existing deals in JSON payloads and SQLite DBs; replace broken /dp/<ASIN> links non-destructively."""
    root = Path(root_dir or Path(__file__).resolve().parent.parent)
    data_dir = root / "data"
    tag = get_affiliate_tag()
    check_cache: Dict[str, LinkCheckResult] = cache if cache is not None else {}

    # 1. Collect all unique ASINs across deals.json, live_deals.json, ai_briefing.json, deals.db, state.sqlite3
    deals_json_path = data_dir / "deals.json"
    live_deals_path = data_dir / "live_deals.json"
    ai_briefing_path = data_dir / "ai_briefing.json"
    db_paths = [p for p in (data_dir / "deals.db", data_dir / "state.sqlite3") if p.exists()]

    deals_json: List[Dict[str, Any]] = []
    if deals_json_path.exists():
        deals_json = json.loads(deals_json_path.read_text(encoding="utf-8"))

    live_deals: List[Dict[str, Any]] = []
    if live_deals_path.exists():
        live_deals = json.loads(live_deals_path.read_text(encoding="utf-8"))

    all_asins: List[str] = []
    seen_asins: set[str] = set()

    def _add_asin(raw_val: Optional[str]) -> None:
        a = extract_asin(raw_val)
        if a and a not in seen_asins:
            seen_asins.add(a)
            all_asins.append(a)

    for d in deals_json:
        _add_asin(d.get("asin"))
        _add_asin(d.get("url"))
        _add_asin(d.get("affiliate_url"))
    for d in live_deals:
        _add_asin(d.get("asin"))
        _add_asin(d.get("affiliate_url"))
        _add_asin(d.get("base_affiliate_url"))

    for db_p in db_paths:
        with sqlite3.connect(db_p, timeout=10.0) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "posted_deals" in tables:
                for row in conn.execute("SELECT deal_id, canonical_product_id, caption FROM posted_deals").fetchall():
                    deal_id, canon_id, caption = row
                    if isinstance(deal_id, str) and deal_id.startswith("amz-"):
                        _add_asin(deal_id[4:])
                    if isinstance(canon_id, str) and canon_id.startswith("amazon:"):
                        _add_asin(canon_id[7:])
                    if caption:
                        for m in re.findall(r"/dp/([A-Z0-9]{10})", caption, re.I):
                            _add_asin(m)
            if "live_deals" in tables:
                for row in conn.execute("SELECT canonical_id, affiliate_url FROM live_deals").fetchall():
                    _add_asin(str(row[0] or "").replace("amz-", "").replace("amazon:", ""))
                    _add_asin(row[1])

    # 2. Validate every unique ASIN (with warmed sessions & one retry pass for captcha_blocked)
    broken_asins: set[str] = set()
    verified_asins: set[str] = set()
    blocked_asins: set[str] = set()

    import threading
    _thread_local = threading.local()

    def _get_worker_session() -> requests.Session:
        if session is not None:
            return session
        sess = getattr(_thread_local, "sess", None)
        if sess is None:
            sess = requests.Session()
            try:
                sess.get("https://www.amazon.in/", headers=DESKTOP_HEADERS, timeout=timeout)
            except requests.RequestException:
                pass
            _thread_local.sess = sess
        return sess

    def _check_one(asin: str) -> LinkCheckResult:
        if asin in check_cache:
            return check_cache[asin]
        if pace_seconds > 0:
            time.sleep(pace_seconds)
        return validate_amazon_dp_url(
            asin,
            timeout=timeout,
            session=_get_worker_session(),
            allow_mobile_fallback=True,
            fail_closed_on_block=True,
            use_global_cache=False,
        )

    if session is not None or max_workers <= 1:
        results = [_check_one(a) for a in all_asins]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            results = list(pool.map(_check_one, all_asins))

        # Retry pass for captcha-blocked ASINs using a fresh warmed session
        retry_asins = [r.asin for r in results if r.asin and r.reason == "captcha_blocked"]
        if retry_asins:
            retry_sess = requests.Session()
            try:
                retry_sess.get("https://www.amazon.in/", headers=DESKTOP_HEADERS, timeout=timeout)
            except requests.RequestException:
                pass
            retried_map: Dict[str, LinkCheckResult] = {}
            for a in retry_asins:
                if pace_seconds > 0:
                    time.sleep(max(pace_seconds, 0.15))
                retried_map[a] = validate_amazon_dp_url(
                    a,
                    timeout=timeout,
                    session=retry_sess,
                    allow_mobile_fallback=True,
                    fail_closed_on_block=True,
                    use_global_cache=False,
                )
            results = [retried_map.get(r.asin or "", r) for r in results]

    for res in results:
        if res.asin:
            check_cache[res.asin] = res
        if res.valid and res.asin:
            verified_asins.add(res.asin)
        elif res.reason in ("captcha_blocked", "network_error") and res.asin:
            blocked_asins.add(res.asin)
        elif res.asin:
            broken_asins.add(res.asin)

    # 3. Repair JSON files non-destructively
    deals_json_fixed = 0
    for d in deals_json:
        raw_url = d.get("url") or d.get("affiliate_url") or ""
        asin = extract_asin(d.get("asin")) or extract_asin(raw_url)
        if not asin or asin in broken_asins:
            search_url = build_amazon_search_url(d.get("title"), tag=tag, subtag="bb-grid")
            if d.get("url") != search_url:
                d["url"] = search_url
                deals_json_fixed += 1
            if "affiliate_url" in d:
                d["affiliate_url"] = search_url
            d["link_status"] = "fallback_search"
            d["asin_verified"] = False
        elif asin in verified_asins:
            d["link_status"] = "verified_200"
            d["asin_verified"] = True

    live_deals_fixed = 0
    for d in live_deals:
        asin = extract_asin(d.get("asin")) or extract_asin(d.get("affiliate_url")) or extract_asin(d.get("base_affiliate_url"))
        if not asin or asin in broken_asins:
            title = d.get("title")
            changed = False
            url_fields = [
                ("base_affiliate_url", "bb-grid"),
                ("affiliate_url", "bb-grid"),
                ("affiliate_url_grid", "bb-grid"),
                ("affiliate_url_seo", "bb-seo"),
                ("affiliate_url_bazarai", "bb-bazarai"),
                ("affiliate_url_shorts", "bb-shorts"),
            ]
            for field_name, sub in url_fields:
                if field_name in d or field_name == "affiliate_url":
                    fallback = build_amazon_search_url(title, tag=tag, subtag=sub)
                    if d.get(field_name) != fallback:
                        d[field_name] = fallback
                        changed = True
            d["link_status"] = "fallback_search"
            d["asin_verified"] = False
            if changed:
                live_deals_fixed += 1
        elif asin in verified_asins:
            d["link_status"] = "verified_200"
            d["asin_verified"] = True

    ai_briefing_fixed = 0
    ai_briefing_data: Optional[Dict[str, Any]] = None
    if ai_briefing_path.exists():
        ai_briefing_data = json.loads(ai_briefing_path.read_text(encoding="utf-8"))
        for item in ai_briefing_data.get("top_loot_summary", []):
            if isinstance(item, dict):
                a = extract_asin(item.get("asin")) or extract_asin(item.get("affiliate_url"))
                if not a or a in broken_asins:
                    fb = build_amazon_search_url(item.get("title"), tag=tag, subtag="bb-bazarai")
                    if item.get("affiliate_url") != fb:
                        item["affiliate_url"] = fb
                        item["link_status"] = "fallback_search"
                        item["asin_verified"] = False
                        ai_briefing_fixed += 1
        for key in ("best_coupon_deal", "best_under_299", "best_tier1_deal"):
            obj = ai_briefing_data.get(key)
            if isinstance(obj, dict):
                a = extract_asin(obj.get("asin")) or extract_asin(obj.get("affiliate_url"))
                if not a or a in broken_asins:
                    fb = build_amazon_search_url(obj.get("title"), tag=tag, subtag="bb-bazarai")
                    if obj.get("affiliate_url") != fb:
                        obj["affiliate_url"] = fb
                        obj["link_status"] = "fallback_search"
                        obj["asin_verified"] = False
                        ai_briefing_fixed += 1

    # 4. Repair SQLite databases non-destructively (update broken URLs in captions/columns; never delete rows)
    db_rows_fixed: Dict[str, int] = {}
    for db_p in db_paths:
        fixed_in_db = 0
        with sqlite3.connect(db_p, timeout=10.0) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            if "posted_deals" in tables:
                rows = conn.execute("SELECT deal_id, canonical_product_id, caption FROM posted_deals").fetchall()
                for deal_id, canon_id, caption in rows:
                    if not caption or "/dp/" not in caption.lower():
                        continue
                    asin_guess = ""
                    if isinstance(deal_id, str) and deal_id.startswith("amz-"):
                        asin_guess = deal_id[4:].strip().upper()
                    elif isinstance(canon_id, str) and canon_id.startswith("amazon:"):
                        asin_guess = canon_id[7:].strip().upper()
                    title = _extract_title_from_caption(caption, asin_guess)
                    new_caption, n_rep = _replace_broken_dp_in_text(caption, title, broken_asins, tag)
                    if n_rep > 0 and new_caption != caption:
                        fixed_in_db += 1
                        if apply_changes:
                            conn.execute(
                                "UPDATE posted_deals SET caption = ? WHERE deal_id = ?",
                                (new_caption, deal_id),
                            )
            if "live_deals" in tables:
                rows = conn.execute("SELECT canonical_id, merchant, title, affiliate_url, web_subid FROM live_deals").fetchall()
                for canonical_id, merchant, title, aff_url, web_subid in rows:
                    a = extract_asin(aff_url) or extract_asin(str(canonical_id or "").replace("amz-", "").replace("amazon:", ""))
                    if not a or a in broken_asins:
                        fb = build_amazon_search_url(title, tag=tag, subtag=web_subid or "bb-grid")
                        if aff_url != fb:
                            fixed_in_db += 1
                            if apply_changes:
                                conn.execute(
                                    "UPDATE live_deals SET affiliate_url = ? WHERE canonical_id = ? AND merchant = ?",
                                    (fb, canonical_id, merchant),
                                )
            if apply_changes and fixed_in_db > 0:
                conn.commit()
        db_rows_fixed[db_p.name] = fixed_in_db

    if apply_changes:
        if deals_json_path.exists():
            deals_json_path.write_text(json.dumps(deals_json, indent=2, ensure_ascii=False), encoding="utf-8")
        if live_deals_path.exists():
            live_deals_path.write_text(json.dumps(live_deals, indent=2, ensure_ascii=False), encoding="utf-8")
        if ai_briefing_path.exists() and ai_briefing_data is not None:
            ai_briefing_path.write_text(json.dumps(ai_briefing_data, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "unique_asins_checked": len(all_asins),
        "verified_200_count": len(verified_asins),
        "broken_asins_count": len(broken_asins),
        "blocked_inconclusive_count": len(blocked_asins),
        "broken_asins": sorted(broken_asins),
        "blocked_asins": sorted(blocked_asins),
        "deals_json_fixed": deals_json_fixed,
        "live_deals_fixed": live_deals_fixed,
        "ai_briefing_fixed": ai_briefing_fixed,
        "db_rows_fixed": db_rows_fixed,
        "total_records_fixed": deals_json_fixed + live_deals_fixed + ai_briefing_fixed + sum(db_rows_fixed.values()),
    }

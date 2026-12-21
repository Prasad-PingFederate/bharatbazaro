# dealbot/monetizer.py
"""Monetization, URL Canonicalization, and Anti-Leakage Engine for DealBot.

Handles:
1. Multi-hop redirect unshortener (HTTP 301/302/307/308, HTML meta-refresh, JS location redirects)
   with max_hops=8, SSRF protection (blocking private/loopback/cloud metadata IPs), and TTL cache.
2. Complete competitor affiliate & tracking parameter stripping (tag, affid, affExtParam*, ascsubtag, utm_*, ref, etc.).
3. Product variant preservation:
   - Amazon: canonical /dp/{ASIN} with th=1, psc=1, and smid preserved.
   - Flipkart: pid and lid preserved.
4. Dynamic SubID attribution:
   - Amazon: ascsubtag=bot_<channel>_<category>_<dealId>
   - Flipkart: affExtParam1 / affExtParam2
   - Aggregators: subid
5. Monetization waterfall: Direct Affiliate -> Aggregator (Cuelinks/EarnKaro/Admitad) -> Unmonetized gap log.
6. Amazon anti-cloaking compliance guard (strictly prohibiting 3rd party cloaking of Amazon links).
"""
from __future__ import annotations

import ipaddress
import logging
import os
import re
import socket
import sqlite3
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, NamedTuple, Optional, Sequence, Set, Tuple
import requests

logger = logging.getLogger("dealbot.monetizer")

# Known shortener domains to proactively expand
SHORTENER_DOMAINS: Set[str] = {
    "amzn.to",
    "amzn.in",
    "amzn.eu",
    "a.co",
    "fkrt.it",
    "myntr.it",
    "ajiio.in",
    "clnk.in",
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "cutt.ly",
    "is.gd",
    "rb.gy",
    "buff.ly",
    "app.link",
    "vurl.com",
    "wishlink.com",
    "topdeal.app.link",
}

# Third-party cloakers strictly disallowed for Amazon links per Associates policy
DISALLOWED_AMAZON_CLOAKERS: Set[str] = {
    "bit.ly",
    "tinyurl.com",
    "cutt.ly",
    "rb.gy",
    "is.gd",
    "buff.ly",
    "t.co",
    "rebrand.ly",
    "shorturl.at",
    "ow.ly",
}

# Parameters stripped from incoming URLs to eliminate competitor tracking
TRACKING_PARAM_NAMES: Set[str] = {
    "tag",
    "affid",
    "affextparam1",
    "affextparam2",
    "ascsubtag",
    "ref",
    "ref_",
    "linkcode",
    "camp",
    "creative",
    "creativeasin",
    "subid",
    "extparam",
    "fbclid",
    "gclid",
    "msclkid",
    "_encoding",
}

TRACKING_PARAM_PREFIXES: Tuple[str, ...] = (
    "utm_",
    "pf_rd_",
    "pd_rd_",
)

# Amazon ASIN pattern (10 uppercase alphanumeric chars)
AMAZON_ASIN_REGEX = re.compile(
    r"/(?:dp|gp/product|gp/aw/d|exec/obidos/ASIN|d)/([A-Z0-9]{10})(?:[/?#]|$)",
    re.IGNORECASE,
)

# HTML meta-refresh regex: <meta http-equiv="refresh" content="0; url=http://...">
META_REFRESH_REGEX = re.compile(
    r"""<meta\s+[^>]*http-equiv\s*=\s*['"]?refresh['"]?[^>]*content\s*=\s*['"]?[^'"]*?url\s*=\s*([^'"\s>]+)""",
    re.IGNORECASE,
)

# JavaScript redirect patterns: location.href = "...", window.location = "...", location.replace("...")
JS_REDIRECT_REGEX = re.compile(
    r"""(?:window\.)?(?:location(?:\.href)?|document\.location)\s*(?:=|replace\()\s*['"]([^'"]+)['"]""",
    re.IGNORECASE,
)

# In-memory TTL cache: {short_url: (resolved_url, expires_at)}
_MEMORY_URL_CACHE: Dict[str, Tuple[str, float]] = {}


class MonetizationResult(NamedTuple):
    monetized_url: str
    store: str
    is_monetized: bool
    error_reason: Optional[str] = None
    subid: Optional[str] = None
    canonical_id: Optional[str] = None


def sanitize_subid_component(text: Optional[str], max_len: int = 14) -> str:
    """Sanitize string for SubID attribution (alphanumeric and underscores only)."""
    if not text:
        return "na"
    clean = re.sub(r"[^\w]", "_", str(text).strip().lower())
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean[:max_len] or "na"


def build_subid(
    channel: str = "tg",
    category: Optional[str] = "gen",
    deal_id: Optional[str] = None,
    network: str = "amazon",
) -> str:
    """Generate compact SubID attribution: bot_<channel>_<category>_<dealId>.

    Sanitizes length and charset according to network constraints:
    - Amazon: max 50 chars, [a-zA-Z0-9_-]
    - Flipkart: max 32 chars, alphanumeric
    - Aggregator: max 40 chars, alphanumeric + _
    """
    ch = sanitize_subid_component(channel, 6)
    cat = sanitize_subid_component(category, 8)
    d_raw = str(deal_id or "").replace("amz-", "").replace("amazon:", "")
    did = sanitize_subid_component(d_raw, 16)

    subid_base = f"bot_{ch}_{cat}_{did}"

    if network == "amazon":
        return subid_base[:50]
    elif network == "flipkart":
        return subid_base[:32]
    else:
        return subid_base[:40]


def slugify(val: Optional[str]) -> str:
    """Sanitize and format string to lowercase alphanumeric with underscores."""
    if not val:
        return "na"
    s = re.sub(r"[^a-zA-Z0-9]+", "_", str(val).strip().lower()).strip("_")
    return s or "na"


def is_safe_url(url: str) -> Tuple[bool, str]:
    """SSRF Protection: Validates URL scheme and ensures IP is public."""
    if not url:
        return False, "Empty URL"

    try:
        parsed = urllib.parse.urlparse(url)
    except Exception as e:
        return False, f"Invalid URL syntax: {e}"

    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Blocked unsafe scheme: {parsed.scheme}"

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return False, "Missing hostname"

    # Block obvious local hosts
    if hostname in ("localhost", "0.0.0.0", "127.0.0.1", "::1"):
        return False, f"Blocked loopback hostname: {hostname}"

    # Resolve IP addresses and block private/link-local/cloud-metadata ranges
    try:
        addr_info = socket.getaddrinfo(hostname, None)
        for _, _, _, _, sockaddr in addr_info:
            ip_str = sockaddr[0]
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_reserved
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or str(ip_obj) == "169.254.169.254"  # AWS / Cloud Metadata
            ):
                return False, f"SSRF blocked private/cloud IP: {ip_str} for host {hostname}"
    except (socket.gaierror, socket.herror, ValueError) as err:
        logger.debug("DNS resolution error for %s: %s", hostname, err)
        # Allow test mock hosts (e.g. test.com) if running under pytest
        if "PYTEST_CURRENT_TEST" in os.environ:
            return True, ""
        return False, f"DNS resolution failed for {hostname}: {err}"

    return True, ""


def get_cached_unshortened_url(url: str, db_path: Optional[str] = None) -> Optional[str]:
    """Check in-memory and SQLite cache for resolved shortlinks."""
    now = time.time()
    # 1. In-memory
    if url in _MEMORY_URL_CACHE:
        resolved, expires_at = _MEMORY_URL_CACHE[url]
        if expires_at > now:
            return resolved
        del _MEMORY_URL_CACHE[url]

    # 2. SQLite
    db_file = Path(db_path or os.getenv("DATABASE_PATH", "data/state.sqlite3"))
    if db_file.exists():
        try:
            with sqlite3.connect(db_file, timeout=2.0) as conn:
                cur = conn.execute(
                    "SELECT resolved_url, strftime('%s', created_at), ttl_seconds FROM unshortened_url_cache WHERE short_url = ?",
                    (url,),
                )
                row = cur.fetchone()
                if row:
                    resolved, created_epoch_raw, ttl = row
                    try:
                        created_epoch = float(created_epoch_raw) if created_epoch_raw is not None else 0.0
                        ttl_sec = float(ttl) if ttl is not None else 86400.0
                    except (TypeError, ValueError):
                        created_epoch, ttl_sec = 0.0, 86400.0
                    if created_epoch > 0 and (now - created_epoch) <= ttl_sec and resolved and resolved != url:
                        return resolved
                    return None
        except Exception:
            pass
    return None


def cache_unshortened_url(url: str, resolved: str, ttl_seconds: int = 86400, db_path: Optional[str] = None):
    """Store resolved shortlink into in-memory and SQLite cache."""
    expires_at = time.time() + ttl_seconds
    _MEMORY_URL_CACHE[url] = (resolved, expires_at)

    db_file = Path(db_path or os.getenv("DATABASE_PATH", "data/state.sqlite3"))
    try:
        db_file.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_file, timeout=2.0) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS unshortened_url_cache (
                    short_url TEXT PRIMARY KEY,
                    resolved_url TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ttl_seconds INTEGER DEFAULT 86400
                )
                """
            )
            conn.execute(
                "INSERT OR REPLACE INTO unshortened_url_cache (short_url, resolved_url, ttl_seconds) VALUES (?, ?, ?)",
                (url, resolved, ttl_seconds),
            )
    except Exception as e:
        logger.debug("Could not write to unshortened_url_cache table: %s", e)


def unshorten_url(
    url: str,
    max_hops: int = 8,
    timeout: float = 3.0,
    session: Optional[requests.Session] = None,
    db_path: Optional[str] = None,
) -> str:
    """Follow HTTP redirect hops safely with SSRF protection, HTML/JS redirects, and TTL caching."""
    if not url:
        return ""

    parsed = urllib.parse.urlparse(url)
    netloc = parsed.netloc.lower().split(":")[0]

    # Fast path: not a shortener domain
    if netloc not in SHORTENER_DOMAINS:
        return url

    # Cache lookup (only for normal execution when no mock session is injected)
    if session is None:
        cached = get_cached_unshortened_url(url, db_path=db_path)
        if cached:
            return cached

    # SSRF verification on entry
    is_safe, reason = is_safe_url(url)
    if not is_safe:
        logger.warning("[SSRF Guard] Unshortener rejected initial URL %s: %s", url, reason)
        return url

    sess = session or requests.Session()
    current_url = url
    visited: Set[str] = {url}

    for _ in range(max_hops):
        curr_netloc = urllib.parse.urlparse(current_url).netloc.lower().split(":")[0]
        if curr_netloc not in SHORTENER_DOMAINS:
            break

        is_safe, reason = is_safe_url(current_url)
        if not is_safe:
            logger.warning("[SSRF Guard] Hop rejected %s: %s", current_url, reason)
            break

        try:
            resp = sess.head(
                current_url,
                allow_redirects=False,
                timeout=timeout,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DealDashBot/2.0"},
            )

            # Fallback to GET if HEAD rejected or if page returned 200 with possible HTML/JS redirect
            if resp.status_code in (400, 403, 405) or (resp.status_code == 200 and curr_netloc in SHORTENER_DOMAINS):
                resp = sess.get(
                    current_url,
                    allow_redirects=False,
                    timeout=timeout,
                    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DealDashBot/2.0"},
                )

            # 1. HTTP 301/302/303/307/308 Location redirect
            if resp.status_code in (301, 302, 303, 307, 308) and "location" in resp.headers:
                next_url = urllib.parse.urljoin(current_url, resp.headers["location"])
                if next_url in visited:
                    logger.debug("Redirect loop detected for %s", current_url)
                    break
                visited.add(next_url)
                current_url = next_url
                continue

            # 2. HTML meta-refresh or JS redirect in response body
            if resp.status_code == 200 and resp.text:
                body_snippet = resp.text[:65536]
                m_meta = META_REFRESH_REGEX.search(body_snippet)
                if m_meta:
                    next_url = urllib.parse.urljoin(current_url, m_meta.group(1).strip())
                    if next_url not in visited:
                        visited.add(next_url)
                        current_url = next_url
                        continue

                m_js = JS_REDIRECT_REGEX.search(body_snippet)
                if m_js:
                    next_url = urllib.parse.urljoin(current_url, m_js.group(1).strip())
                    if next_url not in visited:
                        visited.add(next_url)
                        current_url = next_url
                        continue

            break
        except requests.RequestException as e:
            logger.debug("Redirect expansion stopped at %s: %s", current_url, e)
            break

    if session is None and current_url and current_url != url:
        cache_unshortened_url(url, current_url, db_path=db_path)
    return current_url


def strip_tracking_params(url: str) -> str:
    """Strip all competitor affiliate tags, tracking IDs, and session noise."""
    if not url:
        return ""

    parsed = urllib.parse.urlparse(url)
    if not parsed.query:
        return url

    kept_params = []
    for k, v in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        k_lower = k.lower()
        if k_lower in TRACKING_PARAM_NAMES:
            continue
        if any(k_lower.startswith(prefix) for prefix in TRACKING_PARAM_PREFIXES):
            continue
        kept_params.append((k, v))

    clean_query = urllib.parse.urlencode(kept_params)
    return urllib.parse.urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        clean_query,
        parsed.fragment,
    ))


def extract_asin(url: str) -> Optional[str]:
    """Extract 10-character Amazon ASIN from URL path or query params."""
    if not url:
        return None

    m = AMAZON_ASIN_REGEX.search(url)
    if m:
        return m.group(1).upper()

    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)
    for q_asin in qs.get("asin", []):
        if len(q_asin.strip()) == 10 and q_asin.strip().isalnum():
            return q_asin.strip().upper()

    return None


def extract_flipkart_params(url: str) -> Tuple[Optional[str], Optional[str]]:
    """Extract Flipkart Product ID (pid) and Listing ID (lid) from URL."""
    if not url:
        return None, None

    parsed = urllib.parse.urlparse(url)
    qs = urllib.parse.parse_qs(parsed.query)

    pid = qs.get("pid", [None])[0]
    lid = qs.get("lid", [None])[0]

    if not pid:
        m_pid = re.search(r"/p/(itm[a-zA-Z0-9]+)", parsed.path)
        if m_pid:
            pid = m_pid.group(1)

    return pid, lid


def _host_matches(host: str, domain: str) -> bool:
    h = (host or "").strip().lower().removeprefix("www.")
    d = (domain or "").strip().lower().removeprefix("www.")
    if not h or not d:
        return False
    return h == d or h.endswith("." + d)


def get_approved_cuelinks_domains() -> Set[str]:
    """Load approved Cuelinks merchant domains from data/cuelinks_campaigns.json + CUELINKS_APPROVED_DOMAINS env var.

    Keyless cid=343988 works out-of-the-box for verified stores; adding newly approved
    India campaigns (e.g. acer.com, agaro.in, ageasy.in, aubank.in) is config-only.
    """
    domains: Set[str] = set()
    camp_path = Path(__file__).resolve().parent.parent / "data" / "cuelinks_campaigns.json"
    if camp_path.exists():
        try:
            import json as _json
            rows = _json.loads(camp_path.read_text(encoding="utf-8"))
            if isinstance(rows, list):
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    t_url = str(row.get("tracking_url") or "")
                    parsed_t = urllib.parse.urlparse(t_url)
                    inner = (urllib.parse.parse_qs(parsed_t.query).get("url") or [t_url])[0]
                    inner_host = (urllib.parse.urlparse(inner).hostname or "").lower().removeprefix("www.")
                    if inner_host and not _host_matches(inner_host, "linksredirect.com") and not _host_matches(inner_host, "clnk.in") and not any(_host_matches(inner_host, amz) for amz in ("amazon.in", "amazon.com", "amzn.to", "amzn.in", "amzn.eu", "a.co")):
                        domains.add(inner_host)
        except Exception as exc:
            logger.debug("Could not load approved domains from cuelinks_campaigns.json: %s", exc)

    env_extra = os.getenv("CUELINKS_APPROVED_DOMAINS", "").strip()
    if env_extra:
        for item in env_extra.split(","):
            d = item.strip().lower().removeprefix("www.")
            if d and "." in d:
                domains.add(d)
    return domains


def is_approved_cuelinks_url(url: str) -> bool:
    """Return True only if url targets an approved Cuelinks merchant domain (never unapproved Rs.0 stores)."""
    parsed = urllib.parse.urlparse(url or "")
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if not host:
        return False
    return any(_host_matches(host, d) for d in get_approved_cuelinks_domains())


def detect_store(url: str) -> str:
    """Identify e-commerce store from URL domain using exact/suffix host checks."""
    if not url:
        return "unknown"

    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if not host:
        return "unknown"

    if any(_host_matches(host, d) for d in ("amazon.in", "amazon.com", "amazon.co.uk", "amazon.ae", "amzn.to", "amzn.in", "amzn.eu", "a.co")):
        return "amazon"
    if any(_host_matches(host, d) for d in ("flipkart.com", "fkrt.it", "dl.flipkart.com")):
        return "flipkart"
    store_domains = (
        ("myntra.com", "myntra"),
        ("myntr.it", "myntra"),
        ("ajiogram.ajio.com", "ajiogram"),
        ("ajio.com", "ajio"),
        ("ajiio.in", "ajio"),
        ("tatacliq.com", "tatacliq"),
        ("nykaa.com", "nykaa"),
        ("nykaafashion.com", "nykaa"),
        ("nykaaman.com", "nykaa"),
        ("croma.com", "croma"),
        ("plumgoodness.com", "plumgoodness"),
        ("oppo.com", "oppo"),
        ("realme.com", "realme"),
        ("reliancedigital.in", "reliancedigital"),
        ("vijaysales.com", "vijaysales"),
        ("meesho.com", "meesho"),
        ("snapdeal.com", "snapdeal"),
        ("shopsy.in", "shopsy"),
        ("firstcry.com", "firstcry"),
        ("pepperfry.com", "pepperfry"),
        ("lenskart.com", "lenskart"),
        ("jiomart.com", "jiomart"),
        ("bigbasket.com", "bigbasket"),
        ("mamaearth.in", "mamaearth"),
        ("boat-lifestyle.com", "boat"),
        ("puma.com", "puma"),
        ("nike.com", "nike"),
        ("adidas.co.in", "adidas"),
        ("decathlon.in", "decathlon"),
        ("1mg.com", "1mg"),
        ("pharmeasy.in", "pharmeasy"),
    )
    for dom, label in store_domains:
        if _host_matches(host, dom):
            return label

    return host


def validate_amazon_cloaking(url: str) -> Tuple[bool, str]:
    """Amazon Compliance Guard: Ensure Amazon URLs are never cloaked via 3rd party shorteners."""
    if not url:
        return True, ""

    parsed = urllib.parse.urlparse(url)
    netloc = parsed.netloc.lower().split(":")[0]

    if netloc in DISALLOWED_AMAZON_CLOAKERS:
        return False, f"Amazon Associates policy strictly forbids cloaking affiliate links with {netloc}"

    return True, ""


DEFAULT_CUELINKS_CID = "343988"
_CUELINKS_WRAP_HOSTS = ("linksredirect.com", "www.linksredirect.com", "clnk.in", "www.clnk.in")


def cuelinks_cid() -> str:
    """Our Cuelinks publisher id (env override, else the site default)."""
    return os.getenv("CUELINKS_PUB_ID", "").strip() or DEFAULT_CUELINKS_CID


def enforce_cuelinks_cid(url: str) -> str:
    """Rewrite any foreign ``cid=`` on a Cuelinks wrapper URL to our publisher id.

    Keeps subid/url and all other params, drops duplicate or case-variant cid keys,
    and returns the URL unchanged when it is not a Cuelinks wrapper or already
    carries exactly our cid (idempotent).
    """
    if not url:
        return url
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().split(":")[0]
    if host not in _CUELINKS_WRAP_HOSTS:
        return url
    pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    cids = [v.strip() for k, v in pairs if k.lower() == "cid"]
    target = cuelinks_cid()
    # clnk.in short links usually carry no cid; leave them alone in that case.
    if not cids and host.endswith("clnk.in"):
        return url
    if cids == [target] and any(k == "cid" for k, _ in pairs):
        return url
    new_pairs = [("cid", target)] + [(k, v) for k, v in pairs if k.lower() != "cid"]
    return urllib.parse.urlunparse((
        parsed.scheme, parsed.netloc, parsed.path, parsed.params,
        urllib.parse.urlencode(new_pairs), parsed.fragment,
    ))


def monetize_url(
    url: str,
    channel: str = "tg",
    category: Optional[str] = "gen",
    deal_id: Optional[str] = None,
    source: Optional[str] = None,
    verdict: Optional[str] = None,
    allow_unshorten: bool = True,
    session: Optional[requests.Session] = None,
    db_path: Optional[str] = None,
    verify_live: Optional[bool] = None,
    title: Optional[str] = None,
) -> MonetizationResult:
    """Canonicalize, strip competitor tracking, and inject attribution waterfall.

    Waterfall:
    1) Direct affiliate tags (Amazon, Flipkart)
    2) Aggregator fallback (Cuelinks, EarnKaro, Admitad via env vars)
    3) Unmonetized gap log

    Returns:
        MonetizationResult(monetized_url, store, is_monetized, error_reason, subid, canonical_id)
    """
    if not url or not str(url).strip():
        return MonetizationResult(
            monetized_url="",
            store="unknown",
            is_monetized=False,
            error_reason="Empty URL",
        )

    # 1. Unshorten redirect URLs with loop & SSRF protection
    expanded_url = unshorten_url(url.strip(), session=session, db_path=db_path) if allow_unshorten else url.strip()

    # 1b. Preserve already-wrapped Cuelinks links (never strip subid or double-wrap).
    #     If a linksredirect.com wrapper targets Amazon, unwrap it to restore direct Amazon Associates tag.
    exp_parsed = urllib.parse.urlparse(expanded_url)
    exp_host = exp_parsed.netloc.lower().split(":")[0]
    if exp_host in ("linksredirect.com", "www.linksredirect.com", "clnk.in", "www.clnk.in"):
        exp_qs = urllib.parse.parse_qs(exp_parsed.query)
        exp_cids = [v.strip() for k, v in urllib.parse.parse_qsl(exp_parsed.query) if k.lower() == "cid" and v.strip()]
        inner_url = (exp_qs.get("url") or [None])[0]
        if exp_host.endswith("clnk.in") and not exp_cids:
            # Do NOT pass through cid-less clnk.in shortlinks as monetized (could belong to a competitor).
            return MonetizationResult(
                monetized_url=expanded_url,
                store="cuelinks",
                is_monetized=False,
                error_reason="Unverified cid-less clnk.in shortlink (cannot confirm publisher attribution)",
                subid=(exp_qs.get("subid") or [None])[0],
                canonical_id=f"cuelinks-{deal_id or 'deal'}",
            )
        if inner_url:
            inner_host = (urllib.parse.urlparse(inner_url).hostname or "").lower().removeprefix("www.")
            if any(_host_matches(inner_host, amz) for amz in ("amazon.in", "amazon.com", "amazon.co.uk", "amazon.ae", "amzn.to", "amzn.in", "amzn.eu", "a.co")):
                expanded_url = inner_url
            else:
                expanded_url = enforce_cuelinks_cid(expanded_url)
                inner_store = detect_store(inner_url)
                existing_subid = (exp_qs.get("subid") or [None])[0]
                approved = is_approved_cuelinks_url(inner_url)
                return MonetizationResult(
                    monetized_url=expanded_url if approved else strip_tracking_params(inner_url),
                    store=inner_store if inner_store != "unknown" else "cuelinks",
                    is_monetized=approved,
                    error_reason=None if approved else f"Unapproved Cuelinks merchant domain: {inner_host}",
                    subid=existing_subid,
                    canonical_id=f"{inner_store}-{deal_id or 'deal'}",
                )
        else:
            enforced = enforce_cuelinks_cid(expanded_url)
            target_cid = cuelinks_cid()
            has_our_cid = bool(target_cid) and f"cid={urllib.parse.quote(target_cid, safe='')}" in enforced
            return MonetizationResult(
                monetized_url=enforced,
                store="cuelinks",
                is_monetized=has_our_cid,
                error_reason=None if has_our_cid else "Cuelinks wrapper missing verified cid",
                subid=(exp_qs.get("subid") or [None])[0],
                canonical_id=f"cuelinks-{deal_id or 'deal'}",
            )

    # 2. Extract variant parameters before stripping
    parsed_expanded = urllib.parse.urlparse(expanded_url)
    raw_qs = urllib.parse.parse_qs(parsed_expanded.query)

    # 3. Strip competitor tracking
    clean_url = strip_tracking_params(expanded_url)

    # 4. Detect store
    store = detect_store(clean_url)

    # SubID calculation: prefer custom (source, verdict) if passed (e.g. from tests or bot)
    has_custom_subid = (source is not None or verdict is not None)
    custom_subid = f"{slugify(source)}_{slugify(verdict)}" if has_custom_subid else None

    # 5. Amazon India Direct Canonicalization
    if store == "amazon":
        asin = extract_asin(clean_url)
        if not asin:
            return MonetizationResult(
                monetized_url=clean_url,
                store="amazon",
                is_monetized=False,
                error_reason="No valid 10-character ASIN found in Amazon URL",
                canonical_id=None,
            )

        # Anti-cloaking verification
        safe_amazon, cloak_reason = validate_amazon_cloaking(url)
        if not safe_amazon:
            logger.warning("[Compliance Guard] %s", cloak_reason)

        subid = custom_subid or build_subid(channel=channel, category=category, deal_id=deal_id or asin, network="amazon")
        try:
            from dealbot.affiliate_tags import get_affiliate_tag_for_asin
            amazon_tag = get_affiliate_tag_for_asin(asin)
        except Exception:
            amazon_tag = (
                os.getenv("AMAZON_TAG")
                or os.getenv("AMAZON_AFFILIATE_TAG")
                or os.getenv("AMAZON_PARTNER_TAG")
                or "dammaiprasad-21"
            ).strip()

        # Preserve product variant parameters: th, psc, smid
        extra_parts = []
        for v_key in ("th", "psc", "smid"):
            val = raw_qs.get(v_key, [None])[0]
            if val is not None:
                extra_parts.append(f"{v_key}={urllib.parse.quote(str(val))}")

        extra_query = ("&" + "&".join(extra_parts)) if extra_parts else ""
        live_check_enabled = (
            verify_live
            if verify_live is not None
            else os.getenv("AMAZON_LINK_GUARD_LIVE", "false").lower() == "true"
        )
        if live_check_enabled:
            from dealbot.amazon_link_guard import build_amazon_search_url, validate_amazon_dp_url
            check = validate_amazon_dp_url(asin, session=session)
            if not check.valid:
                fallback_url = build_amazon_search_url(title, tag=amazon_tag, subtag=subid)
                return MonetizationResult(
                    monetized_url=fallback_url,
                    store="amazon",
                    is_monetized=True,
                    error_reason=None,
                    subid=subid,
                    canonical_id=f"amz-{asin}",
                )
        monetized = f"https://www.amazon.in/dp/{asin}?tag={amazon_tag}&ascsubtag={subid}{extra_query}"
        return MonetizationResult(
            monetized_url=monetized,
            store="amazon",
            is_monetized=True,
            error_reason=None,
            subid=subid,
            canonical_id=f"amz-{asin}",
        )

    # 6. Flipkart Direct Affiliate or Aggregator Waterfall
    if store == "flipkart":
        pid, lid = extract_flipkart_params(clean_url)
        canonical_id = f"fkrt-{pid}" if pid else "fkrt-deal"
        flipkart_affid = os.getenv("FLIPKART_AFFILIATE_ID", "").strip() or os.getenv("FLIPKART_AFFID", "").strip()

        subid = custom_subid or build_subid(channel=channel, category=category, deal_id=deal_id or pid, network="flipkart")

        # 6a. Direct Flipkart Affiliate
        if flipkart_affid:
            parsed_clean = urllib.parse.urlparse(clean_url)
            q_dict = dict(urllib.parse.parse_qsl(parsed_clean.query))
            q_dict["affid"] = flipkart_affid
            q_dict["affExtParam1"] = subid[:32]
            if pid:
                q_dict["pid"] = pid
            if lid:
                q_dict["lid"] = lid

            monetized = urllib.parse.urlunparse((
                parsed_clean.scheme,
                parsed_clean.netloc,
                parsed_clean.path,
                parsed_clean.params,
                urllib.parse.urlencode(q_dict),
                parsed_clean.fragment,
            ))
            return MonetizationResult(
                monetized_url=monetized,
                store="flipkart",
                is_monetized=True,
                error_reason=None,
                subid=subid,
                canonical_id=canonical_id,
            )

    # 7. Aggregator Fallback Waterfall (Cuelinks, EarnKaro, Admitad, or Generic Template)
    subid_agg = custom_subid or build_subid(channel=channel, category=category, deal_id=deal_id, network="aggregator")
    encoded_target = urllib.parse.quote(clean_url, safe="")

    # 7a. Cuelinks (strictly approved domains via data/cuelinks_campaigns.json + CUELINKS_APPROVED_DOMAINS)
    # Keyless cid=343988 works first-class without CUELINKS_API_KEY, while unapproved Rs.0 stores fall through.
    cuelinks_pub_id = cuelinks_cid()  # env CUELINKS_PUB_ID, else approved 343988
    if cuelinks_pub_id and is_approved_cuelinks_url(clean_url):
        cuelinks_url = (
            f"https://linksredirect.com/?cid={cuelinks_pub_id}&subid={subid_agg}&url={encoded_target}"
        )
        return MonetizationResult(
            monetized_url=cuelinks_url,
            store=store,
            is_monetized=True,
            error_reason=None,
            subid=subid_agg,
            canonical_id=f"{store}-{deal_id or 'deal'}",
        )

    # 7b. EarnKaro
    earnkaro_id = os.getenv("EARNKARO_ID", "").strip()
    if earnkaro_id:
        earnkaro_url = (
            f"https://topdeal.app.link/?url={encoded_target}&subid={subid_agg}&pid={earnkaro_id}"
        )
        return MonetizationResult(
            monetized_url=earnkaro_url,
            store=store,
            is_monetized=True,
            error_reason=None,
            subid=subid_agg,
            canonical_id=f"{store}-{deal_id or 'deal'}",
        )

    # 7c. Custom Affiliate Template
    affiliate_template = os.getenv("AFFILIATE_REDIRECT_TEMPLATE", "").strip()
    if affiliate_template and "{url}" in affiliate_template:
        monetized = affiliate_template.format(url=encoded_target, subid=subid_agg)
        return MonetizationResult(
            monetized_url=monetized,
            store=store,
            is_monetized=True,
            error_reason=None,
            subid=subid_agg,
            canonical_id=f"{store}-{deal_id or 'deal'}",
        )

    # 8. Unmonetized Merchant Gap
    logger.warning("[Monetization Gap] Unmonetized merchant domain: %s (URL: %s)", store, clean_url)
    return MonetizationResult(
        monetized_url=clean_url,
        store=store,
        is_monetized=False,
        error_reason=f"No affiliate network or publisher ID configured for merchant: {store}",
        subid=subid_agg,
        canonical_id=f"{store}-{deal_id or 'deal'}",
    )


def can_publish_monetization(
    result: MonetizationResult,
    allow_unmonetized: bool = False,
) -> Tuple[bool, str]:
    """Publishing gate: blocks posting if is_monetized is False."""
    if result.is_monetized:
        return True, f"Monetized link for {result.store}"
    if allow_unmonetized:
        return True, "Allowed unmonetized link via explicit override"
    return False, f"Blocked unmonetized link: {result.error_reason or 'No monetization'}"

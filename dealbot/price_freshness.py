"""Amazon Associates price-display compliance helpers.

Prices on this site are scraped (no PA-API). Amazon's Operating Agreement only
allows showing a price with its "as of" time, and never a price older than 24h.

Rules applied everywhere a price is rendered:
  * the only trusted time is `price_verified_at_epoch`: when this exact price was
    read on Amazon. Post, export and page-build times are never used for it;
  * that time unknown or older than 24h -> no price/MRP/discount, show a neutral
    "Check price on Amazon" CTA instead;
  * otherwise show "Price as of <DD Mon, HH:MM IST>" plus PRICE_NOTE;
  * static HTML carries data-price-ts="<epoch>" on the price scope, and
    PRICE_GUARD_SNIPPET hides those prices in the visitor's browser once they
    pass 24h (a cached page can outlive the render-time check).
"""

from __future__ import annotations

import html as html_lib
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from dealbot.product_facts import title_facts

PRICE_MAX_AGE_SEC = 24 * 3600
PRICE_NOTE = "Prices may change; the price on Amazon at time of purchase applies."
STALE_CTA_TEXT = "Check price on Amazon"
CARD_CTA_TEXT = "See today's price on Amazon"
_IST = timezone(timedelta(hours=5, minutes=30))


def parse_epoch(raw: Any) -> int:
    if raw is None or raw == "":
        return 0
    if isinstance(raw, (int, float)):
        val = int(raw)
        if val <= 0:
            return 0
        return val // 1000 if val > 100_000_000_000 else val
    s = str(raw).strip()
    if not s:
        return 0
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        val = int(float(s))
        return val // 1000 if val > 100_000_000_000 else val
    m = re.match(r"^(\d{4}-\d{2}-\d{2})[T\s]+(\d{2}:\d{2}(?::\d{2})?)\s*IST$", s, re.I)
    if m:
        t = m.group(2) if len(m.group(2)) > 5 else f"{m.group(2)}:00"
        try:
            return int(datetime.fromisoformat(f"{m.group(1)}T{t}+05:30").timestamp())
        except Exception:
            return 0
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp())
    except Exception:
        return 0


def price_epoch(d: Dict[str, Any]) -> int:
    """Epoch (sec) this price was read on Amazon; 0 when it was never confirmed."""
    return parse_epoch(d.get("price_verified_at_epoch"))


def price_is_fresh(d: Dict[str, Any], now: Optional[float] = None) -> bool:
    ep = price_epoch(d)
    if ep <= 0:
        return False
    now = time.time() if now is None else now
    # A timestamp in the future (clock skew) beyond 10 min is not trusted.
    return -600 <= (now - ep) <= PRICE_MAX_AGE_SEC


# "Rs.599 @ Amazon" at the end of a feed title is a price nobody checked.
_TITLE_PRICE_RE = re.compile(
    r"\s*(?:@|at|for|just|only)?\s*(?:₹|\brs\.?)\s*\d[\d,]*(?:\s*/-)?(?:\s*(?:@|on|at|-)\s*\w+)?\s*$", re.IGNORECASE
)

# Everything that only makes sense next to a confirmed price.
_PRICE_CLAIMS: Dict[str, Any] = {
    "historical_min": None, "historical_avg": None, "historical_max": None, "tracked_days": 0,
    "mrp": 0, "mrp_verified": False, "discount_pct": 0, "effective_discount_pct": 0, "savings_inr": 0,
    "coupon_discount": None, "coupon_text": None, "promo_code": None, "bank_offer": None,
    "price_context": "normal", "is_loot": False, "is_price_drop": False, "is_diwali_steal": False,
    "is_further_drop": False,
}


def drop_unconfirmed_claims(d: Dict[str, Any], now: Optional[float] = None) -> Dict[str, Any]:
    """Remove discount, saving, coupon and "low price" claims when the price is not confirmed."""
    if not price_is_fresh(d, now):
        d.update(_PRICE_CLAIMS)
        d["extra_offers"] = []
        d["claim_steps"] = ["Open the product on Amazon", "Check today's price, coupons and offers", "Buy only if the price suits you"]
        d["title"] = _TITLE_PRICE_RE.sub("", str(d.get("title") or "")).strip() or d.get("title")
    return d


def _use_newer_check(d: Dict[str, Any], seen: Dict[str, Any]) -> None:
    """Take over price and MRP from our own newer Amazon check."""
    price, mrp, checked = (int(seen.get(k) or 0) for k in ("last", "mrp", "ts"))
    if price <= 0 or checked <= price_epoch(d) or not price_is_fresh({"price_verified_at_epoch": checked}):
        return
    d.update(_PRICE_CLAIMS)
    mrp = mrp if mrp > price else 0
    pct = int(round((mrp - price) / mrp * 100)) if mrp else 0
    d.update(list_price=price, effective_price=price, mrp=mrp, mrp_verified=mrp > 0, discount_pct=pct,
             effective_discount_pct=pct, savings_inr=mrp - price if mrp else 0, price_verified_at_epoch=checked)


def finalize_price_claims(deals: List[Dict[str, Any]], history: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Last step before deals are written or shown: keep only claims that a real Amazon check supports.

    `history` maps ASIN -> confirmed prices only (see self_hosted_keepa). Confirmed prices come first.
    """
    for d in deals:
        _use_newer_check(d, history.get(str(d.get("asin") or "").upper()) or {})
        drop_unconfirmed_claims(d)
        d["facts"] = title_facts(d.get("title"))
        if not price_is_fresh(d):
            continue
        price = int(d.get("list_price") or d.get("effective_price") or 0)
        seen = history.get(str(d.get("asin") or "").upper()) or {}
        days, low, avg = (int(seen.get(k) or 0) for k in ("days", "min", "avg"))
        high = int(seen.get("max") or 0)
        d.update(tracked_days=days, historical_min=low or None, historical_avg=avg or None, historical_max=high or None)
        if days >= 14 and price <= low < high:
            d["price_context"] = "all_time_low"
        elif days >= 3 and price <= avg * 0.85:
            d["price_context"] = "real_drop"
        else:
            d["price_context"] = "normal"
        d["is_loot"] = bool(d.get("is_loot") and int(d.get("effective_discount_pct") or 0) >= 40)
    return sorted(deals, key=lambda d: not price_is_fresh(d))


def price_asof_label(epoch: int) -> str:
    """'21 Dec, 12:26 IST'"""
    dt = datetime.fromtimestamp(int(epoch), tz=_IST)
    return dt.strftime("%d %b, %H:%M IST")


def price_asof_html(d: Dict[str, Any], css: str = "") -> str:
    """Small 'Price as of ... IST' line + note. Empty string when not fresh."""
    if not price_is_fresh(d):
        return ""
    style = f' style="{css}"' if css else ' style="font-size:0.72rem;color:var(--text-muted,#94a3b8);margin-top:4px;line-height:1.35;"'
    return (
        f'<div class="bb-price-asof bb-fresh-only"{style}>'
        f'Price as of {html_lib.escape(price_asof_label(price_epoch(d)))}. {html_lib.escape(PRICE_NOTE)}'
        f'</div>'
    )


def stale_cta_html(url: str, extra_attrs: str = "", css: str = "") -> str:
    """Neutral CTA shown instead of a price. `url` must already be HTML-escaped."""
    style = css or "display:inline-block;font-weight:700;color:#38bdf8;text-decoration:none;"
    return (
        f'<a href="{url}" target="_blank" rel="sponsored nofollow noopener"{extra_attrs} '
        f'class="bb-check-price" style="{style}">{STALE_CTA_TEXT} &#8599;</a>'
    )


def facts_html(d: Dict[str, Any]) -> str:
    """Product facts for a card without a confirmed price. Empty string when the title has none."""
    items = "".join(
        f'<li><span>{html_lib.escape(f["name"])}</span> <b>{html_lib.escape(f["value"])}</b></li>'
        for f in title_facts(d.get("title"))
    )
    return f'<ul class="card-facts">{items}</ul>' if items else ""


def scope_attr(d: Dict[str, Any]) -> str:
    """data-price-ts attribute for the element wrapping a fresh price."""
    ep = price_epoch(d)
    return f' data-price-ts="{ep}"' if ep > 0 else ""


# Client-side 24h guard for cached static pages. Hides every .bb-fresh-only
# element inside (or equal to) a [data-price-ts] scope once the price is older
# than 24h by the visitor's clock, and reveals .bb-stale-only fallbacks.
PRICE_GUARD_SNIPPET = """<script>(function(){var MAX=86400;function run(root){var now=Date.now()/1000;var s=(root||document).querySelectorAll('[data-price-ts]');for(var i=0;i<s.length;i++){var el=s[i];var ts=parseInt(el.getAttribute('data-price-ts'),10)||0;if(ts>0&&now-ts<=MAX)continue;var f=el.querySelectorAll('.bb-fresh-only');for(var j=0;j<f.length;j++)f[j].hidden=true;var t=el.querySelectorAll('.bb-stale-only');for(var k=0;k<t.length;k++)t[k].hidden=false;if(el.classList.contains('bb-fresh-only'))el.hidden=true;el.classList.add('bb-price-stale');}}window.bbApplyPriceGuard=run;if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',function(){run();});}else{run();}})();</script>"""


def fresh_scope_attr(d: Dict[str, Any]) -> str:
    """data-price-ts attribute only when the price is fresh (else nothing to guard)."""
    return scope_attr(d) if price_is_fresh(d) else ""


def price_block_html(d: Dict[str, Any], price_inner_html: str, aff_url: str, extra_attrs: str = "",
                     asof_css: str = "", cta_css: str = "") -> str:
    """Price markup for a card: fresh -> price + as-of + hidden fallback CTA;
    stale/unknown -> neutral CTA only. The card element itself must carry
    fresh_scope_attr(d) so the client-side guard can hide it after 24h.
    `aff_url` must already be HTML-escaped."""
    cta = stale_cta_html(aff_url, extra_attrs, cta_css)
    if not price_is_fresh(d):
        return f'<div class="bb-price-check">{cta}</div>'
    return (
        f'<div class="bb-fresh-only">{price_inner_html}{price_asof_html(d, asof_css)}</div>'
        f'<div class="bb-stale-only" hidden>{cta}</div>'
    )

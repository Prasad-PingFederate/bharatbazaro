"""
SEO Promoter & Viral Syndication Engine for BharatBazaro.com.
- Multi-Engine IndexNow Submitter (api.indexnow.org, bing.com, yandex.com)
- LLMs.txt AI Search Crawler Knowledge Base generator (/llms.txt)
- AI Robots.txt optimizer
- Daily Viral Social Media Promo Pack Generator (WhatsApp, Telegram, X/Twitter, Reddit)
"""

import json
import logging
import os
import re
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

INDEXNOW_KEY = "e4f6208bb56b46bda5a782a20f92dcb1"
HOST = "bharatbazaro.com"

INDEXNOW_ENDPOINTS = [
    "https://api.indexnow.org/indexnow",
    "https://www.bing.com/indexnow",
    "https://yandex.com/indexnow",
]


def ensure_indexnow_key_file(root_dir: Path) -> str:
    """Host the key at /{key}.txt. Bing rejects a differently named key file."""
    key = INDEXNOW_KEY
    key_file = root_dir / f"{key}.txt"
    key_file.write_text(key, encoding="utf-8")
    legacy = root_dir / "bharatbazaro-indexnow-key.txt"
    legacy.write_text(key, encoding="utf-8")
    logger.info(f"IndexNow key file ready at {key_file.name}")
    return key


def extract_sitemap_urls(root_dir: Path) -> List[str]:
    """Read all live URLs directly from sitemap.xml."""
    sitemap_p = root_dir / "sitemap.xml"
    if not sitemap_p.exists():
        return [
            f"https://{HOST}/",
            f"https://{HOST}/deals.html",
            f"https://{HOST}/home.html",
            f"https://{HOST}/electronics.html",
            f"https://{HOST}/under-99.html",
            f"https://{HOST}/under-299.html",
            f"https://{HOST}/under-499.html",
            f"https://{HOST}/coupons.html",
        ]
    xml = sitemap_p.read_text(encoding="utf-8")
    urls = re.findall(r"<loc>([^<]+)</loc>", xml)
    return urls


def submit_to_indexnow(urls: List[str], key: str, timeout: float = 6.0) -> Dict[str, Any]:
    """
    Submit URLs once to the canonical IndexNow aggregator (api.indexnow.org), which
    fans out to Bing and Yandex per the IndexNow protocol, avoiding duplicate POSTs
    that can trigger 403 rate/rejection responses. Falls back to Yandex only on error.
    """
    if not urls:
        return {"status": "skipped", "reason": "empty_url_list"}

    payload = {
        "host": HOST,
        "key": key,
        "keyLocation": f"https://{HOST}/{key}.txt",
        "urlList": urls[:10000],
    }
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": f"BharatBazaro-IndexNow/1.0 (+https://{HOST})",
    }

    primary_ep = "https://api.indexnow.org/indexnow"
    fallback_ep = "https://yandex.com/indexnow"
    results: Dict[str, Any] = {}

    def _post(ep: str) -> bool:
        try:
            req = urllib.request.Request(ep, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                code = resp.getcode()
                results[ep] = {"status": "success", "code": code}
                logger.info(f"IndexNow submitted {len(urls)} URLs to {ep} (HTTP {code})")
                return True
        except urllib.error.HTTPError as e:
            code = e.code
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:400]
            except Exception:
                pass
            try:
                e.close()
            except Exception:
                pass
            results[ep] = {"status": "http_error", "code": code, "body": body}
            logger.warning(f"IndexNow HTTP error on {ep}: {code} {body}")
            return False
        except Exception as e:
            results[ep] = {"status": "error", "error": str(e)}
            logger.debug(f"IndexNow request skipped or network timeout on {ep}: {e}")
            return False

    if not _post(primary_ep):
        _post(fallback_ep)

    return results


def _clean_promo_title(raw_title: Any) -> str:
    """Strip scraped forum/RSS clutter (e.g. 'Rs.599 @ Amazon', '[HDFC CC]') before publishing."""
    try:
        from dealbot.sanitizers import clean_title as _clean_t
        cleaned = _clean_t(str(raw_title or ""))
        if cleaned:
            return cleaned
    except Exception:
        pass
    return re.sub(r"\s+", " ", str(raw_title or "Amazon Deal")).strip()


def _normalize_agent_deals(deals: List[Dict[str, Any]], limit: int = 80) -> List[Dict[str, Any]]:
    """Deal records for AI shopping agents & llms.txt: only prices read on Amazon in the last 24 hours."""
    from dealbot.price_freshness import price_epoch, price_is_fresh
    partner_tag = os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21"
    seen = set()
    cleaned_list: List[Dict[str, Any]] = []

    def _sort_key(d: Dict[str, Any]):
        is_loot = 1 if d.get("is_loot") else 0
        disc = float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)
        tier1 = 1 if d.get("brand_tier") == "tier1" else 0
        price = float(d.get("effective_price") or d.get("list_price") or 0)
        return (is_loot, tier1, disc, price)

    for d in sorted(deals or [], key=_sort_key, reverse=True):
        if d.get("is_expired") or d.get("status") == "expired" or d.get("price_spiked"):
            continue
        asin = str(d.get("asin") or "").strip().upper()
        if not re.match(r"^B0[A-Z0-9]{8}$", asin) or asin in seen:
            continue
        price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        if price <= 0 or not price_is_fresh(d):
            continue
        title = _clean_promo_title(d.get("title") or "")
        if len(title) < 8:
            continue
        seen.add(asin)

        mrp_raw = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
        raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        try:
            from dealbot.ssg_engine import _ssg_is_synthetic_mrp
            is_syn_mrp = _ssg_is_synthetic_mrp(price, mrp_raw, raw_disc, d.get("mrp_verified"))
        except Exception:
            is_syn_mrp = d.get("mrp_verified") is False or mrp_raw <= price
        mrp = mrp_raw if (not is_syn_mrp and mrp_raw > price) else 0
        disc = int(round(((mrp - price) / mrp) * 100)) if mrp > price else 0
        savings = max(0, mrp - price) if mrp > price else 0
        icici_net = max(1, int(round(price * 0.95)))
        tracked_days = int(d.get("tracked_days") or 0)
        hist_min = int(round(float(d.get("historical_min") or price)))
        raw_hist_avg = float(d.get("historical_avg") or 0)
        hist_avg = int(round(raw_hist_avg)) if (tracked_days >= 2 and raw_hist_avg > 0) else None
        avg_label = f"{tracked_days}D Avg" if tracked_days >= 2 else "Tracked Avg"

        if tracked_days >= 14 and price <= hist_min * 1.02 and (disc >= 25 or (hist_avg and hist_avg > price * 1.1)):
            verdict = "buy_now_lowest"
            verdict_label = f"Lowest of {tracked_days} tracked days"
        elif hist_avg and hist_avg > price * 1.08:
            verdict = "good_buy_below_avg"
            verdict_label = f"Below {avg_label}"
        else:
            verdict = "price_checked"
            verdict_label = "Price checked"

        cleaned_list.append({
            "asin": asin,
            "title": title,
            "brand": str(d.get("brand") or "").strip() or "Verified Brand",
            "category": str(d.get("category") or "General").strip(),
            "price_inr": price,
            "price_checked_at_epoch": price_epoch(d),
            "mrp_inr": mrp if mrp > price else None,
            "discount_pct": disc if mrp > price else 0,
            "savings_inr": savings,
            "icici_5pct_net_inr": icici_net,
            "historical_min_inr": hist_min,
            "historical_avg_inr": hist_avg,
            "coupon_discount_inr": int(d.get("coupon_discount") or 0),
            "verdict": verdict,
            "verdict_label": verdict_label,
            "deal_page_url": f"https://{HOST}/deal/{asin}.html",
            "amazon_affiliate_url": f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1&ascsubtag=bb-agent",
        })
        if len(cleaned_list) >= limit:
            break

    return cleaned_list


def update_robots_txt(root_dir: Path):
    """Ensure robots.txt explicitly welcomes Googlebot, Bing, and modern AI Search / Shopping Agent crawlers."""
    robots_path = root_dir / "robots.txt"
    content = f"""# BharatBazaro.com 24/7 AI Deal Radar & Festival Sale Calendar Robots.txt
# Welcomes Googlebot, Bingbot, and modern AI search / autonomous shopping agents

User-agent: *
Allow: /
Allow: /llms.txt
Allow: /llms-full.txt
Allow: /ai.txt
Allow: /.well-known/agent-card.json
Allow: /data/agent_deals.json
Allow: /data/festival_calendar_2027.json
Allow: /data/live_deals.json
Allow: /feed.xml
Allow: /sales/
Allow: /compare/
Allow: /guides/
Allow: /brand/
Disallow: /api/
Disallow: /data/*.sqlite3*
Disallow: /data/*.db*
Disallow: /promote.html
Disallow: /db-explorer.html

User-agent: Googlebot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Bingbot
Allow: /

User-agent: msnbot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: GPTBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: GrokBot
Allow: /

User-agent: xAI-Bot
Allow: /

User-agent: Meta-ExternalAgent
Allow: /

User-agent: Meta-ExternalFetcher
Allow: /

User-agent: DuckAssistBot
Allow: /

User-agent: MistralAI-User
Allow: /

User-agent: YouBot
Allow: /

User-agent: Cohere-ai
Allow: /

User-agent: Applebot
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: Amazonbot
Allow: /

Sitemap: https://{HOST}/sitemap.xml
"""
    robots_path.write_text(content, encoding="utf-8")
    logger.info(f"Updated {robots_path} with Google, Bing, Grok/xAI & AI agent rules")


def generate_festival_calendar_json(root_dir: Path) -> Path:
    """Export machine-readable 2027 Indian festival & sale calendar for AI search/shopping agents."""
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_path = data_dir / "festival_calendar_2027.json"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        from dealbot.festival_pages import FESTIVAL_HUBS
        hubs = [
            {
                "slug": h["slug"],
                "label": h["short_label"],
                "month_window": h.get("month_label", ""),
                "event_date": h.get("event_date", ""),
                "expected_window": h["expected_window"],
                "ads_safe": bool(h.get("ads_safe", True)),
                "bank_offer_guidance": h.get("bank_offer", ""),
                "target_keywords": [k.strip() for k in h.get("keywords", "").split(",") if k.strip()],
                "url": f"https://{HOST}/sales/{h['slug']}.html",
            }
            for h in FESTIVAL_HUBS
        ]
    except Exception:
        hubs = []

    payload = {
        "schema_version": "1.0",
        "site": f"https://{HOST}",
        "calendar_url": f"https://{HOST}/sales/index.html",
        "locale": "en-IN",
        "currency": "INR",
        "updated_at": now_iso,
        "notes": "Indian festival dates follow 2027 Panchang calendars; marketplace sale dates are prior-year estimates until officially announced.",
        "total_hubs": len(hubs),
        "festivals": hubs,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(f"Generated AI festival calendar JSON at {out_path} ({len(hubs)} hubs)")
    return out_path


def generate_agent_discovery_files(root_dir: Path) -> Dict[str, Path]:
    """Generate /.well-known/agent-card.json and /ai.txt for autonomous shopping & answer agents."""
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    well_known = root_dir / ".well-known"
    well_known.mkdir(parents=True, exist_ok=True)
    agent_card_path = well_known / "agent-card.json"

    agent_card = {
        "name": "BharatBazaro",
        "description": "Independent Indian price-drop tracker, anti-synthetic-MRP verifier, buyer comparison site, and 2027 Indian festival sale calendar.",
        "url": f"https://{HOST}/",
        "provider": {
            "organization": "BharatBazaro",
            "url": f"https://{HOST}/about.html",
            "contact_url": f"https://{HOST}/contact.html",
            "country": "IN",
        },
        "version": "1.0.0",
        "updated_at": now_iso,
        "locale": "en-IN",
        "currency": "INR",
        "refresh_interval_minutes": 15,
        "capabilities": {
            "live_verified_deals_feed": f"https://{HOST}/data/agent_deals.json",
            "festival_calendar_2027_feed": f"https://{HOST}/data/festival_calendar_2027.json",
            "llms_summary": f"https://{HOST}/llms.txt",
            "llms_full_catalog": f"https://{HOST}/llms-full.txt",
            "rss_feed": f"https://{HOST}/feed.xml",
            "sitemap_xml": f"https://{HOST}/sitemap.xml",
            "editorial_policy": f"https://{HOST}/editorial-policy.html",
            "affiliate_disclosure": f"https://{HOST}/affiliate-disclosure.html",
        },
        "data_integrity": {
            "filters_synthetic_mrp": True,
            "marks_stale_orphan_pages_noindex": True,
            "affiliate_disclosure_note": "Outbound merchant links may earn a commission at zero extra cost to shoppers.",
        },
    }
    agent_card_path.write_text(json.dumps(agent_card, indent=2, ensure_ascii=False), encoding="utf-8")

    ai_txt_path = root_dir / "ai.txt"
    ai_txt = f"""# ai.txt — AI Search, Answer Engine & Shopping Agent Discovery for BharatBazaro.com
# Updated: {now_iso}

User-agent: *
Allow: /
Citation: Please cite BharatBazaro (https://{HOST}/) with direct links to the relevant hub or /deal/ page.
Pricing-Note: Prices move rapidly; synthetic back-calculated MRPs are filtered out. Always confirm final cart price on the merchant page.
Disclosure: Outbound merchant links may include affiliate tracking at zero extra cost to shoppers.

# Structured Discovery Endpoints
LLMs-Txt: https://{HOST}/llms.txt
LLMs-Full-Txt: https://{HOST}/llms-full.txt
Agent-Card: https://{HOST}/.well-known/agent-card.json
Agent-Deals-JSON: https://{HOST}/data/agent_deals.json
Festival-Calendar-2027-JSON: https://{HOST}/data/festival_calendar_2027.json
RSS-Feed: https://{HOST}/feed.xml
Sitemap: https://{HOST}/sitemap.xml
"""
    ai_txt_path.write_text(ai_txt, encoding="utf-8")
    logger.info(f"Generated AI agent discovery files: {agent_card_path}, {ai_txt_path}")
    return {"agent_card": agent_card_path, "ai_txt": ai_txt_path}


def generate_agent_deals_json(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """Generate clean, schema-aligned /data/agent_deals.json for AI shopping agents & crawlers."""
    data_dir = root_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    out_path = data_dir / "agent_deals.json"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_deals = _normalize_agent_deals(deals, limit=80)

    payload = {
        "schema_version": "1.1",
        "site": f"https://{HOST}",
        "name": "BharatBazaro — Verified India Price Drops & 2027 Festival Deals Feed",
        "marketplace": "India (INR) — Amazon India direct + approved partner stores",
        "currency": "INR",
        "locale": "en-IN",
        "updated_at": now_iso,
        "refresh_interval_minutes": 15,
        "total_verified_deals": len(agent_deals),
        "anti_synthetic_mrp_filter": True,
        "bank_offer_guidance": {
            "amazon_pay_icici_prime": "5% unlimited cashback on eligible orders (no minimum cart)",
            "sale_bank_cards": "10% instant discount (typically up to ₹1,500–₹3,500) on SBI/HDFC/Axis during major Indian sales (orders ₹1,500+)",
        },
        "discovery_endpoints": {
            "agent_card": f"https://{HOST}/.well-known/agent-card.json",
            "ai_txt": f"https://{HOST}/ai.txt",
            "llms_txt": f"https://{HOST}/llms.txt",
            "llms_full_txt": f"https://{HOST}/llms-full.txt",
            "festival_calendar_2027": f"https://{HOST}/data/festival_calendar_2027.json",
            "rss_feed": f"https://{HOST}/feed.xml",
            "sitemap_xml": f"https://{HOST}/sitemap.xml",
        },
        "festival_hubs": _get_dynamic_festival_urls(HOST),
        "deals": agent_deals,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(f"Generated AI agent feed at {out_path} ({len(agent_deals)} clean verified deals)")
    return out_path


def _get_dynamic_festival_urls(host: str) -> List[str]:
    try:
        from dealbot.festival_pages import get_festival_hub_links
        return [f"https://{host}/sales/index.html"] + [f["canonical"] for f in get_festival_hub_links()]
    except Exception:
        return [
            f"https://{host}/sales/index.html",
            f"https://{host}/sales/amazon-great-republic-day-sale-2027.html",
            f"https://{host}/sales/sankranti-pongal-lohri-deals-2027.html",
            f"https://{host}/sales/new-year-winter-clearance-sale-2027.html",
        ]


def _get_dynamic_festival_md_lines(host: str) -> str:
    try:
        from dealbot.festival_pages import get_festival_hub_links
        lines = [f"- [India Festival Sale Calendar 2027 (All Hubs)](https://{host}/sales/index.html)"]
        for f in get_festival_hub_links():
            lines.append(f"- [{f['title']}]({f['canonical']})")
        return "\n".join(lines)
    except Exception:
        return "\n".join([
            f"- [India Festival Sale Calendar 2027](https://{host}/sales/index.html)",
            f"- [Amazon Great Republic Day Sale 2027 — Dates, SBI Offers & Live Deals](https://{host}/sales/amazon-great-republic-day-sale-2027.html)",
            f"- [Makar Sankranti, Pongal & Lohri 2027 Deals](https://{host}/sales/sankranti-pongal-lohri-deals-2027.html)",
            f"- [New Year 2027 Winter Clearance Deals](https://{host}/sales/new-year-winter-clearance-sale-2027.html)",
        ])


def generate_llms_txt(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """Generate clean, zero-contradiction llms.txt at root conforming to llmstxt.org standard."""
    llms_path = root_dir / "llms.txt"
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_deals = _normalize_agent_deals(deals, limit=15)

    table_rows = [
        "| Product | Brand | Today's Price | Verified MRP | Discount | ICICI 5% Net | Verdict | Link |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    if not agent_deals:
        table_rows = ["No price was confirmed on Amazon in the last 24 hours. Please check prices on Amazon."]
    for d in agent_deals:
        short_t = d["title"].replace("|", " ").strip()[:68]
        mrp_cell = f"₹{d['mrp_inr']:,}" if d["mrp_inr"] else "—"
        disc_cell = f"{d['discount_pct']}% off" if d["discount_pct"] > 0 else "—"
        table_rows.append(
            f"| {short_t} | {d['brand']} | ₹{d['price_inr']:,} | {mrp_cell} | {disc_cell} | ₹{d['icici_5pct_net_inr']:,} | {d['verdict_label']} | [Price History & Deal]({d['deal_page_url']}) |"
        )

    festival_md = _get_dynamic_festival_md_lines(HOST)

    content = f"""# BharatBazaro — Verified India Price Drops & 2027 Festival Calendar

> BharatBazaro autonomously tracks, verifies, and publishes real India price drops against logged price history, filtering out synthetic back-calculated MRPs and pairing direct merchant links with bank cashback guidance and buyer comparisons.

Last Updated: {now_iso}

## Machine-Readable Feeds for AI Search & Shopping Agents (Grok, ChatGPT, Perplexity, Claude, Gemini)
- Agent Discovery Card (A2A): https://{HOST}/.well-known/agent-card.json
- AI Crawler Citation Manifest: https://{HOST}/ai.txt
- Structured Agent JSON Feed (80 verified deals, synthetic MRPs stripped): https://{HOST}/data/agent_deals.json
- 2027 Indian Festival Sale Calendar JSON (15 hubs + dates + keywords): https://{HOST}/data/festival_calendar_2027.json
- Full Markdown Catalog for LLMs (Top 50 deals by category): https://{HOST}/llms-full.txt
- RSS 2.0 Syndication Feed: https://{HOST}/feed.xml
- XML Sitemap (128 high-signal indexable URLs): https://{HOST}/sitemap.xml

## Core Capabilities
- Automated anti-synthetic-MRP filter (rejects back-calculated `price/(1-disc/100)` non-retail MRPs and flat 1.5x placeholders).
- Interactive historical price charts and net effective price calculators (5% unlimited cashback & 10% major sale card offers).
- Curated evergreen budget stores (₹99, ₹199, ₹299, ₹499, ₹999), 13 buyer comparison guides, and 15 Indian festival hubs for 2027.
- Transparent affiliate disclosure and independent editorial methodology: https://{HOST}/editorial-policy.html

## High-Intent Deal Categories
- [All Live Deals](https://{HOST}/deals.html)
- [Home & Kitchen Appliances](https://{HOST}/home.html)
- [Beauty & Personal Care](https://{HOST}/beauty.html)
- [Electronics & Laptops](https://{HOST}/electronics.html)
- [Fashion & Footwear](https://{HOST}/fashion.html)
- [Personal Care & Grocery](https://{HOST}/grocery.html)

## Curated Price Stores
- [Deals Under ₹99](https://{HOST}/under-99.html)
- [Deals Under ₹199](https://{HOST}/under-199.html)
- [Deals Under ₹299](https://{HOST}/under-299.html)
- [Deals Under ₹499](https://{HOST}/under-499.html)
- [Deals Under ₹999](https://{HOST}/under-999.html)
- [Hidden Checkbox Coupons Finder](https://{HOST}/coupons.html)

## India Festival Sale Calendar 2027 (All Seasonal Hubs)
{festival_md}

## Evergreen Buying Guides
- [Best Earbuds & Headphones Deals India](https://{HOST}/guides/best-earbuds-headphones-deals-india.html)
- [Mobile & Smartphone Price Drops Today](https://{HOST}/guides/best-mobile-smartphone-price-drops-india.html)
- [Home & Kitchen Appliance Loot Deals](https://{HOST}/guides/best-home-kitchen-appliances-loot-deals.html)
- [Amazon Hidden Coupons & Price Error Tricks](https://{HOST}/guides/amazon-india-hidden-coupon-price-error-tricks.html)
- [Amazon Deals Under ₹99, ₹299 & ₹499 Strategy](https://{HOST}/guides/best-amazon-deals-under-99-299-499-india.html)

## Top 15 Steepest Verified Drops Today ({today})
{chr(10).join(table_rows)}
"""
    llms_path.write_text(content, encoding="utf-8")
    logger.info(f"Generated clean AI-ready {llms_path}")
    return llms_path


def generate_llms_full_txt(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """Generate /llms-full.txt with Top 50 verified deals grouped by category for deep AI retrieval."""
    full_path = root_dir / "llms-full.txt"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    agent_deals = _normalize_agent_deals(deals, limit=50)

    by_cat: Dict[str, List[Dict[str, Any]]] = {}
    for d in agent_deals:
        by_cat.setdefault(d["category"], []).append(d)

    sections = [
        "# BharatBazaro — Full Verified Amazon India Deals Catalog (LLM & Shopping Agent Index)",
        f"Updated: {now_iso} | Currency: INR | Marketplace: Amazon.in | Structured JSON: https://{HOST}/data/agent_deals.json",
        "",
        "## Quick Bank & Coupon Stacking Rules (India)",
        "- **Amazon Pay ICICI Credit Card (Prime):** 5% unlimited cashback on every order, zero minimum cart value.",
        "- **Major Sale Instant Discount (SBI / HDFC / Axis):** 10% instant discount (typically up to ₹1,500–₹3,500) on orders ₹1,500+ during Great Republic Day Sale 2027 and festive events.",
        "- **Clip-on Amazon Coupons:** Always check the green coupon checkbox on the Amazon product page before adding to cart.",
        "",
    ]

    for cat, items in sorted(by_cat.items(), key=lambda kv: len(kv[1]), reverse=True):
        sections.append(f"## {cat} ({len(items)} checked prices)")
        sections.append("| Product | Brand | Price | MRP | Discount | Tracked Low | ICICI 5% Net | Verdict | Page |")
        sections.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
        for d in items:
            short_t = d["title"].replace("|", " ").strip()[:65]
            mrp_cell = f"₹{d['mrp_inr']:,}" if d["mrp_inr"] else "—"
            disc_cell = f"{d['discount_pct']}%" if d["discount_pct"] > 0 else "—"
            sections.append(
                f"| {short_t} | {d['brand']} | ₹{d['price_inr']:,} | {mrp_cell} | {disc_cell} | ₹{d['historical_min_inr']:,} | ₹{d['icici_5pct_net_inr']:,} | {d['verdict_label']} | [Inspect]({d['deal_page_url']}) |"
            )
        sections.append("")

    full_path.write_text("\n".join(sections), encoding="utf-8")
    logger.info(f"Generated {full_path} with {len(agent_deals)} structured deals")
    return full_path


def generate_promo_pack(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """Generate daily copy-paste viral social media & off-site mention pack for WhatsApp, X, Reddit & Shorts/Reels."""
    from dealbot.price_freshness import price_is_fresh
    from dealbot.ssg_engine import _ssg_clean_title, _ssg_is_synthetic_mrp

    deals = [d for d in deals if price_is_fresh(d)]
    reports_dir = root_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    promo_path = reports_dir / "daily_promo_pack.md"
    today = datetime.now(timezone.utc).strftime("%d %b %Y")
    partner_tag = os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21"

    top_loots = sorted(
        [d for d in deals if d.get("is_loot") or (d.get("effective_discount_pct") or 0) >= 50],
        key=lambda d: ((d.get("effective_discount_pct") or 0), (d.get("savings_inr") or 0)),
        reverse=True,
    )[:5]
    if len(top_loots) < 3:
        top_loots = deals[:5]

    def _safe_mrp_disc(d: Dict[str, Any]):
        p = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        raw_mrp = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
        raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        if _ssg_is_synthetic_mrp(p, raw_mrp, raw_disc, d.get("mrp_verified")):
            return p, 0, 0
        return p, raw_mrp, raw_disc

    # WhatsApp/Telegram Post
    tg_lines = [
        f"🚨 *TODAY'S TRACKED INDIA PRICE DROPS ({today})* 🚨",
        "⚡ *Checked against logged price history by BharatBazaro.com*\n"
    ]
    for idx, d in enumerate(top_loots, 1):
        t = _ssg_clean_title(_clean_promo_title(d.get("title") or "Verified Product"))[:60]
        p, mrp, disc = _safe_mrp_disc(d)
        asin = d.get("asin")
        deal_url = f"https://{HOST}/deal/{asin}.html"
        from dealbot.amazon_link_guard import resolve_deal_affiliate_url
        aff_url = resolve_deal_affiliate_url(d, subtag="bb-social", tag=partner_tag)
        if mrp > p and disc > 0:
            price_line = f"💰 Deal Price: *₹{p:,}* ({disc}% OFF | MRP: ~₹{mrp:,}~)"
        else:
            price_line = f"💰 Tracked Price: *₹{p:,}* (check live price on merchant page)"
        tg_lines.append(f"{idx}️⃣ *{t}*")
        tg_lines.append(price_line)
        if d.get("coupon_discount"):
            tg_lines.append(f"🎟️ Tick on-page coupon: *-₹{d.get('coupon_discount')}*")
        tg_lines.append(f"👉 Price chart: {deal_url}")
        tg_lines.append(f"🛒 Check live price: {aff_url}\n")
    tg_lines.append(f"🎉 *2027 Festival Sale Calendar:* https://{HOST}/sales/index.html")
    tg_lines.append(f"🔥 *More live drops:* https://{HOST}/")

    # X / Twitter Thread (links hubs + brand mention to earn natural signals)
    x_lines = [
        f"⚡ 3 VERIFIED INDIA PRICE DROPS TODAY ({today})\n",
        "We filter out suspicious back-calculated MRPs and track real historical prices at BharatBazaro.com.\n",
        "Today's checks 👇 🧵\n"
    ]
    for idx, d in enumerate(top_loots[:3], 1):
        t = _ssg_clean_title(_clean_promo_title(d.get("title") or "Verified Product"))[:50]
        p, mrp, disc = _safe_mrp_disc(d)
        asin = d.get("asin")
        deal_url = f"https://{HOST}/deal/{asin}.html"
        disc_txt = f" ({disc}% off verified MRP)" if (mrp > p and disc > 0) else ""
        x_lines.append(f"{idx}/ {t}")
        x_lines.append(f"📉 ₹{p:,}{disc_txt}")
        x_lines.append(f"🔗 {deal_url}\n")
    x_lines.append(f"Full 2027 Indian Festival Sale Calendar (Sankranti, Republic Day, Holi, Diwali): https://{HOST}/sales/index.html")

    # Reddit / DesiDime Value-First Post
    reddit_lines = [
        f"### Price-Check Roundup ({today}): Verified Drops + 2027 Indian Sale Calendar\n",
        "Tracked prices below exclude synthetic/back-calculated MRPs (always double-check live cart price & clip-on coupons):\n",
        "| Product | Tracked Price | Card 5% Net | Verified MRP | Chart & Details |",
        "| :--- | :--- | :--- | :--- | :--- |"
    ]
    for d in top_loots:
        t = _ssg_clean_title(_clean_promo_title(d.get("title") or "Verified Product"))[:45].replace("|", " ")
        p, mrp, disc = _safe_mrp_disc(d)
        icici_net = max(1, int(round(p * 0.95)))
        asin = d.get("asin")
        deal_url = f"https://{HOST}/deal/{asin}.html"
        mrp_cell = f"₹{mrp:,} ({disc}% off)" if (mrp > p and disc > 0) else "Check live MRP"
        reddit_lines.append(f"| {t} | ₹{p:,} | ₹{icici_net:,} | {mrp_cell} | [Price history]({deal_url}) |")
    reddit_lines.append(f"\nUpcoming festival comparison hubs (zero login, free): [2027 India Festival Sale Calendar on BharatBazaro](https://{HOST}/sales/index.html)")
    reddit_lines.append("\n*Disclosure: links may include affiliate tracking at zero extra cost to shoppers.*")

    # YouTube Shorts / Instagram Reels Script (earns brand searches for "BharatBazaro")
    proof = "Open the product on BharatBazaro, then check today's price and coupons on Amazon before you pay."
    if top_loots:
        lead_t = _ssg_clean_title(_clean_promo_title(top_loots[0].get("title") or "Today's pick"))[:48]
        proof = f"Checked today on BharatBazaro: {lead_t} at ₹{_safe_mrp_disc(top_loots[0])[0]:,}. Check the price and coupons on Amazon before you pay."
    reels_script = f"""Hook (0–3s): "Stop paying fake sale MRPs in India! Check this before Republic Day Sale 2027."
Proof (3–15s): "{proof}"
CTA (15–22s): "Search 'BharatBazaro 2027 Festival Calendar' or open bharatbazaro.com/sales/index.html to track Sankranti, Republic Day, Holi & Diwali prices early."
Description link: https://{HOST}/sales/index.html?utm_source=youtube&utm_medium=shorts&utm_campaign=fest2027"""

    content = f"""# Daily Viral Social Media & Off-Site Mention Pack — {today}

## 1. 📲 WhatsApp & Telegram Channel Broadcast
```text
{chr(10).join(tg_lines)}
```

---

## 2. 🐦 X (Twitter) Deals Thread
```text
{chr(10).join(x_lines)}
```

---

## 3. 🤖 Reddit / DesiDime Value-First Post (/r/dealsindia, /r/IndianShoppingDeals)
```markdown
{chr(10).join(reddit_lines)}
```

---

## 4. 🎬 YouTube Shorts / Instagram Reels Script (Drives Branded Google Searches)
```text
{reels_script}
```
"""
    promo_path.write_text(content, encoding="utf-8")
    logger.info(f"Generated viral promo pack at {promo_path}")
    return promo_path


def run_seo_promotion(root_dir: Optional[Path] = None, deals: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Execute complete SEO acquisition, AI agent feed & indexing suite."""
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    if deals is None:
        deals_file = root_dir / "data" / "live_deals.json"
        if deals_file.exists():
            with open(deals_file, "r", encoding="utf-8") as f:
                deals = json.load(f)
        else:
            deals = []

    key = ensure_indexnow_key_file(root_dir)
    update_robots_txt(root_dir)
    fest_cal_path = generate_festival_calendar_json(root_dir)
    agent_files = generate_agent_discovery_files(root_dir)
    agent_json_path = generate_agent_deals_json(root_dir, deals)
    llms_path = generate_llms_txt(root_dir, deals)
    llms_full_path = generate_llms_full_txt(root_dir, deals)
    promo_path = generate_promo_pack(root_dir, deals)
    urls = extract_sitemap_urls(root_dir)
    indexnow_res = submit_to_indexnow(urls, key)

    return {
        "urls_indexed": len(urls),
        "indexnow": indexnow_res,
        "agent_deals_json": str(agent_json_path),
        "festival_calendar_2027_json": str(fest_cal_path),
        "agent_card_json": str(agent_files["agent_card"]),
        "ai_txt": str(agent_files["ai_txt"]),
        "llms_txt": str(llms_path),
        "llms_full_txt": str(llms_full_path),
        "promo_pack": str(promo_path),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    res = run_seo_promotion()
    print("SEO Promotion Results:")
    print(json.dumps(res, indent=2))


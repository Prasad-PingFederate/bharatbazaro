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
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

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
    Submit URLs to IndexNow endpoints (IndexNow.org, Bing, Yandex).
    Fails gracefully if network/offline.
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

    results = {}
    for ep in INDEXNOW_ENDPOINTS:
        try:
            req = urllib.request.Request(
                ep,
                data=data,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                code = resp.getcode()
                results[ep] = {"status": "success", "code": code}
                logger.info(f"IndexNow submitted {len(urls)} URLs to {ep} (HTTP {code})")
        except urllib.error.HTTPError as e:
            code = e.code
            try:
                e.close()
            except Exception:
                pass
            results[ep] = {"status": "http_error", "code": code}
            logger.warning(f"IndexNow HTTP error on {ep}: {code}")
        except Exception as e:
            results[ep] = {"status": "error", "error": str(e)}
            logger.debug(f"IndexNow request skipped or network timeout on {ep}: {e}")

    return results


def update_robots_txt(root_dir: Path):
    """Ensure robots.txt explicitly welcomes Googlebot and AI Search crawlers."""
    robots_path = root_dir / "robots.txt"
    content = f"""# BharatBazaro.com 24/7 AI Deal Radar Robots.txt
# Welcome Googlebot, AI Search Engines, and Verified Crawlers

User-agent: *
Allow: /
Disallow: /api/
Disallow: /data/*.sqlite3*
Disallow: /data/*.db*

User-agent: Googlebot
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Amazonbot
Allow: /

User-agent: Bingbot
Allow: /

Sitemap: https://{HOST}/sitemap.xml
"""
    robots_path.write_text(content, encoding="utf-8")
    logger.info(f"Updated {robots_path} with AI search crawler rules")


def generate_llms_txt(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """Generate llms.txt at root conforming to llmstxt.org standard."""
    llms_path = root_dir / "llms.txt"
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    top_deals_md = []
    for d in deals[:10]:
        t = d.get("title") or "Amazon Deal"
        p = d.get("effective_price") or d.get("list_price") or 0
        mrp = d.get("mrp") or d.get("original_price")
        disc = d.get("effective_discount_pct") or d.get("discount_pct") or 0
        asin = d.get("asin")
        mrp_text = f" from ₹{mrp:,}" if mrp and isinstance(mrp, (int, float)) and mrp > p else ""
        top_deals_md.append(f"- [{t}](https://{HOST}/deal/{asin}.html): ₹{p:,} ({disc}% off{mrp_text})")

    compare_md = []
    try:
        from dealbot.comparison_pages import get_comparison_hub_links
        for c in get_comparison_hub_links():
            compare_md.append(f"- [{c['title']}](https://{HOST}{c['url']})")
    except Exception:
        pass

    content = f"""# BharatBazaro — Independent Amazon India Price Verification & Buyer Comparison Guides

> BharatBazaro tracks live price drops, verifies 90-day price history, and publishes side-by-side Indian buyer comparison guides across Home & Kitchen, Winter Appliances, Footwear, Smart Home, and Gifting.

## Core Capabilities
- Live Amazon India price verification and 90-day historical price tracking.
- Side-by-side Indian buyer comparison guides with wattage, warranty, and budget verdicts.
- Seasonal Indian shopping hubs for Christmas, Winter Appliances, Sankranti, and Republic Day.
- Transparent E-E-A-T editorial standards: https://{HOST}/editorial-policy.html

## Machine-Readable Feeds
- Live Deals JSON: https://{HOST}/data/live_deals.json
- RSS 2.0 Feed: https://{HOST}/feed.xml
- XML Sitemap: https://{HOST}/sitemap.xml

## Side-by-Side Indian Buyer Comparison Guides
{chr(10).join(compare_md) if compare_md else f"- [Water Heaters & Geysers Comparison](https://{HOST}/compare/best-water-heaters-geysers-india-2026.html)"}

## Live & Upcoming India Sale Hubs (Dec 2026 – Jan 2027)
- [Christmas & Secret Santa Gifts Under ₹500 & ₹1,000 (Dec 2026)](https://{HOST}/sales/christmas-secret-santa-gifts-india-2026.html)
- [Winter Appliances Clearance Deals 2026 (Geysers, Blankets & Humidifiers)](https://{HOST}/sales/winter-appliances-clearance-deals-2026.html)
- [Amazon Great Republic Day Sale 2027 — Dates, SBI Offers & Live Deals](https://{HOST}/sales/amazon-great-republic-day-sale-2027.html)
- [Makar Sankranti, Pongal & Lohri 2027 Amazon India Deals](https://{HOST}/sales/sankranti-pongal-lohri-deals-2027.html)
- [New Year 2027 Winter Clearance Deals](https://{HOST}/sales/new-year-winter-clearance-sale-2027.html)

## High-Intent Deal Categories & Trust Pages
- [All Live Deals](https://{HOST}/deals.html)
- [Home & Kitchen Appliances](https://{HOST}/home.html)
- [Beauty & Personal Care](https://{HOST}/beauty.html)
- [Electronics & Audio](https://{HOST}/electronics.html)
- [Fashion & Footwear](https://{HOST}/fashion.html)
- [About BharatBazaro](https://{HOST}/about.html)
- [Editorial Policy](https://{HOST}/editorial-policy.html)
- [Affiliate Disclosure](https://{HOST}/affiliate-disclosure.html)

## Top Sample Verified Deals Today ({today})
{chr(10).join(top_deals_md)}
"""
    llms_path.write_text(content, encoding="utf-8")
    logger.info(f"Generated {llms_path}")
    return llms_path


def _estimate_commission_pct(deal: Dict[str, Any]) -> float:
    """Estimate realistic Amazon India Associates commission rate by product category."""
    text = f"{deal.get('category', '')} {deal.get('title', '')}".lower()
    if any(k in text for k in ("washing machine", "refrigerator", "fridge", "air conditioner", "dishwasher", "microwave", "television", "smart tv")):
        return 4.0
    if any(k in text for k in ("fashion", "shoe", "sneaker", "sandal", "slipper", "watch", "bag", "apparel", "brief", "luggage")):
        return 8.5
    if any(k in text for k in ("beauty", "skin", "serum", "shampoo", "lotion", "grooming", "trimmer", "hair")):
        return 8.0
    if any(k in text for k in ("home", "kitchen", "cookware", "kettle", "kadhai", "mixer", "lunch", "bottle", "flask", "geyser", "water heater", "blanket", "humidifier", "iron", "massager", "pillow", "furniture", "safe")):
        return 7.0
    if any(k in text for k in ("laptop", "mobile", "phone", "camera", "earbud", "headphone", "router", "ssd", "dash")):
        return 2.5
    return 5.0


def _clean_promo_title(raw: str) -> str:
    t = re.sub(r"^\[[^\]]+\]\s*", "", str(raw or "").strip())
    t = re.sub(r"^(?:LOOT\s*DEAL|FLASH\s*DEAL)\s*[:\-–]\s*", "", t, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", t).strip()


def generate_promo_pack(root_dir: Path, deals: List[Dict[str, Any]]) -> Path:
    """
    Generate Track B High-Commission Daily Distribution Pack:
    - Reports Markdown (/reports/daily_promo_pack.md)
    - Structured JSON feed (/data/track_b_pack.json) consumed by /track-b.html
    Prioritizes ₹1,000–₹8,500 high-conversion, high-commission picks (6%-9% Home/Kitchen/Winter/Fashion/Beauty).
    """
    reports_dir = root_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    promo_path = reports_dir / "daily_promo_pack.md"
    today = datetime.now(timezone.utc).strftime("%d %b %Y")
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    partner_tag = os.getenv("AMAZON_AFFILIATE_TAG") or os.getenv("AMAZON_PARTNER_TAG") or "dammaiprasad-21"

    enriched: List[Dict[str, Any]] = []
    seen_asins = set()
    for d in deals:
        asin = str(d.get("asin") or "").strip().upper()
        if not asin or asin in seen_asins or bool(d.get("is_expired")):
            continue
        price = float(d.get("effective_price") or d.get("list_price") or 0)
        mrp = float(d.get("mrp") or d.get("original_price") or 0)
        disc = float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)
        if price <= 0:
            continue
        seen_asins.add(asin)
        comm_pct = _estimate_commission_pct(d)
        est_comm_inr = round(price * (comm_pct / 100.0))
        savings = max(0, round(mrp - price)) if mrp > price else 0
        enriched.append({
            "asin": asin,
            "title": _clean_promo_title(d.get("title") or "Amazon Product"),
            "category": str(d.get("category") or "Deals"),
            "price": round(price),
            "mrp": round(mrp) if mrp > price else round(price),
            "discount_pct": round(disc),
            "savings_inr": savings,
            "commission_pct": comm_pct,
            "est_commission_inr": est_comm_inr,
            "image_url": str(d.get("image_url") or ""),
            "deal_url": f"https://{HOST}/deal/{asin}.html",
            "amazon_url": f"https://www.amazon.in/dp/{asin}?tag={partner_tag}&linkCode=ll1&ascsubtag=bb-trackb",
        })

    # Prioritize sweet-spot viral impulse-buy picks (₹1,000–₹8,500, 6%-9% rate, >=40% off)
    sweet_spot = sorted(
        [x for x in enriched if 1000 <= x["price"] <= 8500 and x["commission_pct"] >= 6.0 and x["discount_pct"] >= 35],
        key=lambda x: (min(x["est_commission_inr"], 500) * 1.4 + x["discount_pct"] * 3.0),
        reverse=True,
    )
    high_ticket_other = sorted(
        [x for x in enriched if x["price"] >= 1000 and x not in sweet_spot],
        key=lambda x: (min(x["est_commission_inr"], 600) * 1.2 + x["discount_pct"] * 2.0),
        reverse=True,
    )
    top_picks = (sweet_spot + high_ticket_other)[:12]

    # Load comparison & seasonal hubs for Track B distribution
    comparison_hubs: List[Dict[str, str]] = []
    try:
        from dealbot.comparison_pages import get_comparison_hub_links
        comparison_hubs = get_comparison_hub_links()
    except Exception:
        comparison_hubs = []

    seasonal_hubs: List[Dict[str, str]] = []
    try:
        from dealbot.festival_pages import get_festival_hub_links
        seasonal_hubs = get_festival_hub_links()[:2]
    except Exception:
        seasonal_hubs = []

    # Save structured JSON for /track-b.html
    track_b_payload = {
        "generated_at": today_iso,
        "partner_tag": partner_tag,
        "top_high_commission": top_picks,
        "all_ranked": sorted(enriched, key=lambda x: x["est_commission_inr"], reverse=True)[:60],
        "comparison_hubs": comparison_hubs,
        "seasonal_hubs": seasonal_hubs,
    }
    (root_dir / "data" / "track_b_pack.json").write_text(
        json.dumps(track_b_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 1. WhatsApp / Telegram High-Commission Broadcast (₹1,000+ focus)
    tg_lines = [
        f"🔥 *TODAY'S TOP VERIFIED AMAZON INDIA DROPS ({today})*",
        "💰 *High-Value Home, Winter & Gifting Picks (Verified Live)*\n",
    ]
    for idx, x in enumerate(top_picks[:5], 1):
        mrp_str = f" | MRP ~₹{x['mrp']:,}~" if x["mrp"] > x["price"] else ""
        tg_lines.append(f"{idx}. *{x['title'][:64]}*")
        tg_lines.append(f"   Price: *₹{x['price']:,}* ({x['discount_pct']}% OFF{mrp_str})")
        tg_lines.append(f"   Buy on Amazon App: {x['amazon_url']}\n")
    tg_lines.append(f"🎄 *Christmas & Secret Santa Gift Guide (Dec 2026):* https://{HOST}/sales/christmas-secret-santa-gifts-india-2026.html")
    tg_lines.append(f"⚖️ *Compare Geysers, Cookware & Winter Picks:* https://{HOST}/compare/best-water-heaters-geysers-india-2026.html")

    # 2. 20-Second YouTube Shorts / Instagram Reels Script (Hero #1 High-Commission Pick)
    hero = top_picks[0] if top_picks else None
    if hero:
        reel_script = f"""TITLE: {hero['discount_pct']}% OFF on {hero['title'][:48]}! (₹{hero['price']:,} Live Deal)

[0–3s HOOK — Show slashed MRP ₹{hero['mrp']:,} -> ₹{hero['price']:,}]
"Wait before paying ₹{hero['mrp']:,} on Amazon India — this exact {hero['title'][:38]} just dropped to ₹{hero['price']:,}!"

[3–12s VALUE PROOF — Show product photo + verified savings ₹{hero['savings_inr']:,}]
"That is a flat {hero['discount_pct']}% verified price drop, saving you ₹{hero['savings_inr']:,} right now. Check for any green coupon checkbox and 5% Amazon Pay ICICI cashback at checkout."

[12–20s CTA — Point to Pinned Comment / Bio]
"Direct Amazon App link and full side-by-side comparison are in the pinned comment & bio at BharatBazaro.com. Grab it before stock resets!"

PINNED COMMENT:
Direct Amazon India Link: {hero['amazon_url']}
Full Comparison Guide: https://{HOST}/compare/best-water-heaters-geysers-india-2026.html
#AmazonIndiaDeals #IndianShopping #WinterDealsIndia #ChristmasGiftsIndia #BharatBazaro"""
    else:
        reel_script = f"Explore live verified Amazon India deals at https://{HOST}"

    # 3. Pinterest India Pin Pack
    pin_lines = [
        f"PIN 1 TITLE: Best Secret Santa & Christmas Gifts Under ₹500 & ₹1,000 in India (2026)",
        f"DESCRIPTION: Practical, gender-neutral office Secret Santa & family Christmas gift ideas on Amazon India — verified under ₹500 & ₹1,000 with Prime delivery.",
        f"DESTINATION URL: https://{HOST}/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html\n",
        f"PIN 2 TITLE: Best Storage Water Heaters & Geysers in India (Dec 2026) — 10L vs 15L",
        f"DESCRIPTION: Compare top Havells 10L & 15L BEE 4-Star and 5-Star storage geysers for Indian winter bathrooms with live Amazon price drops.",
        f"DESTINATION URL: https://{HOST}/compare/best-water-heaters-geysers-india-2026.html",
    ]

    # 4. Reddit / Quora Clean Comparison Table
    reddit_lines = [
        f"### Verified High-Value Amazon India Price Drops ({today})\n",
        "| Product | Live Price | Verified MRP | Discount | Direct Comparison / Breakdown |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for x in top_picks[:5]:
        reddit_lines.append(
            f"| {x['title'][:46]} | ₹{x['price']:,} | ₹{x['mrp']:,} | {x['discount_pct']}% Off | [Check Breakdown]({x['deal_url']}) |"
        )
    reddit_lines.append(f"\nSide-by-side Indian buyer comparisons: [BharatBazaro Comparisons](https://{HOST}/#comparisonHubs)")

    content = f"""# Track B High-Commission Daily Promo Pack — {today}

> Focus: **₹1,000+ High-Commission Deals (6%–9% Home, Kitchen, Winter, Footwear & Gifting)** + **Buyer Comparison Hubs**.
> Interactive Video Reel & Pin Exporter: `https://{HOST}/track-b.html`

## 1. 📲 WhatsApp & Telegram High-Ticket Broadcast
```text
{chr(10).join(tg_lines)}
```

---

## 2. 🎬 20-Second YouTube Shorts / Instagram Reels Script
```text
{reel_script}
```

---

## 3. 📌 Pinterest India Daily Pin Pack
```text
{chr(10).join(pin_lines)}
```

---

## 4. 💬 Reddit / Quora Comparison Table
```markdown
{chr(10).join(reddit_lines)}
```
"""
    promo_path.write_text(content, encoding="utf-8")
    logger.info(f"Generated Track B promo pack at {promo_path} and data/track_b_pack.json")
    return promo_path


def run_seo_promotion(root_dir: Optional[Path] = None, deals: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Execute complete SEO acquisition & Track B syndication pack generation."""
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
    llms_path = generate_llms_txt(root_dir, deals)
    promo_path = generate_promo_pack(root_dir, deals)
    urls = extract_sitemap_urls(root_dir)
    indexnow_res = submit_to_indexnow(urls, key)

    return {
        "urls_indexed": len(urls),
        "indexnow": indexnow_res,
        "llms_txt": str(llms_path),
        "promo_pack": str(promo_path),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    res = run_seo_promotion()
    print("SEO Promotion Results:")
    print(json.dumps(res, indent=2))


"""Brand hubs and the daily Amazon-deals URL. Called from the hourly SSG."""

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealbot.price_freshness import PRICE_GUARD_SNIPPET

logger = logging.getLogger(__name__)

BRAND_PAGES = (
    ("boat", "boAt", ("boat",), "Live boAt earbuds, headphones, smartwatches & soundbar deals on Amazon India today with verified price drops and coupons."),
    ("samsung", "Samsung", ("samsung",), "Today's verified Samsung Galaxy phones, tablets, SSDs, monitors & smart TVs on Amazon India with tracked price drop history."),
    ("havells", "Havells", ("havells",), "Verified Havells fans, geysers, irons, induction cooktops & home appliances on Amazon India at today's lowest tracked prices."),
    ("oneplus", "OnePlus", ("oneplus", "one plus"), "Real OnePlus & Nord smartphones, earbuds, tablets & accessories on Amazon India — only verified discounts and price drops."),
    ("sony", "Sony", ("sony",), "Track verified Amazon India price drops on Sony WH/WF headphones, Bravia TVs, speakers & cameras updated live every hour."),
    ("philips", "Philips", ("philips",), "Best Philips trimmers, grooming kits, air fryers, irons & home appliances on Amazon India with verified live price drops."),
    ("xiaomi", "Xiaomi", ("xiaomi", "redmi", "poco"), "Verified Amazon India deals on Xiaomi, Redmi & Poco smartphones, power banks, earbuds & smart TVs updated throughout the day."),
    ("apple", "Apple", ("apple", "iphone", "ipad", "airpods", "macbook"), "Live Amazon India price drop tracker for Apple iPhone, iPad, MacBook, AirPods & accessories with verified bank and MRP checks."),
    ("milton", "Milton", ("milton",), "Verified Milton thermosteel flasks, insulated bottles, tiffins & kitchenware deals on Amazon India updated live every day."),
    ("prestige", "Prestige", ("prestige",), "Best Prestige pressure cookers, induction cooktops, mixer grinders & cookware deals on Amazon India with verified price drops."),
    ("puma", "Puma", ("puma",), "Verified Amazon India discounts on Puma running shoes, sneakers, sportswear, backpacks & apparel updated live every hour."),
    ("lifelong", "Lifelong", ("lifelong",), "Verified Lifelong home appliances, mixer grinders, massage guns, humidifiers & kitchen cookware price drops on Amazon India."),
    ("crompton", "Crompton", ("crompton",), "Best Crompton ceiling fans, dry irons, water heaters, LED battens & home appliances on Amazon India with verified price drops."),
    ("pigeon", "Pigeon", ("pigeon", "stovekraft"), "Verified Pigeon by Stovekraft cookware, stainless bottles, kettles & kitchen essentials on Amazon India at lowest tracked prices."),
    ("wonderchef", "Wonderchef", ("wonderchef",), "Top Wonderchef Nutri-Blend mixer grinders, cookware sets & kitchen appliances on Amazon India with verified live price drops."),
    ("zebronics", "Zebronics", ("zebronics",), "Verified Zebronics soundbars, keyboards, speakers & PC accessories on Amazon India with live price drop tracking."),
    ("amazon-basics", "Amazon Basics", ("amazon basics", "amazonbasics"), "Verified Amazon Basics cables, home safes, kitchenware & everyday essentials on Amazon India with tracked price drops."),
    ("fire-boltt", "Fire-Boltt", ("fire-boltt", "fire boltt", "fireboltt"), "Today's verified Fire-Boltt smartwatch deals on Amazon India with Bluetooth calling, AMOLED displays & tracked lowest prices."),
    ("beardo", "Beardo", ("beardo",), "Verified Beardo grooming kits, perfumes, trimmers & men's skincare deals on Amazon India with live discounts & coupons."),
    ("hp", "HP", ("hp", "hewlett"), "Live Amazon India price drops on HP laptops, printers, keyboards, mice & accessories with bank offer and MRP verification."),
    ("timex", "Timex", ("timex",), "Verified Timex analog & chronograph watch deals for men and women on Amazon India with tracked historical price drops."),
    ("bata", "Bata", ("bata",), "Best Bata formal shoes, sneakers, sandals & footwear discounts on Amazon India updated live with verified price checks."),
    ("cello", "Cello", ("cello",), "Verified Cello water bottles, casserole sets, lunch boxes & home storage deals on Amazon India with live price drops."),
    ("cetaphil", "Cetaphil", ("cetaphil",), "Verified Cetaphil gentle cleansers, moisturisers & skincare deals on Amazon India with tracked lowest prices & coupons."),
    ("van-heusen", "Van Heusen", ("van heusen",), "Verified Van Heusen shirts, trousers, innerwear & fashion deals on Amazon India updated live with discount checks."),
    ("acer", "Acer", ("acer",), "Live Amazon India price drops on Acer laptops, monitors & gaming accessories with verified discounts and bank offers."),
    ("ant-esports", "Ant Esports", ("ant esports",), "Verified Ant Esports gaming keyboards, mice, cabinets & PC gear on Amazon India with tracked historical price drops."),
)

SITE = "https://bharatbazaro.com"
AMAZON_TAG = "dammaiprasad-21"


def _money(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return ""
    if number <= 0:
        return ""
    return f"₹{int(number):,}"


def _deal_discount(d: Dict[str, Any]) -> float:
    for key in ("effective_discount_pct", "discount_pct", "discount_percent", "discount"):
        raw = d.get(key)
        if raw in (None, ""):
            continue
        try:
            return float(raw)
        except (TypeError, ValueError):
            continue
    return 0.0


def _brand_hit(d: Dict[str, Any], tokens: tuple) -> bool:
    blob = f"{d.get('brand') or ''} {d.get('title') or ''}".lower()
    return any(re.search(rf"\b{re.escape(token)}\b", blob) for token in tokens)


def _seo_card(d: Dict[str, Any], idx: int, subtag: str = "bb-seo") -> str:
    import html as html_lib
    from dealbot.ssg_engine import _ssg_clean_title, _ssg_is_placeholder_title, _ssg_is_synthetic_mrp

    raw_title = _ssg_clean_title(d.get("title") or "")
    if _ssg_is_placeholder_title(raw_title):
        return ""
    title = html_lib.escape(raw_title)
    asin = str(d.get("asin") or "").strip()
    eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)))
    raw_mrp = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
    raw_disc = int(_deal_discount(d) or 0)
    if _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, d.get("mrp_verified")):
        mrp = ""
        disc = 0
    else:
        mrp = _money(raw_mrp)
        disc = raw_disc if raw_disc > 0 else (int(round(((raw_mrp - eff_price) / raw_mrp) * 100)) if raw_mrp > eff_price else 0)

    price = _money(eff_price) or "Check price"
    from dealbot.amazon_link_guard import resolve_deal_affiliate_url
    aff = str(d.get("affiliate_url") or "")
    if not aff or "amazon.in/dp/" in aff.lower() and (d.get("link_status") == "fallback_search" or d.get("asin_verified") is False):
        aff = resolve_deal_affiliate_url(d, subtag=subtag)
    elif not aff:
        aff = resolve_deal_affiliate_url(d, subtag=subtag)
    if "amazon.in" in aff.lower():
        # Per-page ascsubtag so Associates reports show which page earned the sale.
        aff = re.sub(r"([?&])ascsubtag=[^&]*&?", r"\1", aff).rstrip("?&")
        aff = f"{aff}{'&' if '?' in aff else '?'}ascsubtag={subtag}"
    aff = html_lib.escape(aff, quote=True)
    deal_href = f"/deal/{asin}.html" if asin else aff

    svg_placeholder = "/fallback-deal.svg"
    raw_img = str(d.get("image_url") or d.get("image") or "")
    img = svg_placeholder if (not raw_img or "/images/P/" in raw_img) else html_lib.escape(raw_img, quote=True)
    img_fallback = f"if(this.naturalWidth<=1||this.naturalHeight<=1){{this.onload=null;this.src='{svg_placeholder}';}}"

    prio = 'fetchpriority="high" decoding="async"' if idx < 3 else 'loading="lazy" decoding="async"'
    badge = (
        f'<span class="bb-fresh-only" style="background:#ef4444;color:#fff;padding:3px 8px;border-radius:6px;font-weight:700;font-size:12px;">{disc}% OFF</span>'
        if disc > 0
        else '<span style="background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:700;font-size:12px;">VERIFIED DEAL</span>'
    )
    mrp_html = f'<del style="color:#94a3b8;font-size:13px;margin-left:6px;">{mrp}</del>' if mrp else ""
    from dealbot.price_freshness import fresh_scope_attr, price_block_html
    price_html = price_block_html(
        d,
        f'<div style="font-size:20px;font-weight:800;color:#22c55e;">{price} {mrp_html}</div>',
        aff,
        asof_css="font-size:11px;color:#94a3b8;margin:4px 0 12px;line-height:1.35;",
        cta_css="display:block;font-weight:700;color:#38bdf8;text-decoration:none;margin-bottom:12px;",
    )
    if not fresh_scope_attr(d):
        badge = '<span style="background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:700;font-size:12px;">AMAZON DEAL</span>'
    return (
        f'<article class="deal-card"{fresh_scope_attr(d)} style="background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;">'
        f'<div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">{badge}'
        '</div>'
        f'<a href="{deal_href}" style="display:block;text-align:center;background:#fff;border-radius:8px;padding:12px;margin-bottom:12px;">'
        f'<img src="{img}" alt="{title}" width="200" height="200" {prio} onload="{img_fallback}" onerror="this.onerror=null;this.src=\'{svg_placeholder}\';" style="object-fit:contain;max-height:180px;width:auto;margin:0 auto;" /></a>'
        f'<h2 style="font-size:15px;line-height:1.4;margin:0 0 10px;"><a href="{deal_href}" style="color:#f8fafc;text-decoration:none;">{title}</a></h2></div>'
        f'<div>{price_html}'
        f'<a href="{aff}" target="_blank" rel="nofollow sponsored noopener" style="display:block;text-align:center;background:#f97316;color:#fff;font-weight:700;padding:10px;border-radius:8px;text-decoration:none;">View Deal on Amazon ↗</a></div></article>'
    )


def get_active_brands(deals: Optional[List[Dict[str, Any]]] = None, min_deals: int = 3) -> List[Dict[str, Any]]:
    """Return metadata for brand hubs that have enough live verified deals to avoid thin-page SEO penalties."""
    safe_deals = [d for d in (deals or []) if isinstance(d, dict) and not (d.get("is_expired") or d.get("status") == "expired")]
    active: List[Dict[str, Any]] = []
    for slug, name, tokens, desc in BRAND_PAGES:
        matched = [d for d in safe_deals if _brand_hit(d, tokens)]
        if len(matched) >= min_deals:
            active.append({
                "slug": slug,
                "name": name,
                "url": f"/brand/{slug}.html",
                "canonical": f"{SITE}/brand/{slug}.html",
                "count": len(matched),
                "description": desc,
            })
    active.sort(key=lambda b: b["count"], reverse=True)
    return active


def _brand_editorial_and_faq(name: str, slug: str, matched: List[Dict[str, Any]], today_human: str):
    """Build unique, genuinely useful brand buying-guide HTML + FAQPage schema items."""
    prices = [
        int(round(float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)))
        for d in matched
    ]
    prices = [p for p in prices if p > 0]
    discounts = [int(round(_deal_discount(d))) for d in matched if _deal_discount(d) > 0]
    min_price = min(prices) if prices else 0
    max_disc = max(discounts) if discounts else 0
    avg_disc = int(round(sum(discounts) / len(discounts))) if discounts else 0

    # No current price in FAQ text/schema (crawler-cached); point to Amazon instead.
    min_price_txt = "today's price on Amazon"
    disc_txt = f"up to {max_disc}% off" if max_disc > 0 else "verified live Amazon discounts"
    avg_txt = f"{avg_disc}% average markdown" if avg_disc > 0 else "tracked markdowns"

    faqs = [
        (
            f"How does BharatBazaro verify {name} price drops on Amazon India?",
            f"Every {name} listing on this page is tracked continuously by our self-hosted 90-day price history radar on Amazon.in. We compare today's effective selling price against recorded historical lows and verified MRP so inflated fake discounts are filtered out automatically.",
        ),
        (
            f"How can I save extra on {name} deals today ({today_human})?",
            f"Click any verified {name} product page to inspect its 90-day interactive price chart, check for clip-on Amazon checkbox coupons before adding to cart, and stack eligible Indian bank instant discounts (Amazon Pay ICICI 5% unlimited cashback, SBI, or HDFC card offers) at checkout.",
        ),
        (
            f"What if a {name} product I want is above my budget right now?",
            f"Open the product's price history page on BharatBazaro and set a free target price drop alert. You can also join our Telegram and WhatsApp live radar channels to get instant alerts whenever {name} prices hit a new all-time low on Amazon India.",
        ),
    ]

    faq_cards = "\n".join(
        f'<details open style="background:#0f172a;border:1px solid #334155;border-radius:10px;padding:14px 16px;">'
        f'<summary style="font-weight:700;color:#f8fafc;cursor:pointer;font-size:15px;">{q}</summary>'
        f'<p style="color:#cbd5e1;font-size:14px;line-height:1.65;margin:10px 0 0;">{a}</p>'
        f'</details>'
        for q, a in faqs
    )

    editorial_html = f"""
    <section style="margin-top:36px;background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;">
      <h2 style="font-size:20px;margin:0 0 12px;color:#f8fafc;">{name} Amazon India Price Tracker &amp; Buying Guide ({today_human})</h2>
      <p style="color:#cbd5e1;font-size:14px;line-height:1.7;margin:0 0 14px;">
        BharatBazaro is currently tracking <strong>{len(matched)} verified {name} deal{'s' if len(matched) != 1 else ''}</strong> on Amazon India, with savings {disc_txt} ({avg_txt}). Unlike static coupon blogs that leave expired prices online for weeks, our autonomous radar refreshes Amazon India listings throughout the day and removes out-of-stock or overpriced items automatically.
      </p>
      <p style="color:#cbd5e1;font-size:14px;line-height:1.7;margin:0 0 18px;">
        Before buying any {name} product, tap the deal title above to open its dedicated <strong>90-day interactive price trend chart</strong>, check whether the current price sits near its lowest recorded level, and view net effective pricing with Indian credit card cashback and clip-on coupons. Looking for budget picks across other brands? Explore our <a href="/under-499.html" style="color:#38bdf8;">Under ₹499 Store</a>, <a href="/home.html" style="color:#38bdf8;">Home &amp; Kitchen Loots</a>, <a href="/beauty.html" style="color:#38bdf8;">Beauty &amp; Grooming Deals</a>, or <a href="/coupons.html" style="color:#38bdf8;">Hidden Amazon Coupons</a>.
      </p>
      <h3 style="font-size:16px;margin:0 0 12px;color:#fbbf24;">Frequently Asked Questions — {name} Deals on Amazon.in</h3>
      <div style="display:grid;gap:12px;">
        {faq_cards}
      </div>
    </section>
    """

    faq_ld = {
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in faqs
        ],
    }
    return editorial_html, faq_ld


def _shell(
    title: str,
    h1: str,
    subtitle: str,
    canonical: str,
    cards_html: str,
    schema: str,
    today_slug: str,
    today_human: str,
    robots: str = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1",
    active_brands: Optional[List[Dict[str, Any]]] = None,
    editorial_html: str = "",
) -> str:
    import html as html_lib
    from dealbot.ssg_engine import analytics_tags, cuelinks_tags

    brand_links = "".join(
        f'<a href="{b["url"]}" style="color:#e2e8f0;text-decoration:none;">{html_lib.escape(b["name"])}</a>'
        for b in (active_brands or [])[:8]
    )
    nav = (
        f'<a href="/deals/{today_slug}.html" style="color:#38bdf8;text-decoration:none;font-weight:700;">Today\'s Deals</a>'
        '<a href="/home.html" style="color:#e2e8f0;text-decoration:none;">Home &amp; Kitchen</a>'
        '<a href="/beauty.html" style="color:#e2e8f0;text-decoration:none;">Beauty</a>'
        '<a href="/fashion.html" style="color:#e2e8f0;text-decoration:none;">Fashion</a>'
        '<a href="/electronics.html" style="color:#e2e8f0;text-decoration:none;">Electronics</a>'
        '<a href="/under-499.html" style="color:#e2e8f0;text-decoration:none;">Under ₹499</a>'
        f'{brand_links}'
    )
    footer_brands = " | ".join(
        f'<a href="{b["url"]}" style="color:#38bdf8;text-decoration:none;">{html_lib.escape(b["name"])} Deals</a>'
        for b in (active_brands or [])
    )
    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(subtitle)}" />
  <meta name="geo.region" content="IN" />
  <link rel="canonical" href="{canonical}" />
  <link rel="alternate" hreflang="en-IN" href="{canonical}" />
  <link rel="alternate" hreflang="x-default" href="{canonical}" />
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml" />
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt" />
  <meta name="robots" content="{robots}" />
  {analytics_tags()}
  <meta property="og:title" content="{html_lib.escape(title)}" />
  <meta property="og:description" content="{html_lib.escape(subtitle)}" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:locale" content="en_IN" />
  <meta property="og:image" content="{SITE}/og-banner.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:type" content="website" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html_lib.escape(title)}" />
  <meta name="twitter:description" content="{html_lib.escape(subtitle)}" />
  <meta name="twitter:image" content="{SITE}/og-banner.png" />
  <link rel="stylesheet" href="/style.css" />
  <script type="application/ld+json">{schema}</script>
  {PRICE_GUARD_SNIPPET}
</head>
<body style="background:#0f172a;color:#f8fafc;font-family:system-ui,-apple-system,sans-serif;margin:0;">
  <header style="background:#1e293b;border-bottom:1px solid #334155;padding:16px 24px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
    <a href="/" style="color:#f97316;font-size:22px;font-weight:900;text-decoration:none;">BharatBazaro</a>
    <nav style="display:flex;flex-wrap:wrap;gap:14px;font-size:14px;">{nav}</nav>
  </header>
  <div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;text-align:center;font-size:0.78rem;color:#cbd5e1;">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>
  <main style="max-width:1200px;margin:0 auto;padding:24px;">
    <nav aria-label="Breadcrumb" style="font-size:13px;color:#94a3b8;margin-bottom:14px;">
      <a href="/" style="color:#38bdf8;text-decoration:none;">Home</a> &gt; <span>{html_lib.escape(h1)}</span>
    </nav>
    <h1 style="font-size:28px;margin-bottom:8px;">{html_lib.escape(h1)}</h1>
    <p style="color:#94a3b8;margin-bottom:24px;">{html_lib.escape(subtitle)} Updated {today_human} IST.</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px;">{cards_html}</div>
    {editorial_html}
    <section aria-label="Amazon India Lightning Deals and Coupons" style="margin-top:28px;padding:20px;border-radius:14px;background:#1e293b;border:1px solid #334155;">
      <h2 style="font-size:17px;margin:0 0 8px;color:#f8fafc;">🛒 Looking for something else on Amazon India?</h2>
      <p style="font-size:13px;color:#94a3b8;margin:0 0 14px;">Open Amazon's official Lightning Deals or Free Coupon Hub directly in the Amazon Shopping App to unlock today's extra savings:</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;">
        <a href="https://www.amazon.in/gp/goldbox?tag={AMAZON_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-goldbox-brand" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#16a34a;color:#fff;font-weight:700;font-size:13px;text-decoration:none;">⚡ Amazon Today's Deals ↗</a>
        <a href="https://www.amazon.in/b?node=15325111031&amp;tag={AMAZON_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-coupons-brand" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#fbbf24;font-weight:700;font-size:13px;text-decoration:none;">🎟️ Clip Free Amazon Coupons ↗</a>
        <a href="https://www.amazon.in/s?k=best+sellers+india&amp;tag={AMAZON_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-top-brand" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#e2e8f0;font-weight:700;font-size:13px;text-decoration:none;">🔥 Top Bestsellers on Amazon ↗</a>
      </div>
    </section>
  </main>
  <footer style="text-align:center;padding:30px 16px;color:#64748b;font-size:13px;border-top:1px solid #1e293b;margin-top:40px;">
    <p>As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Prices and availability are subject to change.</p>
    <p style="margin-top:8px;"><a href="/" style="color:#38bdf8;">Home</a> | <a href="/deals.html" style="color:#38bdf8;">All Deals</a> | <a href="/compare/best-water-heaters-geysers-india-2026.html" style="color:#38bdf8;">Comparisons</a> | <a href="/about.html" style="color:#38bdf8;">About</a> | <a href="/editorial-policy.html" style="color:#38bdf8;">Editorial Policy</a> | <a href="/affiliate-disclosure.html" style="color:#38bdf8;">Disclosure</a> | <a href="/privacy-policy.html" style="color:#38bdf8;">Privacy</a> | <a href="/terms-of-service.html" style="color:#38bdf8;">Terms</a> | <a href="/contact.html" style="color:#38bdf8;">Contact</a></p>
    {f'<p style="margin-top:8px;">{footer_brands}</p>' if footer_brands else ''}
  </footer>
  {cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>
</body>
</html>
"""


def generate_brand_and_daily_pages(deals: Optional[List[Dict[str, Any]]] = None, root_dir: Optional[Path] = None) -> List[str]:
    """Write /brand/*.html and /deals/YYYY-MM-DD.html. Returns indexable canonical URLs for the sitemap."""
    from dealbot.ssg_engine import visitor_rank

    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    today_slug = now.strftime("%Y-%m-%d")
    today_human = now.strftime("%d %B %Y")
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent
    if not deals:
        live = root_dir / "data" / "live_deals.json"
        if live.exists():
            loaded = json.loads(live.read_text(encoding="utf-8"))
            deals = loaded if isinstance(loaded, list) else []
    deals = [d for d in (deals or []) if isinstance(d, dict)]
    ranked = sorted(deals, key=visitor_rank, reverse=True)
    active_brands = get_active_brands(ranked)
    urls: List[str] = []

    brand_dir = root_dir / "brand"
    brand_dir.mkdir(parents=True, exist_ok=True)
    for slug, name, tokens, desc in BRAND_PAGES:
        matched = [d for d in ranked if _brand_hit(d, tokens)][:24]
        amz_brand_url = f"https://www.amazon.in/s?k={slug}&rh=p_72%3A1318476031&s=review-rank&tag={AMAZON_TAG}&linkCode=ll2&ascsubtag=bb-brand-{slug}"
        amz_50_url = f"https://www.amazon.in/s?k={slug}&rh=p_72%3A1318476031%2Cp_8%3A50-95&tag={AMAZON_TAG}&linkCode=ll2&ascsubtag=bb-brand-{slug}-50"
        brand_cta_box = (
            f'<div style="grid-column:1/-1;background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #f59e0b;border-radius:12px;padding:18px 20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;">'
            f'<div><div style="font-size:16px;font-weight:800;color:#fbbf24;">🛒 Looking for more {name} deals on Amazon India?</div>'
            f'<div style="font-size:13px;color:#cbd5e1;margin-top:4px;">Unlock the full Amazon.in {name} catalog pre-filtered for 4★ &amp; Above customer ratings and verified price drops.</div></div>'
            f'<div style="display:flex;flex-wrap:wrap;gap:10px;">'
            f'<a href="{amz_brand_url}" target="_blank" rel="nofollow sponsored noopener" style="background:#f97316;color:#fff;font-weight:800;font-size:14px;padding:10px 16px;border-radius:8px;text-decoration:none;">Shop All 4★+ {name} on Amazon ↗</a>'
            f'<a href="{amz_50_url}" target="_blank" rel="nofollow sponsored noopener" style="background:#059669;color:#fff;font-weight:800;font-size:14px;padding:10px 16px;border-radius:8px;text-decoration:none;">🔥 50%+ OFF {name} Loots ↗</a>'
            f'</div></div>'
        )
        canonical = f"{SITE}/brand/{slug}.html"
        if matched:
            cards = "\n".join(_seo_card(d, i, subtag="bb-brand") for i, d in enumerate(matched)) + "\n" + brand_cta_box
            editorial_html, faq_ld = _brand_editorial_and_faq(name, slug, matched, today_human)
            from dealbot.ssg_engine import _ssg_clean_title
            list_items = [
                {
                    "@type": "ListItem",
                    "position": idx,
                    "name": _ssg_clean_title(d.get("title") or f"{name} Deal"),
                    "url": f"{SITE}/deal/{str(d.get('asin') or '').strip()}.html",
                }
                for idx, d in enumerate(matched, 1)
                if d.get("asin")
            ]
            schema_graph = [
                {
                    "@type": "CollectionPage",
                    "name": f"{name} Amazon India deals today",
                    "description": desc,
                    "url": canonical,
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                        {"@type": "ListItem", "position": 2, "name": f"{name} Deals", "item": canonical},
                    ],
                },
                faq_ld,
            ]
            if list_items:
                schema_graph.append({
                    "@type": "ItemList",
                    "name": f"Verified {name} Deals on Amazon India",
                    "numberOfItems": len(list_items),
                    "itemListElement": list_items,
                })
            schema = json.dumps({"@context": "https://schema.org", "@graph": schema_graph}, ensure_ascii=False)
            if len(matched) >= 3:
                robots_meta = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
                urls.append(canonical)
            else:
                # Keep <3 deal hubs accessible to users while preventing thin-page SEO drag
                robots_meta = "noindex, follow"
        else:
            # 0-deal brand shell: keep accessible for users, mark noindex so Google never throttles crawl budget on empty hubs
            cards = (
                brand_cta_box +
                f'<p style="grid-column:1/-1;color:#94a3b8;margin-top:8px;">No tracked {name} flash price drop in this batch — use the buttons above to browse live 4★+ {name} discounts on Amazon.in, or '
                f'<a href="/" style="color:#38bdf8;">browse all {len(ranked)} verified deals on our live radar</a>.</p>'
            )
            editorial_html = ""
            schema = json.dumps(
                {
                    "@context": "https://schema.org",
                    "@graph": [
                        {
                            "@type": "CollectionPage",
                            "name": f"{name} Amazon India deals today",
                            "description": desc,
                            "url": canonical,
                        },
                        {
                            "@type": "BreadcrumbList",
                            "itemListElement": [
                                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                                {"@type": "ListItem", "position": 2, "name": f"{name} Deals", "item": canonical},
                            ],
                        },
                    ],
                },
                ensure_ascii=False,
            )
            robots_meta = "noindex, follow"

        (brand_dir / f"{slug}.html").write_text(
            _shell(
                f"{name} Deals Today on Amazon India | BharatBazaro",
                f"{name} Deals on Amazon India",
                desc,
                canonical,
                cards,
                schema,
                today_slug,
                today_human,
                robots=robots_meta,
                active_brands=active_brands,
                editorial_html=editorial_html,
            ),
            encoding="utf-8",
        )

    daily_dir = root_dir / "deals"
    daily_dir.mkdir(parents=True, exist_ok=True)
    archive_dates = sorted(
        (p.stem for p in daily_dir.glob("*.html") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem) and p.stem != today_slug),
        reverse=True,
    )
    archive_links_html = ""
    if archive_dates:
        pills = "".join(
            f'<a href="/deals/{d}.html" style="display:inline-block;padding:6px 12px;border-radius:8px;background:#0f172a;border:1px solid #334155;color:#38bdf8;font-size:13px;font-weight:600;text-decoration:none;">{d}</a>'
            for d in archive_dates[:30]
        )
        archive_links_html = (
            '\n    <nav aria-label="Recent Daily Digests" style="margin-top:20px;background:#1e293b;border:1px solid #334155;border-radius:14px;padding:18px 24px;">'
            '\n      <h3 style="font-size:15px;margin:0 0 10px;color:#fbbf24;">Recent Daily Deal Digests</h3>'
            f'\n      <div style="display:flex;flex-wrap:wrap;gap:8px;">{pills}</div>'
            '\n    </nav>'
        )
    top = ranked[:24]
    cards = "\n".join(_seo_card(d, i, subtag="bb-daily") for i, d in enumerate(top)) or "<p>No live deals in this cycle.</p>"
    daily_url = f"{SITE}/deals/{today_slug}.html"
    from dealbot.ssg_engine import _ssg_clean_title
    daily_list_items = [
        {
            "@type": "ListItem",
            "position": idx,
            "name": _ssg_clean_title(d.get("title") or "Amazon Deal"),
            "url": f"{SITE}/deal/{str(d.get('asin') or '').strip()}.html",
        }
        for idx, d in enumerate(top, 1)
        if d.get("asin")
    ]
    daily_editorial = f"""
    <section style="margin-top:36px;background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;">
      <h2 style="font-size:20px;margin:0 0 12px;color:#f8fafc;">Daily Amazon India Price Drop Digest — {today_human}</h2>
      <p style="color:#cbd5e1;font-size:14px;line-height:1.7;margin:0;">
        This daily roundup highlights the top 24 conversion-ranked Amazon India price drops verified by BharatBazaro's 24/7 self-hosted price history engine on {today_human}. Each listing links to a dedicated 90-day price chart page where you can inspect lowest recorded prices, stackable clip-on coupons, and Indian bank instant discount breakdowns.
      </p>
    </section>{archive_links_html}
    """
    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Article",
                    "headline": f"Amazon India Deals Today ({today_human}): Verified Price Drops",
                    "datePublished": f"{today_slug}T06:00:00+05:30",
                    "dateModified": now.isoformat(),
                    "image": [f"{SITE}/og-banner.png"],
                    "author": {"@type": "Organization", "name": "BharatBazaro"},
                    "publisher": {"@type": "Organization", "name": "BharatBazaro", "url": SITE},
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                        {"@type": "ListItem", "position": 2, "name": f"Amazon Deals Today ({today_human})", "item": daily_url},
                    ],
                },
                {
                    "@type": "ItemList",
                    "name": f"Top Amazon India Deals for {today_human}",
                    "numberOfItems": len(daily_list_items),
                    "itemListElement": daily_list_items,
                },
            ],
        },
        ensure_ascii=False,
    )
    (daily_dir / f"{today_slug}.html").write_text(
        _shell(
            f"Amazon Deals Today ({today_human}) | BharatBazaro",
            f"Amazon Deals Today ({today_human})",
            f"Today's top verified Amazon India price drops, all-time lows, and hidden checkbox coupons for {today_human} with 90-day price history.",
            daily_url,
            cards,
            schema,
            today_slug,
            today_human,
            active_brands=active_brands,
            editorial_html=daily_editorial,
        ),
        encoding="utf-8",
    )
    urls.append(daily_url)
    logger.info("Wrote %s brand pages (%s active in sitemap) and %s", len(BRAND_PAGES), len(active_brands), daily_url)
    return urls


def generate_grok_brand_and_daily_pages(deals_list=None, root_dir=None):
    """Alias for the earlier script name. Always writes inside the repo, not the process cwd."""
    return generate_brand_and_daily_pages(deals_list, root_dir or Path(__file__).resolve().parent.parent)

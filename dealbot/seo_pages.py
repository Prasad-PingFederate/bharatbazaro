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
    ("boat", "boAt", ("boat",), "boAt earbuds, headphones, smart watches and speakers on Amazon India. See today's price on Amazon before you buy."),
    ("samsung", "Samsung", ("samsung",), "Samsung Galaxy phones, tablets, SSDs, monitors and smart TVs on Amazon India. See today's price on Amazon before you buy."),
    ("havells", "Havells", ("havells",), "Havells fans, geysers, irons, induction cooktops and home appliances on Amazon India. See today's price on Amazon before you buy."),
    ("oneplus", "OnePlus", ("oneplus", "one plus"), "OnePlus and Nord phones, earbuds, tablets and accessories on Amazon India. See today's price on Amazon before you buy."),
    ("sony", "Sony", ("sony",), "Sony headphones, Bravia TVs, speakers and cameras on Amazon India. See today's price on Amazon before you buy."),
    ("philips", "Philips", ("philips",), "Philips trimmers, grooming kits, air fryers, irons and home appliances on Amazon India. See today's price on Amazon before you buy."),
    ("xiaomi", "Xiaomi", ("xiaomi", "redmi", "poco"), "Xiaomi, Redmi and Poco phones, power banks, earbuds and smart TVs on Amazon India. See today's price on Amazon before you buy."),
    ("apple", "Apple", ("apple", "iphone", "ipad", "airpods", "macbook"), "Apple iPhone, iPad, MacBook, AirPods and accessories on Amazon India. See today's price on Amazon before you buy."),
    ("milton", "Milton", ("milton",), "Milton flasks, insulated bottles, tiffins and kitchenware on Amazon India. See today's price on Amazon before you buy."),
    ("prestige", "Prestige", ("prestige",), "Prestige pressure cookers, induction cooktops, mixer grinders and cookware on Amazon India. See today's price on Amazon before you buy."),
    ("puma", "Puma", ("puma",), "Puma running shoes, sneakers, sportswear and backpacks on Amazon India. See today's price on Amazon before you buy."),
    ("lifelong", "Lifelong", ("lifelong",), "Lifelong mixer grinders, massage guns, humidifiers and home appliances on Amazon India. See today's price on Amazon before you buy."),
    ("crompton", "Crompton", ("crompton",), "Crompton ceiling fans, dry irons, water heaters and LED battens on Amazon India. See today's price on Amazon before you buy."),
    ("pigeon", "Pigeon", ("pigeon", "stovekraft"), "Pigeon cookware, steel bottles, kettles and kitchen basics on Amazon India. See today's price on Amazon before you buy."),
    ("wonderchef", "Wonderchef", ("wonderchef",), "Wonderchef Nutri-Blend mixers, cookware sets and kitchen appliances on Amazon India. See today's price on Amazon before you buy."),
    ("zebronics", "Zebronics", ("zebronics",), "Zebronics soundbars, keyboards, speakers and PC accessories on Amazon India. See today's price on Amazon before you buy."),
    ("amazon-basics", "Amazon Basics", ("amazon basics", "amazonbasics"), "Amazon Basics cables, home safes, kitchenware and everyday basics on Amazon India. See today's price on Amazon before you buy."),
    ("fire-boltt", "Fire-Boltt", ("fire-boltt", "fire boltt", "fireboltt"), "Fire-Boltt smart watches with Bluetooth calling and AMOLED displays on Amazon India. See today's price on Amazon before you buy."),
    ("beardo", "Beardo", ("beardo",), "Beardo grooming kits, perfumes, trimmers and skincare for men on Amazon India. See today's price on Amazon before you buy."),
    ("hp", "HP", ("hp", "hewlett"), "HP laptops, printers, keyboards, mice and bags on Amazon India. See today's price on Amazon before you buy."),
    ("timex", "Timex", ("timex",), "Timex analog and chronograph watches for men and women on Amazon India. See today's price on Amazon before you buy."),
    ("bata", "Bata", ("bata",), "Bata formal shoes, sneakers and sandals on Amazon India. See today's price on Amazon before you buy."),
    ("cello", "Cello", ("cello",), "Cello water bottles, casserole sets, lunch boxes and dinner sets on Amazon India. See today's price on Amazon before you buy."),
    ("cetaphil", "Cetaphil", ("cetaphil",), "Cetaphil cleansers, moisturisers and baby care on Amazon India. See today's price on Amazon before you buy."),
    ("van-heusen", "Van Heusen", ("van heusen",), "Van Heusen shirts, trousers and innerwear on Amazon India. See today's price on Amazon before you buy."),
    ("acer", "Acer", ("acer",), "Acer laptops, monitors, backpacks and accessories on Amazon India. See today's price on Amazon before you buy."),
    ("ant-esports", "Ant Esports", ("ant esports",), "Ant Esports gaming keyboards, mice, cabinets and PC gear on Amazon India. See today's price on Amazon before you buy."),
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
    from dealbot.shop_design import card
    return card(d, subtag, eager=(idx < 2))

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
    faqs = [
        (
            f"Where do I see today's {name} price?",
            "On Amazon. The button under each product takes you there. We show a price here only if we checked it in the last 24 hours, with the time of the check.",
        ),
        (
            f"How can I pay less for {name} products?",
            "Look for a coupon box next to the price on Amazon and tick it before you add the product to your cart. Then check if your bank has an offer on the payment page.",
        ),
        (
            f"Why are only some {name} products here?",
            f"This page is a small selection. The button at the top opens all {name} products on Amazon.",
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
      <h2>Before you buy {name}</h2>
      <p>Compare the model number with the one on the box, and read on Amazon who sells the product and who gives the warranty. The MRP is only the highest allowed price, so compare the real price with similar products.</p>
      <p>More to look at: <a href="/under-499.html">Under ₹499</a>, <a href="/home.html">Home and kitchen</a>, <a href="/beauty.html">Beauty</a> and <a href="/coupons.html">Coupons</a>.</p>
      <h3 style="font-size:16px;margin:0 0 12px;color:#fbbf24;">Questions about {name}</h3>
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
    top_link: str = "",
) -> str:
    import html as html_lib
    from dealbot.ssg_engine import analytics_tags
    from dealbot.shop_design import DISCLOSURE, _page, footer, header

    clean_cards = re.sub(r'\s+style="[^"]*"', "", cards_html)
    clean_ed = re.sub(r'\s+style="[^"]*"', "", editorial_html)
    clean_ed = clean_ed.replace("<section>", '<section class="hub-editorial">')
    brand_links = "".join(
        f'<a class="hub-link-chip" href="{b["url"]}">{html_lib.escape(b["name"])}</a>'
        for b in (active_brands or [])
    )
    head = f"""<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#064e5b">
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(subtitle)}">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt">
  <meta name="robots" content="{robots}">
  {analytics_tags()}
  <meta property="og:title" content="{html_lib.escape(title)}">
  <meta property="og:description" content="{html_lib.escape(subtitle)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:locale" content="en_IN">
  <meta property="og:image" content="{SITE}/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:type" content="website">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(title)}">
  <meta name="twitter:description" content="{html_lib.escape(subtitle)}">
  <meta name="twitter:image" content="{SITE}/og-banner.png">
  <link rel="stylesheet" href="/style.css">
  <link rel="stylesheet" href="/shop-hub.css">
  <script type="application/ld+json">{schema}</script>
  {PRICE_GUARD_SNIPPET}
</head>"""

    body = f"""{header()}
{DISCLOSURE}
<main id="main" class="wrap">
  <nav class="hub-crumbs" aria-label="Breadcrumb">
    <a href="/">Home</a> <span>/</span> <span>{html_lib.escape(h1)}</span>
  </nav>
  <div class="hub-head">
    <h1>{html_lib.escape(h1)}</h1>
    <p class="hub-lead">{html_lib.escape(subtitle)}</p>
    <p class="hub-byline"><span>Updated {today_human} IST</span><a href="/deals/{today_slug}.html">Today's page</a></p>
  </div>
  {top_link}
  <section class="shelf" aria-label="Products">
    <h2>Picks to check</h2>
    <div class="grid">{clean_cards}</div>
  </section>
  {clean_ed}
  <section class="hub-cta-box" aria-label="More on Amazon India">
    <h3>Browse more on Amazon India</h3>
    <p>Check current prices and coupons directly on Amazon.in.</p>
    <div class="hub-cta-row">
      <a class="hub-btn-primary" href="https://www.amazon.in/gp/goldbox?tag={AMAZON_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-goldbox-brand" target="_blank" rel="sponsored nofollow noopener">Today's deals on Amazon</a>
      <a class="hub-btn-secondary" href="https://www.amazon.in/b?node=15325111031&amp;tag={AMAZON_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-coupons-brand" target="_blank" rel="sponsored nofollow noopener">Amazon coupons</a>
    </div>
  </section>
  {f'<section class="hub-section" aria-label="Brands"><h2>Browse brands</h2><div class="hub-links">{brand_links}</div></section>' if brand_links else ''}
</main>
{footer()}"""
    return _page(head, body, "hub")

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

    from dealbot.shop_design import REL, amazon_search_url, esc

    brand_dir = root_dir / "brand"
    brand_dir.mkdir(parents=True, exist_ok=True)
    for slug, name, tokens, desc in BRAND_PAGES:
        matched = [d for d in ranked if _brand_hit(d, tokens)][:24]
        canonical = f"{SITE}/brand/{slug}.html"
        if matched:
            cards = "\n".join(_seo_card(d, i, subtag="bb-brand") for i, d in enumerate(matched))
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
                    "name": f"{name} products on Amazon India",
                    "numberOfItems": len(list_items),
                    "itemListElement": list_items,
                })
            schema = json.dumps({"@context": "https://schema.org", "@graph": schema_graph}, ensure_ascii=False).replace("<", "\\u003c")
            if len(matched) >= 3:
                robots_meta = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
                urls.append(canonical)
            else:
                # Keep <3 deal hubs accessible to users while preventing thin-page SEO drag
                robots_meta = "noindex, follow"
        else:
            # 0-deal brand shell: keep accessible for users, mark noindex so Google never throttles crawl budget on empty hubs
            cards = (
                f'<p>No tracked {name} listing right now — browse <a href="/">all {len(ranked)} listings</a>.</p>' if False else f'<p style="grid-column:1/-1;">We have no {name} product on our shelf right now. The button above opens all {name} products on Amazon, or '
                f'<a href="/" style="color:#38bdf8;">look at our other products</a>.</p>'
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
                top_link=(f'<p class="center"><a class="buy wide" href="{esc(amazon_search_url(name, f"bb-brand-{slug}-all"))}" {REL}>'
                          f'All {esc(name)} products on Amazon</a></p>'),
            ),
            encoding="utf-8",
        )

    daily_dir = root_dir / "deals"
    daily_dir.mkdir(parents=True, exist_ok=True)
    archive_dates = sorted(
        (p.stem for p in daily_dir.glob("*.html") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem) and p.stem != today_slug
         and p.stem >= "2027-01-02"),  # older days have the old design and lead to /deals.html (vercel.json)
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
      <h2 style="font-size:20px;margin:0 0 12px;color:#f8fafc;">Products on our shelf, {today_human}</h2>
      <p style="color:#cbd5e1;font-size:14px;line-height:1.7;margin:0;">
        24 products from our shelf on {today_human}. We show a price only if we checked it in the last 24 hours. The price on Amazon applies.
      </p>
    </section>{archive_links_html}
    """
    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Article",
                    "headline": f"Amazon India Deals Today ({today_human}): Curated Picks",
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
            f"Today's curated Amazon India deal picks, category highlights, and shopping tips for {today_human}. Always confirm live prices on Amazon.",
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

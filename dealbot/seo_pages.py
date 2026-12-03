"""Brand hubs and the daily Amazon-deals URL. Called from the hourly SSG."""

import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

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
)

SITE = "https://bharatbazaro.com"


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


def _seo_card(d: Dict[str, Any], idx: int) -> str:
    import html as html_lib
    from dealbot.ssg_engine import _ssg_is_placeholder_title, _ssg_is_synthetic_mrp

    raw_title = html_lib.unescape(str(d.get("title") or "")).strip()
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
    aff = str(d.get("affiliate_url") or "")
    if not aff and asin:
        aff = f"https://www.amazon.in/dp/{asin}?tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-seo"
    if not aff:
        aff = "https://www.amazon.in/?tag=dammaiprasad-21"
    aff = html_lib.escape(aff, quote=True)
    deal_href = f"/deal/{asin}.html" if asin else aff

    svg_placeholder = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg=="
    raw_img = str(d.get("image_url") or d.get("image") or "")
    img = svg_placeholder if (not raw_img or "/images/P/" in raw_img) else html_lib.escape(raw_img, quote=True)
    img_fallback = f"if(this.naturalWidth<=1||this.naturalHeight<=1){{this.onload=null;this.src='{svg_placeholder}';}}"

    prio = 'fetchpriority="high" decoding="async"' if idx < 3 else 'loading="lazy" decoding="async"'
    badge = (
        f'<span style="background:#ef4444;color:#fff;padding:3px 8px;border-radius:6px;font-weight:700;font-size:12px;">{disc}% OFF</span>'
        if disc > 0
        else '<span style="background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:700;font-size:12px;">VERIFIED DEAL</span>'
    )
    mrp_html = f'<del style="color:#94a3b8;font-size:13px;margin-left:6px;">{mrp}</del>' if mrp else ""
    return (
        '<article class="deal-card" style="background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;">'
        f'<div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">{badge}'
        '<span style="color:#38bdf8;font-size:12px;">Verified live</span></div>'
        f'<a href="{deal_href}" style="display:block;text-align:center;background:#fff;border-radius:8px;padding:12px;margin-bottom:12px;">'
        f'<img src="{img}" alt="{title}" width="200" height="200" {prio} onload="{img_fallback}" onerror="this.onerror=null;this.src=\'{svg_placeholder}\';" style="object-fit:contain;max-height:180px;width:auto;margin:0 auto;" /></a>'
        f'<h2 style="font-size:15px;line-height:1.4;margin:0 0 10px;"><a href="{deal_href}" style="color:#f8fafc;text-decoration:none;">{title}</a></h2></div>'
        f'<div><div style="font-size:20px;font-weight:800;color:#22c55e;margin-bottom:12px;">{price} {mrp_html}</div>'
        f'<a href="{aff}" target="_blank" rel="nofollow sponsored noopener" style="display:block;text-align:center;background:#f97316;color:#fff;font-weight:700;padding:10px;border-radius:8px;text-decoration:none;">View Deal on Amazon ↗</a></div></article>'
    )


def _shell(title: str, h1: str, subtitle: str, canonical: str, cards_html: str, schema: str, today_slug: str, today_human: str) -> str:
    import html as html_lib
    from dealbot.ssg_engine import analytics_tags

    nav = (
        f'<a href="/deals/{today_slug}.html" style="color:#38bdf8;text-decoration:none;font-weight:700;">Amazon deals today</a>'
        '<a href="/under-499.html" style="color:#e2e8f0;text-decoration:none;">Under 499</a>'
        '<a href="/brand/boat.html" style="color:#e2e8f0;text-decoration:none;">boAt</a>'
        '<a href="/brand/samsung.html" style="color:#e2e8f0;text-decoration:none;">Samsung</a>'
        '<a href="/brand/havells.html" style="color:#e2e8f0;text-decoration:none;">Havells</a>'
        '<a href="/brand/oneplus.html" style="color:#e2e8f0;text-decoration:none;">OnePlus</a>'
    )
    return f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(subtitle)}" />
  <link rel="canonical" href="{canonical}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
  {analytics_tags()}
  <meta property="og:title" content="{html_lib.escape(title)}" />
  <meta property="og:description" content="{html_lib.escape(subtitle)}" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:image" content="{SITE}/og-banner.png" />
  <meta property="og:type" content="website" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="stylesheet" href="/style.css" />
  <script type="application/ld+json">{schema}</script>
</head>
<body style="background:#0f172a;color:#f8fafc;font-family:system-ui,-apple-system,sans-serif;margin:0;">
  <header style="background:#1e293b;border-bottom:1px solid #334155;padding:16px 24px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
    <a href="/" style="color:#f97316;font-size:22px;font-weight:900;text-decoration:none;">BharatBazaro</a>
    <nav style="display:flex;flex-wrap:wrap;gap:14px;font-size:14px;">{nav}</nav>
  </header>
  <main style="max-width:1200px;margin:0 auto;padding:24px;">
    <h1 style="font-size:28px;margin-bottom:8px;">{html_lib.escape(h1)}</h1>
    <p style="color:#94a3b8;margin-bottom:24px;">{html_lib.escape(subtitle)} Updated {today_human} IST.</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px;">{cards_html}</div>
  </main>
  <footer style="text-align:center;padding:30px 16px;color:#64748b;font-size:13px;border-top:1px solid #1e293b;margin-top:40px;">
    <p>As an Amazon Associate I earn from qualifying purchases. Prices and availability are subject to change.</p>
    <p><a href="/" style="color:#38bdf8;">Home</a> | <a href="/sitemap.xml" style="color:#38bdf8;">Sitemap</a></p>
  </footer>
</body>
</html>
"""


def generate_brand_and_daily_pages(deals: Optional[List[Dict[str, Any]]] = None, root_dir: Optional[Path] = None) -> List[str]:
    """Write /brand/*.html and /deals/YYYY-MM-DD.html. Returns canonical URLs for the sitemap."""
    from dealbot.ssg_engine import visitor_rank

    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    today_slug = now.strftime("%Y-%m-%d")
    today_human = now.strftime("%d %B %Y")
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent
    if not deals:
        live = root_dir / "data" / "live_deals.json"
        if live.exists():
            loaded = json.loads(live.read_text(encoding="utf-8"))
            deals = loaded if isinstance(loaded, list) else []
    deals = [d for d in (deals or []) if isinstance(d, dict)]
    ranked = sorted(deals, key=visitor_rank, reverse=True)
    urls: List[str] = []

    brand_dir = root_dir / "brand"
    brand_dir.mkdir(parents=True, exist_ok=True)
    for slug, name, tokens, desc in BRAND_PAGES:
        matched = [d for d in ranked if _brand_hit(d, tokens)][:24]
        amz_brand_url = f"https://www.amazon.in/s?k={slug}&rh=p_72%3A1318476031&s=review-rank&tag=dammaiprasad-21&linkCode=ll2&ascsubtag=bb-brand-{slug}"
        amz_50_url = f"https://www.amazon.in/s?k={slug}&rh=p_72%3A1318476031%2Cp_8%3A50-95&tag=dammaiprasad-21&linkCode=ll2&ascsubtag=bb-brand-{slug}-50"
        brand_cta_box = (
            f'<div style="grid-column:1/-1;background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid #f59e0b;border-radius:12px;padding:18px 20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;">'
            f'<div><div style="font-size:16px;font-weight:800;color:#fbbf24;">🛒 Looking for more {name} deals on Amazon India?</div>'
            f'<div style="font-size:13px;color:#cbd5e1;margin-top:4px;">Unlock the full Amazon.in {name} catalog pre-filtered for 4★ &amp; Above customer ratings and verified price drops.</div></div>'
            f'<div style="display:flex;flex-wrap:wrap;gap:10px;">'
            f'<a href="{amz_brand_url}" target="_blank" rel="nofollow sponsored noopener" style="background:#f97316;color:#fff;font-weight:800;font-size:14px;padding:10px 16px;border-radius:8px;text-decoration:none;">Shop All 4★+ {name} on Amazon ↗</a>'
            f'<a href="{amz_50_url}" target="_blank" rel="nofollow sponsored noopener" style="background:#059669;color:#fff;font-weight:800;font-size:14px;padding:10px 16px;border-radius:8px;text-decoration:none;">🔥 50%+ OFF {name} Loots ↗</a>'
            f'</div></div>'
        )
        if matched:
            cards = "\n".join(_seo_card(d, i) for i, d in enumerate(matched)) + "\n" + brand_cta_box
        else:
            cards = (
                brand_cta_box +
                f'<p style="grid-column:1/-1;color:#94a3b8;margin-top:8px;">No tracked {name} flash price drop in this hourly batch — use the buttons above to browse live 4★+ {name} discounts on Amazon.in, or '
                '<a href="/" style="color:#38bdf8;">browse all 187 verified deals on our live radar</a>.</p>'
            )
        canonical = f"{SITE}/brand/{slug}.html"
        schema = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "name": f"{name} Amazon India deals today",
                "description": desc,
                "url": canonical,
            },
            ensure_ascii=False,
        )
        (brand_dir / f"{slug}.html").write_text(
            _shell(
                f"{name} deals today on Amazon India | BharatBazaro",
                f"{name} deals on Amazon India",
                desc,
                canonical,
                cards,
                schema,
                today_slug,
                today_human,
            ),
            encoding="utf-8",
        )
        urls.append(canonical)

    daily_dir = root_dir / "deals"
    daily_dir.mkdir(parents=True, exist_ok=True)
    for old in daily_dir.glob("*.html"):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", old.stem) and old.stem != today_slug:
            old.unlink()
    top = ranked[:24]
    cards = "\n".join(_seo_card(d, i) for i, d in enumerate(top)) or "<p>No live deals in this cycle.</p>"
    daily_url = f"{SITE}/deals/{today_slug}.html"
    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": f"Amazon deals today ({today_human}): verified price drops in India",
            "datePublished": f"{today_slug}T06:00:00+05:30",
            "dateModified": now.isoformat(),
            "image": [f"{SITE}/og-banner.png"],
            "author": {"@type": "Organization", "name": "BharatBazaro"},
            "publisher": {"@type": "Organization", "name": "BharatBazaro", "url": SITE},
        },
        ensure_ascii=False,
    )
    (daily_dir / f"{today_slug}.html").write_text(
        _shell(
            f"Amazon deals today ({today_human}) | BharatBazaro",
            f"Amazon deals today ({today_human})",
            f"Verified Amazon India price drops and coupons for {today_human}.",
            daily_url,
            cards,
            schema,
            today_slug,
            today_human,
        ),
        encoding="utf-8",
    )
    urls.append(daily_url)
    if (daily_dir / f"{yesterday}.html").exists():
        urls.append(f"{SITE}/deals/{yesterday}.html")
    logger.info("Wrote %s brand pages and %s", len(BRAND_PAGES), daily_url)
    return urls


def generate_grok_brand_and_daily_pages(deals_list=None, root_dir=None):
    """Alias for the earlier script name. Always writes inside the repo, not the process cwd."""
    return generate_brand_and_daily_pages(deals_list, root_dir or Path(__file__).resolve().parent.parent)

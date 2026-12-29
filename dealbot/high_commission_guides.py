"""Generate 3 polished, Google-Ads-ready comparison guides for high-commission niches:
1. /compare/best-ro-water-purifiers-india-2026.html
2. /compare/best-sofas-home-furniture-india-2026.html
3. /compare/best-plum-skincare-beauty-india-2026.html

All Amazon links stay 100% direct with tag=dammaiprasad-21.
Approved Cuelinks partner banners (Pepperfry, Plum Goodness) carry cid=343988,
rel="sponsored nofollow noopener", and clear #ad disclosure.
"""
from __future__ import annotations

import html as html_lib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

SITE = "https://bharatbazaro.com"
AMAZON_TAG = "dammaiprasad-21"
PEPPERFRY_CL_URL = (
    "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_guide_pepperfry_4406"
    "&url=https%3A%2F%2Fwww.pepperfry.com%2F"
)
PLUM_CL_URL = (
    "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_guide_plum_7771"
    "&url=https%3A%2F%2Fplumgoodness.com%2F"
)


def _money(val: Any) -> str:
    try:
        n = int(round(float(val)))
        return f"₹{n:,}" if n > 0 else "Check price"
    except (TypeError, ValueError):
        return "Check price"


def _amazon_url(asin: str, subtag: str) -> str:
    return (
        f"https://www.amazon.in/dp/{asin}"
        f"?tag={AMAZON_TAG}&linkCode=ll1&ascsubtag={subtag}"
    )


def _load_deals_map(root_dir: Path) -> Dict[str, Dict[str, Any]]:
    live = root_dir / "data" / "live_deals.json"
    if not live.exists():
        return {}
    raw = json.loads(live.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return {}
    return {
        str(d.get("asin") or "").strip().upper(): d
        for d in raw
        if isinstance(d, dict) and d.get("asin")
    }


def _build_guide_configs() -> List[Dict[str, Any]]:
    return [
        {
            "slug": "best-ro-water-purifiers-india-2026",
            "nav_label": "RO Purifiers",
            "eyebrow": "Home & Kitchen Buying Guide · India 2027",
            "title": "Best RO Water Purifiers India 2027 | BharatBazaro",
            "h1": "Best RO Water Purifiers in India (2027)",
            "subtitle": (
                "Side-by-side comparison of top RO+UV and RO+UF water purifiers for Indian borewell, "
                "tanker, and municipal water — checked against real 90-day price history."
            ),
            "accent": "#22d3ee",
            "accent_soft": "rgba(34, 211, 238, 0.14)",
            "accent_glow": "rgba(6, 182, 212, 0.18)",
            "subtag": "bb-guide-ro",
            "partner_banner": None,
            "products": [
                {
                    "asin": "B0H2F9KKP9",
                    "short_name": "Aquaguard Aspire Blaze RO+UV",
                    "badge": "Best Overall · Instant Hot Water",
                    "best_for": "Families wanting hot & ambient purified water",
                    "stages": "RO + UV + Dual SS Tank",
                    "water_type": "Borewell, Tanker & Municipal",
                    "why": "Pairs stainless steel dual storage with instant hot-water dispensing for tea, cooking, and baby formula.",
                    "pros": ["Dual stainless steel tank avoids plastic aftertaste", "Instant hot water saves kettle clutter", "Strong nationwide service network"],
                    "cons": ["Higher upfront investment than basic RO units"],
                },
                {
                    "asin": "B0CKVLCMJZ",
                    "short_name": "Havells Delite Kop'ere RO+UV",
                    "badge": "Best Value · 7-Stage pH Balance",
                    "best_for": "Medium households (3–5 people) under ₹10,000",
                    "stages": "7 Stages · RO + UV + pH Balance (6.5L)",
                    "water_type": "High-TDS & Municipal Water",
                    "why": "Balances pH after RO purification so drinking water tastes noticeably smoother without paying premium flagship prices.",
                    "pros": ["7-stage purification with pH balancer", "Compact 6.5L modern matte black body", "Typically discounted 50%+ off MRP"],
                    "cons": ["No instant hot-water mode"],
                },
                {
                    "asin": "B0F8QC2Z7C",
                    "short_name": "Havells Aquas Neo RO+UF",
                    "badge": "Best Mid-Budget · Magnesium Enriched",
                    "best_for": "Apartments with moderate-to-high TDS",
                    "stages": "RO + UF + Magnesium Cartridge",
                    "water_type": "Borewell & Mixed Water",
                    "why": "Re-mineralises water with vital magnesium after UF filtration while keeping filter replacement costs reasonable.",
                    "pros": ["Magnesium-enriched healthier taste", "Lower electricity & AMC footprint", "Solid brand warranty support"],
                    "cons": ["No UV stage if water tank sits unclean for weeks"],
                },
                {
                    "asin": "B098ZPRGGZ",
                    "short_name": "Ewer 12-Stage RO+UV+UF+TDS",
                    "badge": "Best Under ₹6,000 Budget Pick",
                    "best_for": "Renters, bachelors & tight budgets",
                    "stages": "12 Stages · RO+UV+UF+TDS + Mineral",
                    "water_type": "High-TDS Borewell & Tanker",
                    "why": "Full RO+UV+UF+TDS control stack at a fraction of tier-1 flagship pricing — strong value when you verify local installer availability.",
                    "pros": ["Lowest entry price with TDS controller", "Includes UV, UF & mineral cartridge", "Works for high-TDS tanker supply"],
                    "cons": ["Smaller service footprint than Aquaguard/Havells"],
                },
            ],
            "buying_points": [
                ("Check your water TDS first", "Use a ₹200 TDS meter: under 200 ppm only needs UV/UF; 300–1,500+ ppm (borewell/tanker) needs RO with a TDS controller."),
                ("Prefer mineral or stainless-steel tanks", "Basic RO strips calcium and magnesium. Look for pH balance, copper/magnesium cartridges, or SS tanks for better taste."),
                ("Compare yearly AMC filter costs", "Budget ₹2,500–₹4,500 per year for sediment, carbon, and RO membrane swaps before picking any model."),
                ("Inspect 90-day price history", "Purifiers routinely swing ₹2,000–₹4,000 between sale days and regular weeks — tap each product's history chart below."),
            ],
            "faqs": [
                ("Which RO water purifier is best for high-TDS borewell water in India?", "Models with RO+UV+TDS control (like the Aquaguard Aspire Blaze or Havells Delite Kop'ere) safely reduce high TDS while restoring balanced minerals and taste."),
                ("Is a stainless steel tank worth paying extra for?", "Yes if you plan to keep the purifier 5+ years — stainless steel resists biofilm buildup, odor, and plastic leaching compared to standard ABS tanks."),
                ("How often should I replace RO filters in India?", "Sediment and pre-carbon filters generally need replacement every 6–12 months; RO membranes typically last 18–24 months depending on feed-water TDS."),
            ],
        },
        {
            "slug": "best-sofas-home-furniture-india-2026",
            "nav_label": "Sofas & Furniture",
            "eyebrow": "Living Room & Home Office Guide · India 2027",
            "title": "Best Sofas & Furniture Deals India 2027 | BharatBazaro",
            "h1": "Best Sofas & Home Furniture in India (2027)",
            "subtitle": (
                "Curated living room sofas, solid-wood beds, study desks, and ergonomic chairs "
                "compared on materials, room fit, and verified price drops."
            ),
            "accent": "#f59e0b",
            "accent_soft": "rgba(245, 158, 11, 0.14)",
            "accent_glow": "rgba(217, 119, 6, 0.18)",
            "subtag": "bb-guide-sofa",
            "partner_banner": {
                "kicker": "#ad · Official Furniture Partner",
                "title": "Browse 10,000+ Sofas, Beds & Decor on Pepperfry",
                "desc": "Compare fabric L-shaped sofas, leatherette recliners, engineered-wood beds, and study tables with delivery & assembly across Indian cities.",
                "cta": "Explore Pepperfry Furniture ↗",
                "url": PEPPERFRY_CL_URL,
                "accent": "#fb923c",
            },
            "products": [
                {
                    "asin": "B0BRNCBF1Y",
                    "short_name": "AMATA Marino 3-Seater Velvet Sofa",
                    "badge": "Best Statement Sofa · Suede Velvet",
                    "best_for": "2BHK/3BHK living rooms wanting plush seating",
                    "stages": "3-Seater · Suede Velvet + 2 Cushions",
                    "water_type": "Ocean Blue · Soft Finish",
                    "why": "Rich suede velvet upholstery and included throw cushions lift a neutral living room immediately at a sharp discount off MRP.",
                    "pros": ["Eye-catching ocean blue velvet fabric", "Includes 2 matching cushions", "Generous 3-seater footprint for guests"],
                    "cons": ["Velvet requires gentle vacuuming for dust/pets"],
                },
                {
                    "asin": "B0GWTFHKQZ",
                    "short_name": "King Size Solid Wood Minimalist Bed",
                    "badge": "Best Bedroom Upgrade · Solid Wood",
                    "best_for": "Master bedrooms seeking durable framing",
                    "stages": "King Size · Solid Wood Frame",
                    "water_type": "Minimalist Modern Finish",
                    "why": "Solid-wood frames outlast particle-board beds in humid Indian climates and hold heavy orthopedic mattresses without creaking.",
                    "pros": ["Solid wood longevity over MDF/particle board", "Clean minimalist profile fits modern rooms", "Pairs well with ICICI 5% card cashback"],
                    "cons": ["Heavy frame — check doorway clearance before delivery"],
                },
                {
                    "asin": "B0D4LR117P",
                    "short_name": "Study Desk with 8 Storage Shelves",
                    "badge": "Best WFH & Student Desk",
                    "best_for": "Compact home offices & study corners",
                    "stages": "122 × 61 × 138 cm · 8 Shelves",
                    "water_type": "Multi-purpose Storage Desk",
                    "why": "Combines a generous 4-foot desktop with vertical shelving so books, monitors, and printers stay neatly organized off the floor.",
                    "pros": ["Large 122 cm surface fits dual monitors", "8 integrated shelves save separate bookcase", "Practical under-₹3,500 value"],
                    "cons": ["Takes 45–60 minutes to assemble cleanly"],
                },
                {
                    "asin": "B0DWFP38DG",
                    "short_name": "Da URBAN Dysen Ergonomic Mesh Chair",
                    "badge": "Best Budget WFH Chair",
                    "best_for": "Daily 4–8 hour laptop/desk work",
                    "stages": "Mid-Back Mesh · Breathable Support",
                    "water_type": "Home Office · Adjustable Height",
                    "why": "Breathable mesh back stays cool during Indian summers while keeping entry-level ergonomic seating under ₹1,000 on deal days.",
                    "pros": ["Breathable mesh beats sweaty faux leather", "Compact mid-back glides under small desks", "Very low entry price on flash sales"],
                    "cons": ["No headrest for tall users leaning back"],
                },
            ],
            "buying_points": [
                ("Measure doorway & lift width first", "Always compare sofa depth and diagonal width against your flat door and elevator before ordering large 3-seaters."),
                ("Pick fabric for your climate & pets", "Suede velvet looks luxurious in AC rooms; tightly woven linen/cotton blends breathe better and clean faster for daily family use."),
                ("Prioritize solid wood or powder-coated steel", "In coastal or monsoon-heavy Indian cities, solid wood and sealed metal frames last years longer than raw particle board."),
                ("Check delivery & assembly inclusion", "Confirm whether carpenter installation is free at delivery — especially for king beds and multi-shelf study desks."),
            ],
            "faqs": [
                ("What is the best sofa fabric for Indian weather and daily use?", "Tightly woven polyester-linen blends handle dust, sweat, and pets best. Suede velvet (like the AMATA Marino) offers a softer luxury look for lower-traffic living rooms."),
                ("Should I buy furniture on Amazon or Pepperfry?", "Compare both! Amazon often runs flash markdowns and bank card cashbacks on specific models, while Pepperfry offers a much wider catalog of customizable sizes, fabrics, and city assembly."),
                ("How do I spot a genuine furniture discount?", "Check the 90-day price history link on each product above — many furniture listings advertise inflated MRPs, so historical price tracking protects you from fake sales."),
            ],
        },
        {
            "slug": "best-plum-skincare-beauty-india-2026",
            "nav_label": "Skincare & Beauty",
            "eyebrow": "Skincare & Daily Grooming Guide · India 2027",
            "title": "Best Plum Skincare & Beauty Picks 2027 | BharatBazaro",
            "h1": "Best Skincare & Beauty Picks in India (2027)",
            "subtitle": (
                "Clean, dermatologist-friendly skincare routines featuring Plum Goodness (vegan & cruelty-free) "
                "plus verified daily serum, cleanser, and fragrance deals."
            ),
            "accent": "#e879f9",
            "accent_soft": "rgba(232, 121, 249, 0.14)",
            "accent_glow": "rgba(192, 132, 252, 0.18)",
            "subtag": "bb-guide-beauty",
            "partner_banner": {
                "kicker": "#ad · Featured Beauty Partner",
                "title": "Shop Official Plum Goodness Skincare & Combos",
                "desc": "100% vegan, cruelty-free Vitamin C serums, Niacinamide drops, Green Tea oily-skin range, and bestselling skincare kits straight from Plum Goodness.",
                "cta": "Shop Plum Goodness Official Store ↗",
                "url": PLUM_CL_URL,
                "accent": "#e879f9",
            },
            "products": [
                {
                    "asin": "B0CQP46F1H",
                    "short_name": "L'Oreal Revitalift Hyaluronic Acid Serum",
                    "badge": "Best Hydration Serum",
                    "best_for": "Dry, dull, or dehydrated skin",
                    "stages": "1.5% Hyaluronic Acid · Lightweight",
                    "water_type": "All Skin Types · Daily AM/PM",
                    "why": "Micro- and macro-hyaluronic molecules pull water into skin layers without sticky residue under sunscreen or makeup.",
                    "pros": ["Fast-absorbing non-greasy texture", "Layers cleanly under moisturizer & SPF", "Well-reviewed staple often 45–55% off"],
                    "cons": ["Always seal with moisturizer so hydration stays locked"],
                },
                {
                    "asin": "B0D6NF542S",
                    "short_name": "Bombae Scentsutra Perfume Set (3×30ml)",
                    "badge": "Best Fragrance Gift Set",
                    "best_for": "Everyday wear & gifting under ₹600",
                    "stages": "3 × 30 ml Travel-Friendly Trio",
                    "water_type": "Gift Box · Floral & Warm Notes",
                    "why": "Three pocket-sized fragrances let you rotate office, casual, and evening scents for less than the price of a single full bottle.",
                    "pros": ["3 distinct scents in one gift-ready box", "Compact 30ml bottles fit handbags", "Strong per-ml value on discount"],
                    "cons": ["Lighter longevity than luxury EDP bottles"],
                },
                {
                    "asin": "B0HG97GN9R",
                    "short_name": "Cetaphil Baby Mild Cleansing Bar (3×100g)",
                    "badge": "Best Sensitive Skin Cleanser",
                    "best_for": "Sensitive, dry, or delicate skin barriers",
                    "stages": "Pack of 3 · Shea Butter · Soap-Free",
                    "water_type": "Gentle Daily Cleansing",
                    "why": "Dermatologist-trusted soap-free formula enriched with shea butter cleanses gently without the tight, stripped post-wash feel.",
                    "pros": ["Soap-free, gentle barrier-safe formula", "Value pack of 3 bars lasts months", "Suitable for babies & sensitive adults"],
                    "cons": ["Minimal lather compared to harsh sulfate soaps"],
                },
                {
                    "asin": "B094RYJQ1K",
                    "short_name": "Garnier Vitamin C Face Wash (2×150g)",
                    "badge": "Best Brightening Daily Wash",
                    "best_for": "Oily/combination skin & dullness",
                    "stages": "Value Pack · 2 × 150 g Tubes",
                    "water_type": "Morning & Post-Commute Wash",
                    "why": "Removes pollution, oil, and sunscreen buildup cleanly after Indian commutes while giving a bright fresh finish.",
                    "pros": ["Large twin pack cuts cost per wash", "Cleans sunscreen & humidity grease easily", "Easy entry product for simple routines"],
                    "cons": ["Too stripping for very dry or flaky skin"],
                },
                {
                    "asin": "B0GWMLDVJF",
                    "short_name": "Dove 14% Pro-Ceramide Body Serum Lotion",
                    "badge": "Best Winter Body Care",
                    "best_for": "Dry winter arms, legs & barrier repair",
                    "stages": "240 ml · Pro-Ceramide Serum Complex",
                    "water_type": "Daily Post-Shower Hydration",
                    "why": "Combines lightweight serum absorption with barrier-repairing ceramides so winter dryness softens without heavy grease.",
                    "pros": ["Non-sticky serum texture absorbs quickly", "Ceramides support rough winter skin", "Usually under ₹350 on deal days"],
                    "cons": ["Fragrance-sensitive users may prefer unscented"],
                },
                {
                    "asin": "B0CMQMBNBC",
                    "short_name": "Beardo Perfume Gift Set for Men (4×20ml)",
                    "badge": "Best Men's Gift Set",
                    "best_for": "Office, evening & casual fragrance rotation",
                    "stages": "4 × 20 ml · Whisky Smoke & More",
                    "water_type": "Gift Box · Long-Wear Notes",
                    "why": "Four bestselling bold profiles — Whisky Smoke, Godfather, Mariner & Don — packed into an affordable travel-friendly discovery set.",
                    "pros": ["Try 4 popular scents before buying full size", "Ready-to-gift box under ₹300 on sale", "Ideal for gym bags & travel"],
                    "cons": ["Strong woody opening — spray lightly indoors"],
                },
            ],
            "buying_points": [
                ("Keep routines simple: Cleanse → Treat → Moisturize → SPF", "You do not need 10 products. One gentle face wash, one targeted serum (Vitamin C / Niacinamide / Hyaluronic), a moisturizer, and SPF 50 cover 90% of skin goals."),
                ("Match actives to your skin type", "Oily/acne-prone skin thrives on Niacinamide or Salicylic Acid (like Plum's Green Tea & Niacinamide ranges); dry skin loves Hyaluronic Acid & Ceramides."),
                ("Patch-test every new serum", "Apply a pea-sized dot behind your ear or jawline for 24–48 hours before full-face use, especially with Vitamin C or exfoliating acids."),
                ("Check combo offers directly on official brand stores", "Plum Goodness frequently runs combo pricing, free mini gifts, and seasonal bundles directly on their official store — worth comparing before checkout."),
            ],
            "faqs": [
                ("Is Plum Goodness good for Indian oily and acne-prone skin?", "Yes — Plum's Green Tea and Niacinamide ranges are formulated for humid Indian climates and are 100% vegan and cruelty-free."),
                ("Can I use Hyaluronic Acid serum and Vitamin C together?", "Yes. Apply Vitamin C first on clean, slightly dry skin in the morning, follow with Hyaluronic Acid on damp skin, lock in with moisturizer, and finish with SPF 50."),
                ("Why compare official store prices with Amazon?", "Official brand stores like Plum Goodness often bundle free samples or combo discounts, while Amazon sometimes drops individual refills to lower single-unit prices."),
            ],
        },
    ]


def _render_guide_html(
    cfg: Dict[str, Any],
    deals_map: Dict[str, Dict[str, Any]],
    all_cfgs: List[Dict[str, Any]],
    today_human: str,
    today_iso: str,
) -> str:
    from dealbot.ssg_engine import analytics_tags, cuelinks_tags

    slug = cfg["slug"]
    canonical = f"{SITE}/compare/{slug}.html"
    accent = cfg["accent"]
    accent_soft = cfg["accent_soft"]
    accent_glow = cfg["accent_glow"]
    subtag = cfg["subtag"]

    # Enrich products from live_deals.json
    enriched: List[Dict[str, Any]] = []
    for p in cfg["products"]:
        asin = p["asin"].upper()
        d = deals_map.get(asin, {})
        price_num = int(round(float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)))
        mrp_num = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
        disc_num = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        raw_img = str(d.get("image_url") or d.get("image") or "")
        img = raw_img if (raw_img and "/images/P/" not in raw_img) else "/fallback-deal.svg"
        enriched.append(
            {
                **p,
                "asin": asin,
                "price_num": price_num,
                "mrp_num": mrp_num,
                "disc_num": disc_num,
                "img": img,
                "amz_url": _amazon_url(asin, subtag),
                "history_url": f"/deal/{asin}.html",
                "full_title": str(d.get("title") or p["short_name"]),
            }
        )

    top = enriched[0]

    # Top pick spotlight card
    top_mrp_html = f'<span class="hc-mrp">{_money(top["mrp_num"])}</span>' if top["mrp_num"] > top["price_num"] > 0 else ""
    top_disc_html = f'<span class="hc-disc">{top["disc_num"]}% OFF</span>' if top["disc_num"] > 0 else ""

    spotlight_html = f"""
    <section class="hc-spotlight" aria-label="Editor's Top Pick">
      <div class="hc-spot-media">
        <img src="{html_lib.escape(top['img'], quote=True)}" alt="{html_lib.escape(top['short_name'])}" width="320" height="320" loading="eager" decoding="async" onerror="this.onerror=null;this.src='/fallback-deal.svg';">
      </div>
      <div class="hc-spot-body">
        <div class="hc-pill-row">
          <span class="hc-badge">{html_lib.escape(top['badge'])}</span>
          {top_disc_html}
        </div>
        <h2 class="hc-spot-title">{html_lib.escape(top['short_name'])}</h2>
        <p class="hc-spot-meta">{html_lib.escape(top['stages'])} · {html_lib.escape(top['water_type'])}</p>
        <p class="hc-spot-why">{html_lib.escape(top['why'])}</p>
        <div class="hc-price-row">
          <span class="hc-price">{_money(top['price_num'])}</span>
          {top_mrp_html}
          <span class="hc-price-note">Indicative tracked price · verify live on Amazon</span>
        </div>
        <div class="hc-cta-row">
          <a href="{html_lib.escape(top['amz_url'], quote=True)}" target="_blank" rel="sponsored nofollow noopener" class="hc-btn-primary">Check Live Price on Amazon ↗</a>
          <a href="{top['history_url']}" class="hc-btn-ghost">90-Day Price Chart →</a>
        </div>
      </div>
    </section>
    """

    # Optional official Cuelinks partner banner
    partner_html = ""
    pb = cfg.get("partner_banner")
    if pb:
        partner_html = f"""
    <section class="hc-partner" style="--pb-accent:{html_lib.escape(pb['accent'])};" aria-label="Official Brand Partner">
      <div class="hc-partner-text">
        <span class="hc-partner-kicker">{html_lib.escape(pb['kicker'])}</span>
        <h2 class="hc-partner-title">{html_lib.escape(pb['title'])}</h2>
        <p class="hc-partner-desc">{html_lib.escape(pb['desc'])}</p>
      </div>
      <a href="{html_lib.escape(pb['url'], quote=True)}" target="_blank" rel="sponsored nofollow noopener" data-bb-cuelinks="1" class="hc-partner-btn">{html_lib.escape(pb['cta'])}</a>
    </section>
        """

    # Product cards grid
    cards_parts: List[str] = []
    for idx, item in enumerate(enriched, 1):
        mrp_s = f'<span class="hc-card-mrp">{_money(item["mrp_num"])}</span>' if item["mrp_num"] > item["price_num"] > 0 else ""
        disc_s = f'<span class="hc-card-disc">{item["disc_num"]}% OFF</span>' if item["disc_num"] > 0 else ""
        pros_li = "".join(f"<li>{html_lib.escape(x)}</li>" for x in item["pros"])
        cons_li = "".join(f"<li>{html_lib.escape(x)}</li>" for x in item["cons"])
        cards_parts.append(f"""
        <article class="hc-card">
          <div class="hc-card-top">
            <span class="hc-rank">#{idx}</span>
            <span class="hc-card-badge">{html_lib.escape(item['badge'])}</span>
          </div>
          <a href="{item['history_url']}" class="hc-card-imgwrap">
            <img src="{html_lib.escape(item['img'], quote=True)}" alt="{html_lib.escape(item['short_name'])}" width="220" height="168" loading="lazy" decoding="async" onerror="this.onerror=null;this.src='/fallback-deal.svg';">
          </a>
          <h3 class="hc-card-title">{html_lib.escape(item['short_name'])}</h3>
          <div class="hc-card-spec">{html_lib.escape(item['stages'])}</div>
          <p class="hc-card-why">{html_lib.escape(item['why'])}</p>
          <div class="hc-pros-cons">
            <div><strong class="hc-pro-h">Pros</strong><ul class="hc-pro-list">{pros_li}</ul></div>
            <div><strong class="hc-con-h">Keep in mind</strong><ul class="hc-con-list">{cons_li}</ul></div>
          </div>
          <div class="hc-card-price">
            <span class="hc-price-sm">{_money(item['price_num'])}</span>{mrp_s}{disc_s}
          </div>
          <div class="hc-card-actions">
            <a href="{html_lib.escape(item['amz_url'], quote=True)}" target="_blank" rel="sponsored nofollow noopener" class="hc-btn-primary hc-btn-sm">View on Amazon ↗</a>
            <a href="{item['history_url']}" class="hc-btn-ghost hc-btn-sm">Price History</a>
          </div>
        </article>
        """)
    cards_grid_html = "\n".join(cards_parts)

    # Comparison table rows
    table_rows = "\n".join(
        f"<tr data-sort-name='{html_lib.escape(it['short_name'].lower(), quote=True)}' data-sort-price='{it['price_num'] or 9999999}'>"
        f"<td><strong>{html_lib.escape(it['short_name'])}</strong></td>"
        f"<td>{html_lib.escape(it['best_for'])}</td>"
        f"<td>{html_lib.escape(it['stages'])}</td>"
        f"<td><span class='hc-td-price'>{_money(it['price_num'])}</span></td>"
        f"<td><a href='{html_lib.escape(it['amz_url'], quote=True)}' target='_blank' rel='sponsored nofollow noopener' class='hc-table-link'>Check Price ↗</a></td>"
        f"</tr>"
        for it in enriched
    )

    # Buying guide cards
    buying_cards = "\n".join(
        f'<div class="hc-tip-card"><span class="hc-tip-num">0{i}</span><h3>{html_lib.escape(h)}</h3><p>{html_lib.escape(body)}</p></div>'
        for i, (h, body) in enumerate(cfg["buying_points"], 1)
    )

    # FAQ HTML + schema
    faq_html = "\n".join(
        f'<details class="hc-faq-item"{" open" if i == 0 else ""}>'
        f'<summary>{html_lib.escape(q)}</summary>'
        f'<p>{html_lib.escape(a)}</p>'
        f'</details>'
        for i, (q, a) in enumerate(cfg["faqs"])
    )

    other_links = "".join(
        f'<a href="/compare/{o["slug"]}.html" class="hc-other-link{" is-active" if o["slug"] == slug else ""}">{html_lib.escape(o["nav_label"])}</a>'
        for o in all_cfgs
    )

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": cfg["title"],
                "description": cfg["subtitle"],
                "datePublished": today_iso,
                "dateModified": today_iso,
                "author": {"@type": "Organization", "name": "BharatBazaro"},
                "publisher": {"@type": "Organization", "name": "BharatBazaro", "url": SITE},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": cfg["h1"], "item": canonical},
                ],
            },
            {
                "@type": "ItemList",
                "name": cfg["h1"],
                "numberOfItems": len(enriched),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i,
                        "name": it["short_name"],
                        "url": f"{SITE}{it['history_url']}",
                    }
                    for i, it in enumerate(enriched, 1)
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in cfg["faqs"]
                ],
            },
        ],
    }
    schema_json = json.dumps(schema_obj, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en-IN" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html_lib.escape(cfg['title'])}</title>
  <meta name="description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt">
  {analytics_tags()}
  <meta property="og:type" content="article">
  <meta property="og:locale" content="en_IN">
  <meta property="og:site_name" content="BharatBazaro">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{html_lib.escape(cfg['title'])}">
  <meta property="og:description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta property="og:image" content="{SITE}/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(cfg['title'])}">
  <meta name="twitter:description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta name="twitter:image" content="{SITE}/og-banner.png">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet"></noscript>
  <script type="application/ld+json">{schema_json}</script>
  {__import__('dealbot.ssg_engine', fromlist=['speculation_rules_tag']).speculation_rules_tag()}
  <style>
    :root {{
      --bg: #080d18;
      --surface: #111827;
      --surface-2: #172033;
      --line: rgba(148, 163, 184, 0.16);
      --text: #f8fafc;
      --muted: #94a3b8;
      --body: #cbd5e1;
      --accent: {accent};
      --accent-soft: {accent_soft};
      --accent-glow: {accent_glow};
      --cta: #f97316;
      --cta-hover: #ea580c;
      --green: #34d399;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: radial-gradient(circle at 18% 0%, var(--accent-glow), transparent 42%), var(--bg);
      color: var(--text);
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      overflow-x: hidden;
      -webkit-font-smoothing: antialiased;
    }}
    a {{ color: inherit; }}
    .hc-nav {{
      position: sticky; top: 0; z-index: 40;
      backdrop-filter: blur(14px);
      background: rgba(8, 13, 24, 0.86);
      border-bottom: 1px solid var(--line);
    }}
    .hc-nav-inner {{
      max-width: 1160px; margin: 0 auto; padding: 14px 20px;
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
    }}
    .hc-brand {{
      text-decoration: none; font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 800; font-size: 1.2rem; display: inline-flex; align-items: center; gap: 8px;
    }}
    .hc-brand span {{ color: var(--text); }}
    .hc-brand em {{ color: var(--cta); font-style: normal; }}
    .hc-nav-links {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .hc-other-link {{
      text-decoration: none; font-size: 0.84rem; font-weight: 600;
      padding: 6px 12px; border-radius: 999px; color: var(--body);
      border: 1px solid transparent; transition: background 0.18s, border-color 0.18s;
    }}
    .hc-other-link:hover {{ background: rgba(255,255,255,0.06); }}
    .hc-other-link.is-active {{
      color: var(--accent); background: var(--accent-soft); border-color: rgba(255,255,255,0.12);
    }}
    .hc-disclosure {{
      text-align: center; padding: 7px 16px; font-size: 0.76rem; color: var(--muted);
      background: rgba(15, 23, 42, 0.85); border-bottom: 1px solid var(--line);
    }}
    .hc-wrap {{ max-width: 1160px; margin: 0 auto; padding: 28px 20px 64px; }}
    .hc-crumb {{ font-size: 0.82rem; color: var(--muted); margin-bottom: 18px; }}
    .hc-crumb a {{ color: var(--accent); text-decoration: none; }}
    .hc-hero {{ max-width: 820px; margin-bottom: 28px; }}
    .hc-eyebrow {{
      display: inline-block; font-size: 0.76rem; font-weight: 700; letter-spacing: 0.05em;
      text-transform: uppercase; color: var(--accent); background: var(--accent-soft);
      padding: 5px 12px; border-radius: 999px; margin-bottom: 14px;
    }}
    .hc-h1 {{
      font-family: 'Plus Jakarta Sans', sans-serif; font-size: clamp(1.9rem, 4.2vw, 3rem);
      line-height: 1.12; margin: 0 0 14px; letter-spacing: -0.02em;
    }}
    .hc-lead {{ font-size: 1.04rem; line-height: 1.65; color: var(--body); margin: 0 0 18px; }}
    .hc-trust {{
      display: flex; flex-wrap: wrap; gap: 10px 18px; font-size: 0.84rem; color: var(--muted);
    }}
    .hc-trust strong {{ color: var(--text); font-weight: 600; }}
    .hc-spotlight {{
      display: grid; grid-template-columns: minmax(260px, 380px) 1fr; gap: 28px;
      background: linear-gradient(135deg, rgba(23,32,51,0.96), rgba(15,23,42,0.96));
      border: 1px solid rgba(255,255,255,0.12); border-radius: 22px; padding: 24px;
      box-shadow: 0 24px 60px rgba(0,0,0,0.38); margin-bottom: 24px;
    }}
    .hc-spot-media {{
      background: #fff; border-radius: 16px; padding: 22px;
      display: flex; align-items: center; justify-content: center; min-height: 260px;
    }}
    .hc-spot-media img {{ max-width: 100%; max-height: 260px; object-fit: contain; display: block; }}
    .hc-spot-body {{ display: flex; flex-direction: column; justify-content: center; gap: 12px; }}
    .hc-pill-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
    .hc-badge {{
      font-size: 0.76rem; font-weight: 700; color: var(--accent); background: var(--accent-soft);
      padding: 4px 10px; border-radius: 999px;
    }}
    .hc-disc {{
      font-size: 0.75rem; font-weight: 800; color: #fff; background: #ef4444;
      padding: 4px 9px; border-radius: 999px;
    }}
    .hc-spot-title {{
      font-family: 'Plus Jakarta Sans', sans-serif; font-size: clamp(1.35rem, 2.4vw, 1.85rem);
      margin: 0; line-height: 1.25;
    }}
    .hc-spot-meta {{ font-size: 0.88rem; color: var(--muted); margin: 0; }}
    .hc-spot-why {{ font-size: 0.98rem; line-height: 1.65; color: var(--body); margin: 0; }}
    .hc-price-row {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 10px; }}
    .hc-price {{ font-size: 1.85rem; font-weight: 800; color: var(--green); }}
    .hc-mrp {{ font-size: 1rem; color: var(--muted); text-decoration: line-through; }}
    .hc-price-note {{ font-size: 0.78rem; color: var(--muted); width: 100%; }}
    .hc-cta-row {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 4px; }}
    .hc-btn-primary {{
      display: inline-flex; align-items: center; justify-content: center; text-decoration: none;
      background: var(--cta); color: #fff; font-weight: 700; font-size: 0.94rem;
      padding: 12px 22px; border-radius: 12px; transition: background 0.16s, transform 0.16s;
    }}
    .hc-btn-primary:hover {{ background: var(--cta-hover); transform: translateY(-1px); }}
    .hc-btn-ghost {{
      display: inline-flex; align-items: center; justify-content: center; text-decoration: none;
      background: rgba(255,255,255,0.06); border: 1px solid var(--line); color: var(--text);
      font-weight: 600; font-size: 0.92rem; padding: 12px 18px; border-radius: 12px;
    }}
    .hc-btn-ghost:hover {{ background: rgba(255,255,255,0.1); }}
    .hc-btn-sm {{ padding: 10px 14px; font-size: 0.85rem; border-radius: 10px; flex: 1; text-align: center; }}
    .hc-partner {{
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 18px;
      background: linear-gradient(135deg, rgba(255,255,255,0.04), rgba(17,24,39,0.92));
      border: 1px solid color-mix(in srgb, var(--pb-accent) 45%, transparent);
      border-radius: 18px; padding: 22px 24px; margin: 22px 0 34px;
    }}
    .hc-partner-text {{ max-width: 680px; }}
    .hc-partner-kicker {{ font-size: 0.75rem; font-weight: 700; color: var(--pb-accent); letter-spacing: 0.04em; text-transform: uppercase; }}
    .hc-partner-title {{ font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.3rem; margin: 6px 0 8px; }}
    .hc-partner-desc {{ margin: 0; font-size: 0.92rem; line-height: 1.6; color: var(--body); }}
    .hc-partner-btn {{
      text-decoration: none; white-space: nowrap; font-weight: 800; font-size: 0.92rem;
      background: var(--pb-accent); color: #080d18; padding: 13px 22px; border-radius: 12px;
    }}
    .hc-section-h {{
      font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.5rem; margin: 40px 0 18px;
    }}
    .hc-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 20px;
    }}
    .hc-card {{
      background: var(--surface); border: 1px solid var(--line); border-radius: 18px; padding: 18px;
      display: flex; flex-direction: column; gap: 12px;
    }}
    .hc-card-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
    .hc-rank {{
      font-weight: 800; font-size: 0.8rem; color: var(--text); background: rgba(255,255,255,0.08);
      padding: 3px 9px; border-radius: 8px;
    }}
    .hc-card-badge {{ font-size: 0.74rem; font-weight: 700; color: var(--accent); text-align: right; }}
    .hc-card-imgwrap {{
      background: #fff; border-radius: 12px; padding: 16px; height: 200px;
      display: flex; align-items: center; justify-content: center;
    }}
    .hc-card-imgwrap img {{ max-width: 100%; max-height: 168px; object-fit: contain; }}
    .hc-card-title {{ font-size: 1.05rem; margin: 0; line-height: 1.35; }}
    .hc-card-spec {{ font-size: 0.8rem; color: var(--accent); font-weight: 600; }}
    .hc-card-why {{ font-size: 0.88rem; line-height: 1.55; color: var(--body); margin: 0; }}
    .hc-pros-cons {{
      background: var(--surface-2); border-radius: 12px; padding: 12px 14px;
      display: grid; gap: 8px; font-size: 0.82rem;
    }}
    .hc-pro-h {{ color: var(--green); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .hc-con-h {{ color: #fbbf24; font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .hc-pro-list, .hc-con-list {{ margin: 4px 0 0; padding-left: 16px; color: var(--body); line-height: 1.5; }}
    .hc-card-price {{ display: flex; align-items: baseline; flex-wrap: wrap; gap: 8px; margin-top: auto; }}
    .hc-price-sm {{ font-size: 1.35rem; font-weight: 800; color: var(--green); }}
    .hc-card-mrp {{ font-size: 0.86rem; color: var(--muted); text-decoration: line-through; }}
    .hc-card-disc {{ font-size: 0.72rem; font-weight: 800; color: #fff; background: #ef4444; padding: 2px 7px; border-radius: 6px; }}
    .hc-card-actions {{ display: flex; gap: 8px; }}
    .hc-table-wrap {{
      overflow-x: auto; background: var(--surface); border: 1px solid var(--line); border-radius: 16px;
    }}
    .hc-table {{ width: 100%; border-collapse: collapse; min-width: 640px; font-size: 0.88rem; }}
    .hc-table th, .hc-table td {{ padding: 14px 16px; text-align: left; border-bottom: 1px solid var(--line); }}
    .hc-table th {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; background: var(--surface-2); }}
    .hc-table tr:last-child td {{ border-bottom: none; }}
    .hc-td-price {{ color: var(--green); font-weight: 700; white-space: nowrap; }}
    .hc-table-link {{ color: var(--accent); font-weight: 700; text-decoration: none; white-space: nowrap; }}
    .hc-tips {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }}
    .hc-tip-card {{ background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 18px; }}
    .hc-tip-num {{ font-size: 0.78rem; font-weight: 800; color: var(--accent); }}
    .hc-tip-card h3 {{ font-size: 1rem; margin: 8px 0 8px; }}
    .hc-tip-card p {{ margin: 0; font-size: 0.88rem; line-height: 1.6; color: var(--body); }}
    .hc-faq {{ display: grid; gap: 12px; }}
    .hc-faq-item {{ background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 14px 18px; }}
    .hc-faq-item summary {{ font-weight: 700; cursor: pointer; font-size: 0.96rem; }}
    .hc-faq-item p {{ margin: 10px 0 0; font-size: 0.9rem; line-height: 1.65; color: var(--body); }}
    .hc-footer {{
      border-top: 1px solid var(--line); padding: 28px 20px; text-align: center;
      color: var(--muted); font-size: 0.82rem;
    }}
    .hc-footer a {{ color: var(--accent); text-decoration: none; margin: 0 8px; }}
    @media (max-width: 780px) {{
      .hc-spotlight {{ grid-template-columns: 1fr; padding: 18px; gap: 18px; }}
      .hc-spot-media {{ min-height: 210px; padding: 16px; }}
      .hc-partner {{ padding: 18px; }}
      .hc-partner-btn {{ width: 100%; text-align: center; }}
      .hc-cta-row .hc-btn-primary, .hc-cta-row .hc-btn-ghost {{ width: 100%; }}
    }}
  </style>
</head>
<body>
  <header class="hc-nav">
    <div class="hc-nav-inner">
      <a href="/" class="hc-brand">⚡ <span>Bharat<em style="color:var(--cta);font-style:normal;">Bazaro</em></span></a>
      <nav class="hc-nav-links" aria-label="Buying Guides">
        {other_links}
        <a href="/credit-cards.html" class="hc-other-link">Credit Cards</a>
        <a href="/" class="hc-other-link">All Deals</a>
      </nav>
    </div>
  </header>
  <div class="hc-disclosure">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  <main class="hc-wrap">
    <nav class="hc-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a> &rsaquo; <a href="/compare/index.html">Comparisons</a> &rsaquo; <span>{html_lib.escape(cfg['nav_label'])} Guide</span>
    </nav>

    <section class="hc-hero">
      <div class="hc-eyebrow">{html_lib.escape(cfg['eyebrow'])}</div>
      <h1 class="hc-h1">{html_lib.escape(cfg['h1'])}</h1>
      <p class="hc-lead">{html_lib.escape(cfg['subtitle'])}</p>
      <div class="hc-trust">
        <span>Updated <strong>{today_human}</strong></span>
        <span><strong>90-day</strong> tracked price history</span>
        <span><strong>Independent</strong> pros, cons &amp; specs</span>
        <span><strong>Zero</strong> fake MRP claims</span>
      </div>
    </section>

    {spotlight_html}
    {partner_html}

    <h2 class="hc-section-h">Top Picks Compared</h2>
    <section class="hc-grid" aria-label="Top Product Picks">
      {cards_grid_html}
    </section>

    <h2 id="hc-table" class="hc-section-h">Quick Comparison Table</h2>
    <div class="hc-table-wrap">
      <table class="hc-table" data-bb-sortable="1">
        <thead>
          <tr>
            <th aria-sort="none"><button type="button" class="cmp-sort-btn" data-sort-col="name" style="all:unset;cursor:pointer;">Product ↕</button></th>
            <th>Best For</th>
            <th>Key Spec</th>
            <th aria-sort="none"><button type="button" class="cmp-sort-btn" data-sort-col="price" style="all:unset;cursor:pointer;">Tracked Price ↕</button></th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody>
          {table_rows}
        </tbody>
      </table>
    </div>

    <h2 class="hc-section-h">How to Choose (India Buyer Checklist)</h2>
    <section class="hc-tips" aria-label="Buyer Checklist">
      {buying_cards}
    </section>

    <h2 class="hc-section-h">Frequently Asked Questions</h2>
    <section class="hc-faq" aria-label="FAQ">
      {faq_html}
    </section>
  </main>

  <footer class="hc-footer">
    <p>
      <a href="/">Home</a> |
      <a href="/compare/index.html">All Comparisons</a> |
      <a href="/guides/index.html">Buying Guides</a> |
      <a href="/tools/savings-calculators.html">Calculators</a> |
      <a href="/compare/best-ro-water-purifiers-india-2026.html">RO Purifiers</a> |
      <a href="/compare/best-sofas-home-furniture-india-2026.html">Sofas &amp; Furniture</a> |
      <a href="/compare/best-plum-skincare-beauty-india-2026.html">Plum Skincare</a> |
      <a href="/credit-cards.html">Credit Cards</a> |
      <a href="/affiliate-disclosure.html">Disclosure</a> |
      <a href="/privacy-policy.html">Privacy</a>
    </p>
    <p style="margin-top:10px;">Prices &amp; availability on Amazon India and partner stores change frequently. Verify final price, warranty, and delivery details before purchase.</p>
  </footer>
  {cuelinks_tags()}
  <script>
  (function(){{
    var tbl = document.querySelector('table[data-bb-sortable="1"]');
    if (!tbl || !tbl.tBodies[0]) return;
    var tbody = tbl.tBodies[0];
    var state = {{ col: '', dir: 1 }};
    tbl.querySelectorAll('.cmp-sort-btn').forEach(function(btn){{
      btn.addEventListener('click', function(){{
        var col = btn.getAttribute('data-sort-col');
        state.dir = (state.col === col) ? -state.dir : 1;
        state.col = col;
        var rows = Array.prototype.slice.call(tbody.rows);
        rows.sort(function(a, b){{
          if (col === 'name') return String(a.getAttribute('data-sort-name')||'').localeCompare(String(b.getAttribute('data-sort-name')||'')) * state.dir;
          return (Number(a.getAttribute('data-sort-price')||0) - Number(b.getAttribute('data-sort-price')||0)) * state.dir;
        }});
        rows.forEach(function(r){{ tbody.appendChild(r); }});
        tbl.querySelectorAll('th').forEach(function(th){{ th.setAttribute('aria-sort', 'none'); }});
        if (btn.parentElement) btn.parentElement.setAttribute('aria-sort', state.dir === 1 ? 'ascending' : 'descending');
      }});
    }});
  }})();
  </script>
  <script defer src="/affiliate_autopilot.js"></script>
</body>
</html>
"""


def generate_high_commission_guides(root_dir: Optional[Path] = None) -> List[str]:
    base = root_dir or Path(__file__).resolve().parent.parent
    deals_map = _load_deals_map(base)
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    today_human = now.strftime("%d %B %Y")
    today_iso = now.strftime("%Y-%m-%d")

    cfgs = _build_guide_configs()
    out_dir = base / "compare"
    out_dir.mkdir(parents=True, exist_ok=True)
    urls: List[str] = []

    for cfg in cfgs:
        html_out = _render_guide_html(cfg, deals_map, cfgs, today_human, today_iso)
        dest = out_dir / f"{cfg['slug']}.html"
        dest.write_text(html_out, encoding="utf-8")
        urls.append(f"{SITE}/compare/{cfg['slug']}.html")
    return urls


if __name__ == "__main__":
    written = generate_high_commission_guides()
    print(f"Generated {len(written)} high-commission comparison guides:")
    for u in written:
        print(" ", u)

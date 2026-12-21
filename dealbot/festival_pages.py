"""
Seasonal & Festival Sale SEO Hub Generator for BharatBazaro.com (Dec 2026 – Jan 2027).
Generates high-intent, auto-refreshing Indian festival landing pages under /sales/*.html
so Google indexes and ages them 4–6 weeks ahead of peak December–January festival shopping.
"""

import html as html_lib
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealbot.price_freshness import PRICE_GUARD_SNIPPET, fresh_scope_attr, price_block_html, price_is_fresh

logger = logging.getLogger(__name__)

SITE = "https://bharatbazaro.com"
PARTNER_TAG = "dammaiprasad-21"

FESTIVAL_HUBS: List[Dict[str, Any]] = [
    {
        "slug": "christmas-secret-santa-gifts-india-2026",
        "short_label": "🎄 Christmas & Secret Santa Gifts",
        "badge": "LIVE NOW • DEC 2026 GIFT GUIDE",
        "title": "Christmas & Secret Santa Gifts Under ₹499 & ₹999 India 2026 | BharatBazaro",
        "h1": "Christmas & Secret Santa Gift Ideas on Amazon India (2026) — Best Verified Deals Under ₹299, ₹499 & ₹999",
        "meta_desc": "Shop verified Christmas & office Secret Santa gifts under ₹299, ₹499 & ₹999 on Amazon India. Fast Prime delivery on flasks, gadgets, watches, bags & skincare.",
        "keywords": "secret santa gifts under 500 amazon india, christmas gifts under 1000 india, office secret santa gift ideas india 2026, amazon christmas sale india 2026",
        "expected_window": "Active Now: Dec 8 – Dec 25, 2026 (Order before Dec 21 for guaranteed Christmas delivery)",
        "bank_offer": "Amazon Pay ICICI 5% Unlimited Cashback + Clip-on Gift Coupons + Prime 1-Day Delivery",
        "subtag": "bb-fest-xmas26",
        "match_keywords": ["gift", "bottle", "flask", "watch", "earbud", "speaker", "bag", "sling", "perfume", "grooming", "serum", "lotion", "kettle", "lunch", "tiffin", "massager", "lamp", "bulb", "sneaker", "milton", "boat", "timex", "caprese", "cetaphil", "dove"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "audio & headphones"],
        "intro": (
            "Looking for thoughtful Christmas presents or office Secret Santa gifts in India that look premium without blowing your budget? "
            "Below are today's steepest verified Amazon India price drops under ₹299, ₹499, and ₹999—covering insulated Milton flasks, "
            "branded watches, smart bulbs, skincare kits, Bluetooth speakers, and kitchen gifts with fast Amazon Prime doorstep delivery before December 25."
        ),
        "playbook_rows": [
            ["Secret Santa Under ₹299", "Insulated cups, smart accessories, soaps & skincare combos, stationery & kitchen tools", "45% – 80% Off", "Best bulk office & college gift picks"],
            ["Secret Santa Under ₹499", "Stainless water bottles, lunch boxes, dry irons, grooming kits & daily essentials", "50% – 78% Off", "Most popular ₹500 corporate Secret Santa tier"],
            ["Christmas Gifts Under ₹999", "Wireless speakers, sling bags, massage gadgets, cookware & branded sneakers", "55% – 85% Off", "High perceived value, 5%–9% top-rated picks"],
            ["Premium Family Gifts (₹1,000+)", "Electric kettles, humidifiers, mixer grinders, watches & BLDC home upgrades", "45% – 80% Off", "Check 90-day price chart before ordering"],
        ],
        "faqs": [
            (
                "What are the best Secret Santa gift ideas under ₹500 on Amazon India in 2026?",
                "Insulated stainless steel water bottles (Milton, Pigeon), smart Wi-Fi LED bulbs (Philips WiZ), personal grooming kits, leak-proof lunch boxes, and branded skincare sets consistently rate highest for office Secret Santa exchanges under ₹500.",
            ),
            (
                "By when should I order Christmas gifts on Amazon India for delivery before December 25?",
                "Order by December 20–21 for metro cities (Prime 1–2 day delivery) and by December 18 for tier-2 and tier-3 pin codes so your Secret Santa or Christmas gifts arrive well before office parties and Christmas Eve.",
            ),
            (
                "Can I gift-wrap Amazon India deals directly during checkout?",
                "Yes. Most Fulfilled by Amazon (FBA) products support official Amazon gift wrap and a custom printed gift message during checkout, and the price is hidden automatically on the packing slip.",
            ),
            (
                "How does BharatBazaro verify that Christmas deals are genuinely discounted?",
                "Every deal listed here links directly to its live Amazon.in product page and tracks verified MRP vs selling price so you avoid artificially inflated festive pricing.",
            ),
        ],
    },
    {
        "slug": "winter-appliances-clearance-deals-2026",
        "short_label": "🔥 Winter Geyser & Home Deals",
        "badge": "PEAK WINTER • UP TO 80% OFF",
        "title": "Best Winter Geyser, Humidifier & Electric Blanket Deals India 2026 | BharatBazaro",
        "h1": "Best Winter Appliance Deals on Amazon India (Dec 2026) — Geysers, Electric Blankets, Kettles & Humidifiers",
        "meta_desc": "Save 45%–80% on Havells 15L geysers, Beurer electric underblankets, Milton electric kettles & Lifelong humidifiers on Amazon India today.",
        "keywords": "havells 15l geyser lowest price amazon india, electric blanket deal india, milton electric kettle price drop, ultrasonic humidifier amazon india",
        "expected_window": "Active Now: Peak Dec 2026 Winter Deals (Updated hourly from live Amazon India stock)",
        "bank_offer": "No-Cost EMI + Amazon Pay ICICI 5% Cashback + Instant Bank Card Offers on Appliances",
        "subtag": "bb-fest-winter26",
        "match_keywords": ["geyser", "water heater", "blanket", "underblanket", "humidifier", "kettle", "iron", "purifier", "mixer", "cooktop", "kadhai", "cookware", "flask", "havells", "beurer", "milton", "crompton", "lifelong", "wonderchef"],
        "priority_categories": ["home & kitchen"],
        "intro": (
            "Winter temperatures are dropping across North, Central, and South India, and demand for storage geysers, electric kettles, "
            "ultrasonic room humidifiers, and heated blankets is peaking. Our live radar filters verified 45%–80% off price drops on "
            "Havells, Crompton, Beurer, Milton, and Lifelong appliances so you lock in genuine discounts before stock runs out."
        ),
        "playbook_rows": [
            ["Storage Water Heaters (15L–25L)", "Havells & Crompton 4-Star / 5-Star BEE rated geysers with rust-proof tanks", "45% – 62% Off", "Check free installation & pipe kit offers"],
            ["Electric Blankets & Room Humidifiers", "Beurer German electric underblankets & Lifelong 5.5L ultrasonic humidifiers", "55% – 80% Off", "Fastest-selling December winter comfort picks"],
            ["Electric Kettles & Thermosteel Flasks", "Milton 1.2L multi-cooker kettles & Pigeon stainless insulated flasks", "50% – 68% Off", "Great for hostels, WFH desks & family kitchens"],
            ["Daily Kitchen Upgrades", "750W mixer grinders, induction/infrared cooktops & dry irons", "50% – 75% Off", "High durability + doorstep brand warranty"],
        ],
        "faqs": [
            (
                "Which 15L geyser offers the best value on Amazon India in December 2026?",
                "4-Star and 5-Star BEE rated 15L storage water heaters from Havells and Crompton regularly drop 45%–60% below MRP on Amazon India and include 5-year inner tank warranties.",
            ),
            (
                "Are electric underblankets safe for daily winter use in India?",
                "Certified models like Beurer UB 33 feature multi-level temperature settings, automatic overheat protection, and OEKO-TEX certified cotton fabric—making them energy-efficient alternatives to high-wattage room heaters.",
            ),
            (
                "How do I get the lowest checkout price on winter appliances?",
                "Tap any deal to open the Amazon Shopping App directly, check for any green clip-on coupon checkbox below the price, and pay with an eligible bank card or Amazon Pay ICICI credit card for 5% extra cashback.",
            ),
        ],
    },
    {
        "slug": "amazon-great-republic-day-sale-2027",
        "short_label": "🇮🇳 Republic Day Sale 2027",
        "badge": "MEGA Q1 SALE • MID-JAN 2027",
        "title": "Amazon Great Republic Day Sale 2027 Deals | BharatBazaro",
        "h1": "Amazon Great Republic Day Sale 2027 — Dates, SBI Bank Offers & Live Price Drops",
        "meta_desc": "Track Amazon Great Republic Day Sale 2027 dates, Prime early access, SBI 10% instant bank discounts & verified live price drops on BharatBazaro.",
        "keywords": "amazon great republic day sale 2027, amazon republic day sale 2027 dates, republic day sale bank offers sbi, amazon january sale 2027 india",
        "expected_window": "Expected Jan 13 – Jan 20, 2027 (Prime Early Access 24 hrs prior)",
        "bank_offer": "Expected 10% Instant Discount on SBI Credit Cards & EMI + 5% Unlimited Cashback on Amazon Pay ICICI Card",
        "subtag": "bb-fest-rep27",
        "match_keywords": ["all_time_low", "loot", "geyser", "purifier", "mixer", "cookware", "headphone", "earbud", "watch", "shoe", "laptop", "havells", "philips", "milton", "prestige", "boat", "sony"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "electronics & audio", "audio & headphones"],
        "intro": (
            "The Amazon Great Republic Day Sale 2027 is India's biggest Q1 online shopping event, typically kicking off around "
            "January 13–14 with 24-hour early access for Prime members. BharatBazaro's 24/7 price history radar already monitors "
            "live pre-sale price drops across Home & Kitchen appliances, Beauty & Grooming, Fashion, and Audio so you can spot "
            "genuine all-time lows before prices spike ahead of the sale banner."
        ),
        "playbook_rows": [
            ["Home & Kitchen Appliances", "Water purifiers, geysers, air fryers, mixer grinders (Havells, Prestige, Philips, Lifelong)", "45% – 70% Off", "Best 5%–9% value + coupon stack"],
            ["Fashion, Watches & Footwear", "Running shoes, backpacks, ethnic wear, branded watches (Puma, Campus, Fastrack, Bata)", "55% – 82% Off", "Extra 10% on 2+ items"],
            ["Beauty, Skincare & Grocery", "Value packs, trimmers, grooming combos (Dove, Nivea, Minimalist, Philips)", "30% – 60% Off", "Stack Subscribe & Save + Checkbox Coupon"],
            ["Audio, Laptops & Gadgets", "ANC headphones, earbuds, laptop accessories, SSDs (boAt, Sony, Samsung)", "35% – 75% Off", "Use 90-day chart to avoid fake MRP hikes"],
        ],
        "faqs": [
            (
                "When does the Amazon Great Republic Day Sale 2027 start in India?",
                "Based on Amazon India's annual calendar, the Great Republic Day Sale 2027 is expected to launch around January 13–14, 2027 and run through January 19–20, 2027, with Amazon Prime members getting 12 to 24 hours of early access to lightning deals and stock-limited loot drops.",
            ),
            (
                "Which bank cards offer instant discounts during Amazon Republic Day Sale 2027?",
                "Historically, Amazon India partners with SBI Credit Cards (and EMI transactions) for a 10% instant discount up to ₹1,500–₹3,500 on orders above ₹5,000, while Amazon Pay ICICI Credit Card users continue receiving 5% unlimited cashback for Prime members (3% for non-Prime) with no minimum cart limit.",
            ),
            (
                "Should I wait for Republic Day Sale 2027 or buy early pre-sale price drops now?",
                "Always check the 90-day interactive price chart on each BharatBazaro deal page. Many sellers inflate prices 7–10 days before a major festival sale and then show a smaller discount on sale day. If an item is already at a verified 90-day all-time low today, buying early often beats waiting for out-of-stock flash windows.",
            ),
            (
                "How do I get instant notifications when Republic Day 2027 loot errors drop?",
                "Join BharatBazaro's free Telegram and WhatsApp live radar channels or set a target price drop alert on any product's price chart page. Our automated engine scans Amazon India continuously and posts verified 60%–90% drops the moment they go live.",
            ),
        ],
    },
    {
        "slug": "sankranti-pongal-lohri-deals-2027",
        "short_label": "🪁 Sankranti & Pongal 2027",
        "badge": "FESTIVE HOME & GIFTING • JAN 2027",
        "title": "Sankranti, Pongal & Lohri Amazon Deals 2027 | BharatBazaro",
        "h1": "Makar Sankranti, Pongal & Lohri Sale 2027 — Best Amazon India Kitchen, Fashion & Gift Deals",
        "meta_desc": "Best Makar Sankranti, Pongal & Lohri 2027 Amazon India deals on kitchen cookware, mixer grinders, ethnic fashion, beauty & gifts with 90-day price history.",
        "keywords": "sankranti offers amazon 2027, pongal sale amazon india 2027, lohri deals amazon, sankranti kitchen appliance offers, pongal ethnic fashion deals",
        "expected_window": "Peak Festive Window: Jan 5 – Jan 16, 2027 (Lohri Jan 13 • Sankranti & Pongal Jan 14–15)",
        "bank_offer": "Amazon Pay ICICI 5% Cashback + Clip-on Kitchen & Fashion Checkbox Coupons (Up to ₹500 extra off)",
        "subtag": "bb-fest-pongal27",
        "match_keywords": ["cookware", "mixer", "grinder", "bottle", "flask", "kitchen", "kurta", "ethnic", "saree", "watch", "slipper", "shoe", "bag", "sling", "milton", "pigeon", "prestige", "havells", "purifier", "gift", "beauty"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery"],
        "intro": (
            "Celebrating Makar Sankranti, Pongal, Bhogi, or Lohri in January 2027? Harvest festival week is one of the highest-savings "
            "windows of the year on Amazon India for stainless steel cookware, pressure cookers, mixer grinders, festive kurtas, "
            "footwear, and dry-fruit or grooming gift packs. Below are today's verified live deals hand-filtered by our 90-day price tracker."
        ),
        "playbook_rows": [
            ["Pongal & Sankranti Kitchen Upgrades", "Cookware sets, stainless flasks, mixer grinders, water purifiers (Milton, Pigeon, Prestige, Havells)", "50% – 72% Off", "Check combo packs & clip-on coupons"],
            ["Festive Fashion & Footwear", "Men's & women's kurtas, watches, handbags, slippers & running shoes", "55% – 85% Off", "Highest festive markdowns of Q1"],
            ["Personal Care & Festive Gifting", "Skincare combos, perfumes, grooming kits, home decor & kitchen gift sets", "35% – 65% Off", "Stack under-₹499 gifts with free delivery"],
            ["Under ₹499 Family Return Gifts", "Insulated bottles, tiffin boxes, kitchen organizers & daily essentials", "45% – 80% Off", "Ideal for bulk Sankranti / Pongal gifting"],
        ],
        "faqs": [
            (
                "What products get the biggest discounts during Sankranti and Pongal 2027 on Amazon India?",
                "Home & Kitchen appliances (cookware sets, mixer grinders, induction cooktops, water purifiers) and Festive Fashion (kurtas, footwear, watches, handbags) see the steepest markdowns—commonly 50% to 80% off verified MRP—because Sankranti/Pongal overlaps directly with Amazon's mid-January Great Republic Day Sale.",
            ),
            (
                "When should I order gifts for Makar Sankranti and Pongal 2027 to get on-time delivery?",
                "Order between January 5 and January 10, 2027 to lock in pre-festival inventory and guarantee doorstep delivery before Bhogi (Jan 13) and Sankranti/Pongal (Jan 14–15), especially for tier-2 and tier-3 pin codes across Andhra Pradesh, Telangana, Tamil Nadu, Karnataka, and Maharashtra.",
            ),
            (
                "How does BharatBazaro check if a festive deal is genuinely cheaper than normal days?",
                "Every listing includes a live 90-day price trend chart showing its lowest recorded price, average selling price, and MRP. Deals tagged 'ALL-TIME LOW' are confirmed to be sitting at or below their lowest tracked Amazon India price.",
            ),
        ],
    },
    {
        "slug": "new-year-winter-clearance-sale-2027",
        "short_label": "❄️ Winter & New Year 2027",
        "badge": "LIVE DEC 2026 – JAN 2027",
        "title": "New Year 2027 & Winter Clearance Sale India | BharatBazaro",
        "h1": "Christmas, Year-End & New Year 2027 Amazon India Sale — Winter Geysers, Heaters & Home Deals",
        "meta_desc": "Verified Amazon India Year-End & New Year 2027 sale deals on winter geysers, room heaters, electric blankets, beauty combos & home essentials.",
        "keywords": "amazon year end sale 2026, amazon new year sale 2027, geyser offers amazon india, electric blanket deal, room heater discount amazon",
        "expected_window": "Active Now: Dec 2026 – Jan 7, 2027 (Christmas, Year-End & New Year Clearance)",
        "bank_offer": "Instant Checkbox Coupons + Amazon Pay ICICI 5% Cashback + Winter Appliance Exchange Offers",
        "subtag": "bb-fest-ny27",
        "match_keywords": ["geyser", "water heater", "heater", "blanket", "underblanket", "kettle", "thermosteel", "flask", "winter", "sweatshirt", "jacket", "cream", "moisturizer", "lotion", "hair", "havells", "beurer", "crompton", "bajaj", "milton"],
        "priority_categories": ["home & kitchen", "personal care & grocery", "fashion & footwear"],
        "intro": (
            "December and early January bring peak winter demand across India alongside Amazon's Christmas, Year-End, and New Year 2027 "
            "clearance discounts. Our live Deal Radar tracks real-time price drops on 15L–25L storage geysers, electric underblankets, "
            "insulated thermosteel flasks, winter sweatshirts, moisturizers, and New Year kitchen upgrades so you never pay peak winter MRP."
        ),
        "playbook_rows": [
            ["Winter Appliances (Geysers & Warmers)", "15L/25L storage water heaters, electric underblankets, kettles (Havells, Beurer, Crompton)", "45% – 80% Off", "Best savings before mid-Jan stockout"],
            ["Winter Skincare & Grooming", "Moisturizers, serums, body lotions, trimmers & grooming packs", "30% – 60% Off", "Stack Subscribe & Save for extra 10%"],
            ["Winter Apparel & Footwear", "Sweatshirts, hoodies, sneakers, formal shirts & backpacks", "50% – 82% Off", "Year-End brand clearance markdowns"],
            ["New Year Home & Fitness Refresh", "Insulated steel bottles, cookware sets, blenders & home organization", "45% – 70% Off", "Top rated 4★+ essentials under ₹999"],
        ],
        "faqs": [
            (
                "Are winter appliances like geysers and electric blankets cheaper in December or January?",
                "Early-to-mid December and Year-End clearance sales often deliver 50%–80% off verified MRP on brands like Havells, Crompton, and Beurer before peak January cold-wave demand causes top models to go out of stock or revert to higher prices.",
            ),
            (
                "What are the best New Year 2027 gift ideas under ₹499 and ₹999 on Amazon India?",
                "Insulated Milton/Pigeon thermosteel bottles, branded sling bags, analog watches, skincare combo kits, and Bluetooth audio accessories offer the highest perceived value under ₹499 and ₹999 with fast Prime delivery.",
            ),
            (
                "Can I set a price drop alert if a geyser or New Year gift is currently over my budget?",
                "Yes. Click any product title on BharatBazaro to open its 90-day interactive price chart, enter your target price in the Drop Alert box, and our radar will alert you the moment Amazon India drops below your target.",
            ),
        ],
    },
]


def get_festival_hub_links() -> List[Dict[str, str]]:
    """Return metadata for all active Dec 2026 – Jan 2027 festival SEO hub pages."""
    return [
        {
            "slug": hub["slug"],
            "short_label": hub["short_label"],
            "badge": hub["badge"],
            "title": hub["title"],
            "url": f"/sales/{hub['slug']}.html",
            "canonical": f"{SITE}/sales/{hub['slug']}.html",
            "expected_window": hub["expected_window"],
        }
        for hub in FESTIVAL_HUBS
    ]


def _score_deal_for_festival(d: Dict[str, Any], hub: Dict[str, Any]):
    from dealbot.ssg_engine import visitor_rank

    blob = f"{d.get('title') or ''} {d.get('brand') or ''} {d.get('category') or ''}".lower()
    cat = str(d.get("category") or "").lower()
    bonus = 0.0
    for kw in hub.get("match_keywords", []):
        if kw in blob:
            bonus += 18.0
    for pcat in hub.get("priority_categories", []):
        if pcat in cat:
            bonus += 12.0
    if d.get("is_all_time_low") or d.get("is_loot"):
        bonus += 10.0
    return (bonus, visitor_rank(d))


def _render_festival_deal_card(d: Dict[str, Any], idx: int, subtag: str) -> str:
    from dealbot.ssg_engine import _ssg_clean_title, _ssg_is_placeholder_title, _ssg_is_synthetic_mrp

    raw_title = _ssg_clean_title(d.get("title") or "")
    if _ssg_is_placeholder_title(raw_title):
        return ""
    title = html_lib.escape(raw_title)
    asin = str(d.get("asin") or "").strip().upper()
    eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)))
    icici_net = max(1, int(round(eff_price * 0.95)))
    raw_mrp = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
    raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
    if _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, d.get("mrp_verified")):
        mrp_html = ""
        disc = 0
        save_html = f'<div style="font-size:12px;color:#38bdf8;margin-bottom:10px;">💳 ₹{icici_net:,} net w/ ICICI 5% card</div>'
    else:
        mrp_html = f'<del style="color:#94a3b8;font-size:13px;margin-left:6px;">₹{raw_mrp:,}</del>'
        disc = raw_disc if raw_disc > 0 else int(round(((raw_mrp - eff_price) / raw_mrp) * 100))
        save_inr = max(0, raw_mrp - eff_price)
        save_html = (
            f'<div style="font-size:12px;color:#34d399;margin-bottom:10px;">Save ₹{save_inr:,} · ₹{icici_net:,} net w/ ICICI</div>'
            if save_inr > 0
            else f'<div style="font-size:12px;color:#38bdf8;margin-bottom:10px;">💳 ₹{icici_net:,} net w/ ICICI 5% card</div>'
        )

    aff = f"https://www.amazon.in/dp/{asin}?tag={PARTNER_TAG}&linkCode=ll1&ascsubtag={subtag}"
    deal_href = f"/deal/{asin}.html"
    svg_placeholder = "/fallback-deal.svg"
    raw_img = str(d.get("image_url") or d.get("image") or "")
    img = svg_placeholder if (not raw_img or "/images/P/" in raw_img) else html_lib.escape(raw_img, quote=True)
    prio = 'fetchpriority="high" decoding="async"' if idx < 3 else 'loading="lazy" decoding="async"'
    badge = (
        f'<span class="bb-fresh-only" style="background:#ef4444;color:#fff;padding:3px 8px;border-radius:6px;font-weight:800;font-size:12px;">{disc}% OFF</span>'
        if disc > 0 and price_is_fresh(d)
        else '<span style="background:#059669;color:#fff;padding:3px 8px;border-radius:6px;font-weight:800;font-size:12px;">VERIFIED DROP</span>'
    )
    brand = html_lib.escape(str(d.get("brand") or d.get("category") or "Amazon"))
    return (
        f'<article{fresh_scope_attr(d)} style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;">'
        f'<div><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">{badge}'
        f'<span style="color:#94a3b8;font-size:12px;font-weight:600;">{brand}</span></div>'
        f'<a href="{deal_href}" style="display:block;text-align:center;background:#fff;border-radius:10px;padding:12px;margin-bottom:12px;">'
        f'<img src="{img}" alt="{title}" width="200" height="200" {prio} onerror="this.onerror=null;this.src=\'{svg_placeholder}\';" style="object-fit:contain;max-height:175px;width:auto;margin:0 auto;" /></a>'
        f'<h3 style="font-size:14px;line-height:1.45;margin:0 0 10px;font-weight:700;"><a href="{deal_href}" style="color:#f8fafc;text-decoration:none;">{title}</a></h3></div>'
        '<div>'
        + price_block_html(
            d,
            f'<div style="font-size:20px;font-weight:800;color:#22c55e;margin-bottom:4px;">₹{eff_price:,} {mrp_html}</div>{save_html}',
            html_lib.escape(aff, quote=True),
            asof_css="font-size:11px;color:#94a3b8;margin:0 0 10px;line-height:1.35;",
            cta_css="display:block;font-weight:700;color:#38bdf8;text-decoration:none;margin-bottom:10px;",
        )
        +
        '<div style="display:flex;gap:8px;">'
        f'<a href="{aff}" target="_blank" rel="nofollow sponsored noopener" style="flex:1;text-align:center;background:#059669;color:#fff;font-weight:800;font-size:13px;padding:10px 8px;border-radius:8px;text-decoration:none;">View on Amazon ↗</a>'
        f'<a href="{deal_href}" style="text-align:center;background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.35);color:#38bdf8;font-weight:700;font-size:13px;padding:10px 10px;border-radius:8px;text-decoration:none;">📈 Chart</a>'
        '</div></div></article>'
    )


def generate_festival_hub_pages(deals: Optional[List[Dict[str, Any]]] = None, root_dir: Optional[Path] = None) -> List[str]:
    """Generate /sales/*.html festival hub pages and return their canonical URLs for sitemap.xml."""
    from dealbot.ssg_engine import _is_valid_amazon_asin, _ssg_clean_title, _ssg_is_placeholder_title, analytics_tags, cuelinks_tags

    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent
    if not deals:
        live = root_dir / "data" / "live_deals.json"
        if live.exists():
            loaded = json.loads(live.read_text(encoding="utf-8"))
            deals = loaded if isinstance(loaded, list) else []

    valid_deals = [
        d for d in (deals or [])
        if isinstance(d, dict)
        and not (d.get("is_expired") or d.get("status") == "expired")
        and _is_valid_amazon_asin(d.get("asin"))
        and not _ssg_is_placeholder_title(d.get("title") or "")
        and float(d.get("effective_price") or d.get("list_price") or 0) > 0
    ]

    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    today_iso = now.strftime("%Y-%m-%d")
    today_human = now.strftime("%d %B %Y")

    sales_dir = root_dir / "sales"
    sales_dir.mkdir(parents=True, exist_ok=True)
    generated_urls: List[str] = []

    for hub in FESTIVAL_HUBS:
        slug = hub["slug"]
        canonical = f"{SITE}/sales/{slug}.html"
        ranked = sorted(valid_deals, key=lambda d: _score_deal_for_festival(d, hub), reverse=True)[:12]
        cards_html = "\n".join(
            _render_festival_deal_card(d, i, hub["subtag"]) for i, d in enumerate(ranked)
        )

        # Clean Summary-Page ItemList (points to /deal/{asin}.html, zero Product-snippet warnings)
        list_items = [
            {
                "@type": "ListItem",
                "position": idx,
                "name": _ssg_clean_title(d.get("title") or "Amazon Deal"),
                "url": f"{SITE}/deal/{str(d.get('asin') or '').strip().upper()}.html",
            }
            for idx, d in enumerate(ranked, 1)
        ]

        schema_graph = [
            {
                "@type": "Article",
                "headline": hub["h1"],
                "description": hub["meta_desc"],
                "image": [f"{SITE}/og-banner.png"],
                "datePublished": "2026-12-05T08:00:00+05:30",
                "dateModified": now.isoformat(),
                "author": {"@type": "Organization", "name": "BharatBazaro"},
                "publisher": {
                    "@type": "Organization",
                    "name": "BharatBazaro",
                    "url": SITE,
                    "logo": {"@type": "ImageObject", "url": f"{SITE}/icon-512.png"},
                },
                "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": hub["short_label"], "item": canonical},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in hub["faqs"]
                ],
            },
        ]
        if list_items:
            schema_graph.append({
                "@type": "ItemList",
                "name": hub["h1"],
                "numberOfItems": len(list_items),
                "itemListElement": list_items,
            })

        schema_json = json.dumps({"@context": "https://schema.org", "@graph": schema_graph}, indent=2, ensure_ascii=False)

        table_rows = "\n".join(
            f'<tr><td style="padding:12px 14px;border:1px solid #334155;font-weight:700;color:#f8fafc;">{html_lib.escape(r[0])}</td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;color:#cbd5e1;">{html_lib.escape(r[1])}</td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;color:#34d399;font-weight:700;white-space:nowrap;">{html_lib.escape(r[2])}</td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;color:#fbbf24;">{html_lib.escape(r[3])}</td></tr>'
            for r in hub["playbook_rows"]
        )

        faq_blocks = "\n".join(
            f'<details open style="background:#0f172a;border:1px solid #334155;border-radius:12px;padding:16px 18px;">'
            f'<summary style="font-weight:700;color:#f8fafc;cursor:pointer;font-size:15px;">{html_lib.escape(q)}</summary>'
            f'<p style="color:#cbd5e1;font-size:14px;line-height:1.65;margin:10px 0 0;">{html_lib.escape(a)}</p>'
            f'</details>'
            for q, a in hub["faqs"]
        )

        other_fest_links = "".join(
            f'<a href="/sales/{other["slug"]}.html" style="display:inline-flex;align-items:center;gap:6px;padding:9px 14px;border-radius:10px;'
            f'background:{"rgba(16,185,129,0.18)" if other["slug"] == slug else "rgba(30,41,59,0.85)"};'
            f'border:1px solid {"#10b981" if other["slug"] == slug else "#334155"};'
            f'color:{"#34d399" if other["slug"] == slug else "#e2e8f0"};font-weight:700;font-size:13px;text-decoration:none;">'
            f'{html_lib.escape(other["short_label"])}</a>'
            for other in FESTIVAL_HUBS
        )

        page_html = f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(hub["title"])}</title>
  <meta name="description" content="{html_lib.escape(hub["meta_desc"])}" />
  <meta name="keywords" content="{html_lib.escape(hub["keywords"])}" />
  <link rel="canonical" href="{canonical}" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
  {analytics_tags()}
  <meta property="og:type" content="article" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:title" content="{html_lib.escape(hub["title"])}" />
  <meta property="og:description" content="{html_lib.escape(hub["meta_desc"])}" />
  <meta property="og:image" content="{SITE}/og-banner.png" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html_lib.escape(hub["title"])}" />
  <meta name="twitter:description" content="{html_lib.escape(hub["meta_desc"])}" />
  <meta name="twitter:image" content="{SITE}/og-banner.png" />
  <link rel="icon" href="/favicon.ico" sizes="48x48" />
  <link rel="stylesheet" href="/style.css" />
  <script type="application/ld+json">
{schema_json}
  </script>
  {PRICE_GUARD_SNIPPET}
</head>
<body style="background:#0f172a;color:#f8fafc;font-family:system-ui,-apple-system,sans-serif;margin:0;">
  <header style="background:#1e293b;border-bottom:1px solid #334155;padding:16px 24px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;">
    <a href="/" style="color:#f97316;font-size:22px;font-weight:900;text-decoration:none;">⚡ BharatBazaro</a>
    <nav style="display:flex;flex-wrap:wrap;gap:14px;font-size:14px;">
      <a href="/" style="color:#e2e8f0;text-decoration:none;font-weight:600;">All Live Deals</a>
      <a href="/home.html" style="color:#e2e8f0;text-decoration:none;">Home &amp; Kitchen</a>
      <a href="/beauty.html" style="color:#e2e8f0;text-decoration:none;">Beauty</a>
      <a href="/fashion.html" style="color:#e2e8f0;text-decoration:none;">Fashion</a>
      <a href="/under-499.html" style="color:#e2e8f0;text-decoration:none;">Under ₹499</a>
      <a href="/coupons.html" style="color:#34d399;text-decoration:none;font-weight:700;">Hidden Coupons</a>
    </nav>
  </header>
  <div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;text-align:center;font-size:0.78rem;color:#cbd5e1;">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  <main style="max-width:1200px;margin:0 auto;padding:24px;">
    <nav aria-label="Breadcrumb" style="font-size:13px;color:#94a3b8;margin-bottom:14px;">
      <a href="/" style="color:#38bdf8;text-decoration:none;">Home</a> &gt;
      <span>Festival Sale Hub</span> &gt;
      <span style="color:#e2e8f0;">{html_lib.escape(hub["short_label"])}</span>
    </nav>

    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-bottom:20px;">
      {other_fest_links}
    </div>

    <section style="background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid rgba(245,158,11,0.45);border-radius:16px;padding:26px;margin-bottom:28px;">
      <div style="display:inline-block;background:rgba(245,158,11,0.16);color:#fbbf24;border:1px solid rgba(245,158,11,0.4);font-size:12px;font-weight:800;padding:4px 10px;border-radius:6px;letter-spacing:0.04em;margin-bottom:12px;">
        {html_lib.escape(hub["badge"])} • UPDATED {today_human.upper()} IST
      </div>
      <h1 style="font-size:clamp(1.5rem,2.8vw,2.15rem);line-height:1.25;margin:0 0 12px;color:#f8fafc;">{html_lib.escape(hub["h1"])}</h1>
      <p style="color:#cbd5e1;font-size:15px;line-height:1.7;margin:0 0 18px;">{html_lib.escape(hub["intro"])}</p>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-bottom:18px;">
        <div style="background:rgba(15,23,42,0.75);border:1px solid #334155;border-radius:10px;padding:12px 14px;">
          <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;">📅 Sale Window</div>
          <div style="font-size:14px;font-weight:700;color:#38bdf8;margin-top:4px;">{html_lib.escape(hub["expected_window"])}</div>
        </div>
        <div style="background:rgba(15,23,42,0.75);border:1px solid #334155;border-radius:10px;padding:12px 14px;">
          <div style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;">💳 Bank &amp; Cashback Stack</div>
          <div style="font-size:14px;font-weight:700;color:#34d399;margin-top:4px;">{html_lib.escape(hub["bank_offer"])}</div>
        </div>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:12px;">
        <a href="https://t.me/Flash_Deals_Flipkart_Amazon" target="_blank" rel="noopener noreferrer" style="background:#0284c7;color:#fff;font-weight:800;font-size:14px;padding:11px 18px;border-radius:10px;text-decoration:none;">⚡ Get Instant Festival Alerts on Telegram</a>
        <a href="https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2" target="_blank" rel="noopener noreferrer" style="background:#16a34a;color:#fff;font-weight:800;font-size:14px;padding:11px 18px;border-radius:10px;text-decoration:none;">💬 Join WhatsApp Loot Alerts</a>
        <a href="/coupons.html" style="background:rgba(30,41,59,0.9);border:1px solid #475569;color:#f8fafc;font-weight:700;font-size:14px;padding:11px 18px;border-radius:10px;text-decoration:none;">🎟️ Browse Hidden Coupons</a>
      </div>
    </section>

    <section style="margin-bottom:36px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;margin-bottom:16px;">
        <h2 style="font-size:22px;margin:0;color:#f8fafc;">🔥 Live Verified Pre-Sale &amp; Festival Deals ({today_human})</h2>
        <span style="font-size:13px;color:#94a3b8;">Auto-refreshed from our 24/7 Amazon India price drop radar</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;">
        {cards_html}
      </div>
    </section>

    <section style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;margin-bottom:32px;">
      <h2 style="font-size:20px;margin:0 0 14px;color:#f8fafc;">📊 Category-Wise Savings &amp; Stacking Playbook</h2>
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
          <thead>
            <tr style="background:#0f172a;text-align:left;">
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Category</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Top Products to Track</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Expected Drop</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Pro Tip</th>
            </tr>
          </thead>
          <tbody>
            {table_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;margin-bottom:32px;">
      <h2 style="font-size:20px;margin:0 0 14px;color:#f8fafc;">❓ Frequently Asked Questions</h2>
      <div style="display:grid;gap:12px;">
        {faq_blocks}
      </div>
    </section>

    <section aria-label="Amazon India Direct Deals and Coupons" style="background:linear-gradient(135deg,rgba(22,163,74,0.12),rgba(15,23,42,0.9));border:1px solid rgba(74,222,128,0.35);border-radius:14px;padding:22px;margin-bottom:16px;">
      <h2 style="font-size:18px;margin:0 0 8px;color:#f8fafc;">🛒 Didn't see your exact item? Unlock Today's Amazon India Deals</h2>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0 0 14px;">Launch directly into Amazon India's live Lightning Deals, Free Clip Coupons, or Christmas Gift Store in the Amazon Shopping App:</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;">
        <a href="https://www.amazon.in/gp/goldbox?tag={PARTNER_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-goldbox-sales" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#16a34a;color:#fff;font-weight:800;font-size:13.5px;text-decoration:none;">⚡ Amazon Today's Deals ↗</a>
        <a href="https://www.amazon.in/b?node=15325111031&amp;tag={PARTNER_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-coupons-sales" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#fbbf24;font-weight:700;font-size:13.5px;text-decoration:none;">🎟️ Clip Free Amazon Coupons ↗</a>
        <a href="https://www.amazon.in/s?k=christmas+gifts+india&amp;tag={PARTNER_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-xmas-sales" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#e2e8f0;font-weight:700;font-size:13.5px;text-decoration:none;">🎄 Browse Christmas Gifts on Amazon ↗</a>
      </div>
    </section>
  </main>

  <footer style="text-align:center;padding:30px 16px;color:#64748b;font-size:13px;border-top:1px solid #1e293b;margin-top:40px;">
    <p>As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Prices, bank discounts, and availability are subject to change.</p>
    <p style="margin-top:8px;">
      <a href="/" style="color:#38bdf8;">Home</a> |
      <a href="/deals.html" style="color:#38bdf8;">All Deals</a> |
      <a href="/compare/best-water-heaters-geysers-india-2026.html" style="color:#38bdf8;">Buyer Comparisons</a> |
      <a href="/about.html" style="color:#38bdf8;">About</a> |
      <a href="/editorial-policy.html" style="color:#38bdf8;">Editorial Policy</a> |
      <a href="/affiliate-disclosure.html" style="color:#38bdf8;">Disclosure</a> |
      <a href="/privacy-policy.html" style="color:#38bdf8;">Privacy</a> |
      <a href="/terms-of-service.html" style="color:#38bdf8;">Terms</a> |
      <a href="/contact.html" style="color:#38bdf8;">Contact</a>
    </p>
  </footer>
  {cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>
</body>
</html>
"""
        (sales_dir / f"{slug}.html").write_text(page_html, encoding="utf-8")
        generated_urls.append(canonical)
        logger.info("Generated festival SEO hub: %s (%s live deals)", canonical, len(ranked))

    return generated_urls

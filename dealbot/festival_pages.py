"""
Seasonal & Indian Festival Sale SEO Hub Generator for BharatBazaro.com (Dec 2026 – Dec 2027).
Generates 15 high-intent, auto-refreshing Indian festival landing pages under /sales/*.html
plus a chronological master calendar hub at /sales/index.html so Google indexes and ages
every major Indian shopping season months ahead of peak demand.

All new 2027 hubs (and /sales/index.html) use brand-neutral, Google-Ads-policy-safe titles,
H1s, and meta descriptions (no marketplace trademarks in headlines/meta) so they serve both
organic SEO rankings and paid Google Search Quality Score safely.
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

# Approved Cuelinks partner links (cid=343988) from data/cuelinks_campaigns.json
CUELINKS_PARTNERS: Dict[str, Dict[str, str]] = {
    "plum": {
        "label": "Plum Goodness Skincare & Gift Sets",
        "tag": "Beauty Partner · Up to 15% Off Combos",
        "url": "https://linksredirect.com/?cid=343988&subid=bb_fest_plum_7771&url=https%3A%2F%2Fplumgoodness.com%2F",
    },
    "ajio_gram": {
        "label": "Ajio Gram Festive Fashion & Apparel",
        "tag": "Fashion Partner · Curated Ethnic & Casuals",
        "url": "https://linksredirect.com/?cid=343988&subid=bb_fest_ajiogram_2589&url=https%3A%2F%2Fajiogram.ajio.com%2F",
    },
    "pepperfry": {
        "label": "Pepperfry Home Decor & Furniture",
        "tag": "Home Partner · Festive Lighting & Furniture",
        "url": "https://linksredirect.com/?cid=343988&subid=bb_fest_pepperfry_4406&url=https%3A%2F%2Fwww.pepperfry.com%2F",
    },
    "boat": {
        "label": "boAt Official Store — Audio & Watches",
        "tag": "Audio Partner · Direct Warranty Offers",
        "url": "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_fest_boat_4405&url=https%3A%2F%2Fwww.boat-lifestyle.com%2F",
    },
    "tatacliq": {
        "label": "Tata CLiQ Brands & Electronics",
        "tag": "Retail Partner · Festive Brand Offers",
        "url": "https://linksredirect.com/?cid=343988&subid=bb_fest_tatacliq_4401&url=https%3A%2F%2Fwww.tatacliq.com%2F",
    },
}

FESTIVAL_HUBS: List[Dict[str, Any]] = [
    {
        "slug": "christmas-secret-santa-gifts-india-2026",
        "short_label": "🎄 Christmas & Secret Santa 2026",
        "badge": "YEAR-END WRAP-UP • DEC 2026 ARCHIVE",
        "month_label": "Dec 2026",
        "event_date": "2026-12-25",
        "active_until": "2026-12-31",
        "ads_safe": True,
        "title": "Christmas & Secret Santa Gifts India 2026 | BharatBazaro",
        "h1": "Christmas & Secret Santa Gift Ideas India (2026) — Post-Christmas & Year-End Gift Deals Under ₹499 & ₹999",
        "meta_desc": "Post-Christmas & year-end gift ideas under ₹299, ₹499 & ₹999 in India with verified 90-day price history on flasks, watches & skincare.",
        "keywords": "secret santa gifts under 500 india, christmas gifts under 1000 india, office secret santa gift ideas 2026, year end gift clearance india",
        "expected_window": "Christmas concluded Dec 25, 2026 — Year-end clearance deals active through Dec 31, 2026 (Next: New Year & Republic Day Sale 2027)",
        "bank_offer": "Year-End Clearance Markdowns + 5% Co-Branded Card Cashback + Clip-on Gift Coupons",
        "subtag": "bb-fest-xmas26",
        "partners": ["plum", "boat", "ajio_gram"],
        "match_keywords": ["gift", "bottle", "flask", "watch", "earbud", "speaker", "bag", "sling", "perfume", "grooming", "serum", "lotion", "kettle", "lunch", "tiffin", "massager", "lamp", "bulb", "sneaker", "milton", "boat", "timex", "caprese", "cetaphil", "dove"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "audio & headphones"],
        "intro": (
            "Christmas 2026 has wrapped up, and year-end clearance inventory is now live for New Year gifting, belated Secret Santa exchanges, "
            "and bulk office gifts across India. Below are today's steepest verified price drops under ₹299, ₹499, and ₹999—covering insulated flasks, "
            "branded watches, smart bulbs, skincare kits, Bluetooth audio, and kitchen gifts tracked against real 90-day price history."
        ),
        "playbook_rows": [
            ["Budget Gifts Under ₹299", "Insulated cups, smart accessories, grooming & skincare combos, kitchen tools", "45% – 80% Off", "Best bulk office & college gift picks"],
            ["Classic Tier Under ₹499", "Stainless water bottles, lunch boxes, dry irons, grooming kits & daily essentials", "50% – 78% Off", "Most popular ₹500 gift exchange tier"],
            ["Gift Upgrades Under ₹999", "Wireless speakers, sling bags, massage gadgets, cookware & branded sneakers", "55% – 85% Off", "High perceived value, check 90-day chart"],
            ["Premium Family Gifts (₹1,000+)", "Electric kettles, humidifiers, mixer grinders, watches & BLDC home upgrades", "45% – 80% Off", "Compare with upcoming Republic Day offers"],
        ],
        "faqs": [
            (
                "Are post-Christmas and year-end gift deals still worth buying in late December 2026?",
                "Yes. Between December 26 and January 7, sellers often clear remaining festive gift sets, winter skincare combos, flasks, and home accessories at steep markdowns—many sitting at 27-to-90-day tracked lows.",
            ),
            (
                "What are the best evergreen Secret Santa or office gift ideas under ₹500 in India?",
                "Insulated stainless steel water bottles (Milton, Pigeon), smart Wi-Fi LED bulbs (Philips WiZ), grooming kits, leak-proof lunch boxes, and gentle skincare sets consistently rate highest for office exchanges under ₹500.",
            ),
            (
                "Should I buy New Year gifts now or wait for the January 2027 Republic Day Sale?",
                "For under-₹999 gifting needed before January 1, verified year-end deals are already near bottom prices. For big-ticket appliances or smartphones, compare against our Republic Day Sale 2027 tracker launching mid-January.",
            ),
            (
                "How does BharatBazaro verify that festive deals are genuinely discounted?",
                "Every listing is compared against logged historical selling prices and checked for inflated MRPs, so you see real percentage drops rather than artificial holiday strikethroughs.",
            ),
        ],
    },
    {
        "slug": "winter-appliances-clearance-deals-2026",
        "short_label": "🔥 Winter Geyser & Home Deals",
        "badge": "LIVE NOW • PEAK WINTER UP TO 80% OFF",
        "month_label": "Dec 2026 – Jan 2027",
        "event_date": "2026-12-28",
        "active_until": "2027-01-31",
        "ads_safe": True,
        "title": "Winter Geyser & Heater Deals India 2026–27 | BharatBazaro",
        "h1": "Best Winter Appliance Deals in India (2026–27) — Geysers, Electric Blankets, Kettles & Humidifiers",
        "meta_desc": "Compare verified winter deals (45%–80% off) on 15L geysers, electric blankets, kettles & humidifiers in India with 90-day price history.",
        "keywords": "geyser price drop india, havells 15l geyser lowest price, electric blanket deal india, room heater price comparison india, milton electric kettle offer, ultrasonic humidifier india",
        "expected_window": "Active Now: Dec 2026 – Jan 2027 Peak Cold-Wave Clearance (Updated continuously)",
        "bank_offer": "No-Cost EMI + 5% Cashback Cards + Instant Bank Discounts on Home Appliances",
        "subtag": "bb-fest-winter26",
        "partners": ["pepperfry", "tatacliq"],
        "match_keywords": ["geyser", "water heater", "blanket", "underblanket", "humidifier", "kettle", "iron", "purifier", "mixer", "cooktop", "kadhai", "cookware", "flask", "havells", "beurer", "milton", "crompton", "lifelong", "wonderchef"],
        "priority_categories": ["home & kitchen"],
        "intro": (
            "Winter temperatures are peaking across North, Central, and South India, driving surging searches for storage geysers, electric kettles, "
            "ultrasonic room humidifiers, and heated underblankets. Our live radar filters verified 45%–80% off price drops on "
            "Havells, Crompton, Beurer, Milton, and Lifelong appliances so you lock in genuine discounts before stock runs out."
        ),
        "playbook_rows": [
            ["Storage Water Heaters (15L–25L)", "Havells & Crompton 4-Star / 5-Star BEE rated geysers with rust-proof tanks", "45% – 62% Off", "Check free installation & pipe kit offers"],
            ["Electric Blankets & Room Humidifiers", "Beurer German electric underblankets & Lifelong 5.5L ultrasonic humidifiers", "55% – 80% Off", "Fastest-selling December–January picks"],
            ["Electric Kettles & Thermosteel Flasks", "Milton 1.2L multi-cooker kettles & Pigeon stainless insulated flasks", "50% – 68% Off", "Great for hostels, WFH desks & family kitchens"],
            ["Daily Kitchen Upgrades", "750W mixer grinders, induction/infrared cooktops & dry irons", "50% – 75% Off", "High durability + doorstep brand warranty"],
        ],
        "faqs": [
            (
                "Which 15L geyser offers the best value in India this winter?",
                "4-Star and 5-Star BEE rated 15L storage water heaters from Havells and Crompton regularly drop 45%–60% below MRP and include 5-year inner tank warranties. Check bar pressure rating (8-bar for high-rise flats).",
            ),
            (
                "Are electric underblankets safe and cheaper to run than room heaters?",
                "Certified models like Beurer UB 33 feature multi-level temperature settings, automatic overheat protection, and OEKO-TEX certified cotton fabric—using roughly 60W compared to 2000W for fan room heaters.",
            ),
            (
                "How do I get the lowest checkout price on winter appliances?",
                "Open the product page to inspect its 90-day price trend chart, check for any clip-on coupon checkbox below the selling price, and stack an eligible instant bank discount or 5% cashback credit card.",
            ),
        ],
    },
    {
        "slug": "new-year-winter-clearance-sale-2027",
        "short_label": "❄️ New Year 2027 Sale",
        "badge": "LIVE NOW • DEC 2026 – JAN 7, 2027",
        "month_label": "Dec 2026 – Jan 2027",
        "event_date": "2027-01-01",
        "active_until": "2027-01-07",
        "ads_safe": True,
        "title": "New Year 2027 Sale & Clearance Deals India | BharatBazaro",
        "h1": "New Year 2027 & Year-End Clearance Sale India — Verified Deals on Geysers, Skincare, Fashion & Home",
        "meta_desc": "Live New Year 2027 & year-end clearance deals in India on geysers, blankets, skincare, sneakers & kitchenware verified by 90-day price logs.",
        "keywords": "new year sale 2027 india, year end clearance sale india, winter sale online india 2027, new year gift ideas under 500 india, geyser offers january 2027",
        "expected_window": "Active Now: Dec 26, 2026 – Jan 7, 2027 (Year-End & New Year Clearance)",
        "bank_offer": "Instant Clip-on Coupons + 5% Unlimited Card Cashback + Winter Appliance Exchange Offers",
        "subtag": "bb-fest-ny27",
        "partners": ["ajio_gram", "plum", "boat"],
        "match_keywords": ["geyser", "water heater", "heater", "blanket", "underblanket", "kettle", "thermosteel", "flask", "winter", "sweatshirt", "jacket", "cream", "moisturizer", "lotion", "hair", "havells", "beurer", "crompton", "bajaj", "milton"],
        "priority_categories": ["home & kitchen", "personal care & grocery", "fashion & footwear"],
        "intro": (
            "Late December and early January bring India's biggest year-end and New Year 2027 clearance markdowns across winter appliances, "
            "skincare combos, footwear, sweatshirts, and New Year home upgrades. Our live Deal Radar checks every price drop against recorded "
            "history so you skip inflated MRPs and grab verified New Year deals before Republic Day inventory shifts."
        ),
        "playbook_rows": [
            ["Winter Appliances (Geysers & Warmers)", "15L/25L storage water heaters, electric underblankets, kettles (Havells, Beurer, Crompton)", "45% – 80% Off", "Best savings before mid-Jan stockout"],
            ["Winter Skincare & Grooming", "Moisturizers, serums, body lotions, trimmers & grooming packs", "30% – 60% Off", "Stack Subscribe & Save / combo offers"],
            ["Winter Apparel & Footwear", "Sweatshirts, hoodies, sneakers, formal shirts & backpacks", "50% – 82% Off", "Year-End brand clearance markdowns"],
            ["New Year Home & Fitness Refresh", "Insulated steel bottles, cookware sets, blenders & home organization", "45% – 70% Off", "Top rated 4★+ essentials under ₹999"],
        ],
        "faqs": [
            (
                "Are winter appliances like geysers and electric blankets cheaper in late December or January?",
                "Year-end clearance often delivers 50%–80% off verified MRP on brands like Havells, Crompton, and Beurer before peak January cold-wave demand causes top models to go out of stock.",
            ),
            (
                "What are the best New Year 2027 gift ideas under ₹499 and ₹999 in India?",
                "Insulated Milton/Pigeon thermosteel bottles, branded sling bags, analog watches, skincare combo kits, and Bluetooth audio accessories offer the highest perceived value under ₹499 and ₹999.",
            ),
            (
                "Can I set a price drop alert if a product is currently over my budget?",
                "Yes. Click any product title on BharatBazaro to open its 90-day interactive price chart, enter your target price in the Drop Alert box, and get notified the moment it drops below your target.",
            ),
        ],
    },
    {
        "slug": "sankranti-pongal-lohri-deals-2027",
        "short_label": "🪁 Sankranti & Pongal 2027",
        "badge": "UPCOMING • JAN 13–15, 2027",
        "month_label": "Jan 2027",
        "event_date": "2027-01-15",
        "active_until": "2027-01-17",
        "ads_safe": True,
        "title": "Sankranti, Pongal & Lohri Offers 2027 | BharatBazaro",
        "h1": "Makar Sankranti, Pongal & Lohri Sale 2027 — Best Kitchen, Ethnic Fashion & Gift Deals India",
        "meta_desc": "Makar Sankranti, Pongal & Lohri 2027 deals in India (Jan 13–15) on cookware, mixer grinders, ethnic wear & gifts with 90-day price history.",
        "keywords": "makar sankranti offers 2027, pongal sale 2027 india, lohri deals 2027, sankranti kitchen appliance offers, pongal ethnic wear deals, bhogi sale offers india 2027",
        "expected_window": "Peak Festive Window: Jan 5 – Jan 16, 2027 (Lohri Wed Jan 13 • Bhogi Thu Jan 14 • Sankranti & Thai Pongal Fri Jan 15)",
        "bank_offer": "5% Card Cashback + Clip-on Kitchen & Fashion Checkbox Coupons (Stackable with Mid-Jan Sale Offers)",
        "subtag": "bb-fest-pongal27",
        "partners": ["ajio_gram", "pepperfry", "plum"],
        "match_keywords": ["cookware", "mixer", "grinder", "bottle", "flask", "kitchen", "kurta", "ethnic", "saree", "watch", "slipper", "shoe", "bag", "sling", "milton", "pigeon", "prestige", "havells", "purifier", "gift", "beauty"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery"],
        "intro": (
            "Celebrating Makar Sankranti, Thai Pongal, Bhogi, Uttarayan, or Lohri in January 2027? Harvest festival week is one of India's strongest "
            "savings windows for stainless steel cookware, pressure cookers, mixer grinders, festive kurtas, footwear, and dry-fruit or grooming gift packs. "
            "Below are today's verified live deals hand-filtered by our 90-day price tracker."
        ),
        "playbook_rows": [
            ["Pongal & Sankranti Kitchen Upgrades", "Cookware sets, stainless flasks, mixer grinders, water purifiers (Milton, Pigeon, Prestige, Havells)", "50% – 72% Off", "Check combo packs & clip-on coupons"],
            ["Festive Fashion & Footwear", "Men's & women's kurtas, watches, handbags, slippers & running shoes", "55% – 85% Off", "Highest festive markdowns of Q1"],
            ["Personal Care & Festive Gifting", "Skincare combos, perfumes, grooming kits, home decor & kitchen gift sets", "35% – 65% Off", "Stack under-₹499 gifts with free delivery"],
            ["Under ₹499 Family Return Gifts", "Insulated bottles, tiffin boxes, kitchen organizers & daily essentials", "45% – 80% Off", "Ideal for bulk Sankranti / Pongal gifting"],
        ],
        "faqs": [
            (
                "When are Lohri, Bhogi, Makar Sankranti, and Pongal in 2027?",
                "In 2027, Lohri falls on Wednesday, January 13, Bhogi on Thursday, January 14, and Makar Sankranti & Thai Pongal fall on Friday, January 15, 2027.",
            ),
            (
                "What products see the steepest discounts during Sankranti and Pongal 2027?",
                "Home & Kitchen appliances (cookware sets, mixer grinders, induction cooktops, water purifiers) and Festive Fashion (kurtas, footwear, watches, handbags) routinely drop 50%–80% off verified MRP because harvest week overlaps with mid-January Republic Day sales.",
            ),
            (
                "When should I order gifts for Makar Sankranti and Pongal 2027 for on-time delivery?",
                "Order between January 5 and January 10, 2027 to guarantee doorstep delivery before Bhogi (Jan 14) and Sankranti/Pongal (Jan 15), especially across Andhra Pradesh, Telangana, Tamil Nadu, Karnataka, Gujarat, Punjab, and Maharashtra.",
            ),
        ],
    },
    {
        "slug": "amazon-great-republic-day-sale-2027",
        "short_label": "🇮🇳 Republic Day Sale 2027",
        "badge": "MEGA Q1 SALE • MID-JAN – JAN 26, 2027",
        "month_label": "Jan 2027",
        "event_date": "2027-01-26",
        "active_until": "2027-01-28",
        "ads_safe": False,
        "title": "Amazon Republic Day Sale 2027 Dates & Deals | BharatBazaro",
        "h1": "Amazon Great Republic Day Sale 2027 — Expected Dates, SBI Bank Offers & Live Price Drops",
        "meta_desc": "Track Republic Day Sale 2027 dates (expected mid-Jan to Jan 26), early access tips, SBI 10% card offers & verified live price drops in India.",
        "keywords": "republic day sale 2027, amazon great republic day sale 2027 dates, republic day sale bank offers sbi, january sale 2027 india deals, republic day mobile home appliance offers",
        "expected_window": "Expected Start: Mid-January (~Jan 15–16, 2027) through Republic Day Tue Jan 26, 2027 (Early access 24 hrs prior)",
        "bank_offer": "Expected 10% Instant Discount on SBI Credit Cards & EMI + 5% Unlimited Cashback on Co-Branded ICICI Card",
        "subtag": "bb-fest-rep27",
        "partners": ["tatacliq", "boat", "ajio_gram"],
        "match_keywords": ["all_time_low", "loot", "geyser", "purifier", "mixer", "cookware", "headphone", "earbud", "watch", "shoe", "laptop", "havells", "philips", "milton", "prestige", "boat", "sony"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "electronics & audio", "audio & headphones"],
        "intro": (
            "The Great Republic Day Sale 2027 is India's biggest Q1 online shopping event. Republic Day falls on Tuesday, January 26, 2027, and following "
            "the 2026 schedule (which opened January 16), major marketplace sales are expected to kick off around January 15–16, 2027 with 24-hour early access "
            "for members. BharatBazaro's 24/7 price radar already monitors pre-sale drops so you catch genuine all-time lows before pre-sale price hikes."
        ),
        "playbook_rows": [
            ["Home & Kitchen Appliances", "Water purifiers, geysers, air fryers, mixer grinders (Havells, Prestige, Philips, Lifelong)", "45% – 70% Off", "Best 5%–9% value + coupon stack"],
            ["Fashion, Watches & Footwear", "Running shoes, backpacks, ethnic wear, branded watches (Puma, Campus, Fastrack, Bata)", "55% – 82% Off", "Extra 10% on 2+ items"],
            ["Beauty, Skincare & Grocery", "Value packs, trimmers, grooming combos (Dove, Nivea, Minimalist, Philips)", "30% – 60% Off", "Stack Subscribe & Save + Checkbox Coupon"],
            ["Audio, Laptops & Gadgets", "ANC headphones, earbuds, laptop accessories, SSDs (boAt, Sony, Samsung)", "35% – 75% Off", "Use 90-day chart to avoid fake MRP hikes"],
        ],
        "faqs": [
            (
                "When does the Republic Day Sale 2027 start in India?",
                "Republic Day 2027 is Tuesday, January 26. Based on the 2026 launch on January 16, major Indian e-commerce Republic Day sales are expected to open around January 15–16, 2027, with member early access 12 to 24 hours earlier. Official dates are usually announced a week prior.",
            ),
            (
                "Which bank cards offer instant discounts during Republic Day Sale 2027?",
                "Historically, Amazon India partners with SBI Credit Cards (and EMI transactions) for a 10% instant discount up to ₹1,500–₹3,500 on orders above ₹5,000, while Amazon Pay ICICI Credit Card users continue earning 5% unlimited cashback for Prime members (3% non-Prime).",
            ),
            (
                "Should I wait for Republic Day Sale 2027 or buy early pre-sale price drops now?",
                "Always check the 90-day interactive price chart on each BharatBazaro deal page. Many sellers inflate prices 7–10 days before a major festival sale and show a smaller discount on sale day. Buying a verified 90-day all-time low early often beats out-of-stock flash windows.",
            ),
            (
                "How do I get instant alerts when Republic Day 2027 price drops go live?",
                "Join BharatBazaro's free Telegram and WhatsApp live radar channels or set a target price drop alert on any product's price chart page. Our automated engine scans continuously and posts verified drops immediately.",
            ),
        ],
    },
    {
        "slug": "valentines-day-gifts-india-2027",
        "short_label": "💝 Valentine's Day 2027",
        "badge": "EARLY ACCESS • FEB 7–14, 2027",
        "month_label": "Feb 2027",
        "event_date": "2027-02-14",
        "active_until": "2027-02-15",
        "ads_safe": True,
        "title": "Valentine's Day Gifts India 2027 | BharatBazaro",
        "h1": "Valentine's Day Gift Ideas in India (2027) — Curated Picks Under ₹499, ₹999 & ₹1,999",
        "meta_desc": "Valentine's Day 2027 gifts for him & her under ₹499, ₹999 & ₹1,999: perfumes, watches, skincare hampers, sling bags & earbuds with price history.",
        "keywords": "valentines day gifts india 2027, valentine gifts under 500 india, valentine gifts under 1000 for boyfriend girlfriend, perfume gift set deals india, skincare combo gift india, valentine week sale 2027",
        "expected_window": "Valentine Week: Feb 7 – Feb 14, 2027 (Order before Feb 10 for guaranteed delivery)",
        "bank_offer": "Extra Combo Coupons on Skincare & Fragrances + 5% Card Cashback + Free Gift Wrap on Eligible Items",
        "subtag": "bb-fest-val27",
        "partners": ["plum", "boat", "ajio_gram"],
        "match_keywords": ["perfume", "fragrance", "beardo", "plum", "skincare", "serum", "lotion", "watch", "timex", "fossil", "bag", "sling", "caprese", "earbud", "speaker", "boat", "sony", "grooming", "gift", "combo", "sneaker", "shoe"],
        "priority_categories": ["personal care & grocery", "fashion & footwear", "audio & headphones"],
        "intro": (
            "Searching for Valentine's Day 2027 gifts for him or her in India without overpaying for marked-up gift boxes? "
            "From Rose Day (Feb 7) through Valentine's Day (Sunday, Feb 14, 2027), our radar highlights real discounts on perfume combos, "
            "skincare hampers, analog watches, sling bags, grooming kits, and wireless earbuds—all cross-checked against 90-day price history."
        ),
        "playbook_rows": [
            ["Perfumes & Grooming Combos", "Men's & women's EDP gift sets, beard grooming kits & body mists", "40% – 78% Off", "High-value presentation under ₹499"],
            ["Skincare & Beauty Hampers", "Gentle cleansers, serums, winter lip & body care gift boxes", "25% – 55% Off", "Stack brand coupons + combo packs"],
            ["Watches, Sling Bags & Footwear", "Timex analog watches, Caprese sling bags & Puma sneakers", "50% – 82% Off", "Check 90-day chart before gifting"],
            ["Earbuds & Smart Gadgets", "TWS wireless earbuds, Bluetooth speakers & calling smartwatches", "45% – 75% Off", "Popular Valentine gift under ₹1,499"],
        ],
        "faqs": [
            (
                "What are the best Valentine's Day gifts under ₹500 in India for 2027?",
                "Long-lasting perfume gift combos (like Beardo editions), skincare discovery kits, minimalist analog watches during clearance, insulated travel tumblers, and trendy sling pouches offer strong perceived value under ₹500.",
            ),
            (
                "By when should I order Valentine's Day gifts online in India?",
                "Order by February 9–10 for tier-2/tier-3 pin codes and by February 11–12 for metro express delivery so your gift arrives comfortably before Sunday, February 14, 2027.",
            ),
            (
                "How can I avoid fake 'Valentine Sale' MRP inflation?",
                "Every BharatBazaro product page displays a self-hosted price trend chart showing historical lows versus today's selling price—making inflated festive gift tags obvious before you buy.",
            ),
        ],
    },
    {
        "slug": "holi-sale-offers-india-2027",
        "short_label": "🎨 Holi Sale 2027",
        "badge": "EARLY ACCESS • MAR 21–22, 2027",
        "month_label": "Mar 2027",
        "event_date": "2027-03-22",
        "active_until": "2027-03-24",
        "ads_safe": True,
        "title": "Holi Sale 2027 India — Dates & Deals | BharatBazaro",
        "h1": "Holi Sale & Festive Offers 2027 India — Skin Care, Waterproof Speakers, Kurtas & Cleaning Essentials",
        "meta_desc": "Track Holi 2027 offers (Mar 21–22) on sunscreen, waterproof audio, white kurtas & home cleaning essentials in India with 90-day price history.",
        "keywords": "holi sale 2027 india, holi offers online shopping 2027, holi skincare sunscreen deals india, waterproof bluetooth speaker deals, holi ethnic wear white kurta offers, march sale india 2027",
        "expected_window": "Holika Dahan: Sun Mar 21 • Rangwali Holi: Mon Mar 22, 2027 (Festive Offers: Mar 8 – Mar 23)",
        "bank_offer": "Instant Bank Card Discounts on Large Appliances + Beauty Combo Coupons + 5% Cashback Cards",
        "subtag": "bb-fest-holi27",
        "partners": ["plum", "boat", "ajio_gram"],
        "match_keywords": ["speaker", "earbud", "waterproof", "skin", "lotion", "oil", "cleanser", "cetaphil", "serum", "cream", "soap", "hair", "kurta", "white", "t-shirt", "shirt", "shoe", "slipper", "iron", "vacuum", "washing", "cleaner", "mop"],
        "priority_categories": ["personal care & grocery", "fashion & footwear", "audio & headphones", "home & kitchen"],
        "intro": (
            "Holi 2027 arrives on Monday, March 22 (with Holika Dahan on Sunday, March 21), right as India transitions from spring into early summer. "
            "Holi shopping spikes across pre- & post-Holi skincare (cleansers, hair oils, sunscreens), IPX-rated waterproof speakers and earbuds, "
            "festive white ethnic wear, washable footwear, and home cleaning or laundry upgrades. Track verified deals here without fake sale markups."
        ),
        "playbook_rows": [
            ["Pre & Post-Holi Skin & Hair Care", "Gentle cleansers (Cetaphil), hair oils, moisturizers & soothing body care", "25% – 55% Off", "Stock up 10 days before Holi"],
            ["Waterproof Audio & Party Gear", "Splash-resistant Bluetooth speakers, TWS earbuds & outdoor lights", "40% – 75% Off", "Check IPX5/IPX7 rating specs"],
            ["Festive Wear & Washable Footwear", "Cotton kurtas, casual t-shirts, EVA slides & sneakers", "50% – 82% Off", "Great time for spring wardrobe refresh"],
            ["Home Cleaning & Kitchen Appliances", "Garment irons, vacuum cleaners, blenders & storage containers", "45% – 75% Off", "Pair with March appliance bank offers"],
        ],
        "faqs": [
            (
                "When is Holi in 2027 across India?",
                "Holika Dahan falls on Sunday evening, March 21, 2027, and Rangwali Holi (Dhulandi) is on Monday, March 22, 2027. Note that official public holidays fall on either March 22 or March 23 depending on the state.",
            ),
            (
                "What are the smartest things to buy during Holi 2027 sales?",
                "Gentle oil-free cleansers, barrier-repair creams, waterproof IPX7 Bluetooth speakers, cotton festive kurtas, and home cleaning or kitchen appliances see the best combinations of festive discounts and clip-on coupons.",
            ),
            (
                "When should I place orders to receive items before Holi 2027?",
                "Place orders by March 14–16, 2027 so deliveries arrive ahead of Holika Dahan (Mar 21) and avoid weekend courier delays.",
            ),
        ],
    },
    {
        "slug": "ugadi-gudi-padwa-vishu-baisakhi-deals-2027",
        "short_label": "🪔 Ugadi, Gudi Padwa & Vishu",
        "badge": "REGIONAL NEW YEAR • APR 7–14, 2027",
        "month_label": "Apr 2027",
        "event_date": "2027-04-07",
        "active_until": "2027-04-16",
        "ads_safe": True,
        "title": "Ugadi, Gudi Padwa & Vishu Deals 2027 | BharatBazaro",
        "h1": "Ugadi, Gudi Padwa, Vishu & Baisakhi Sale 2027 — Auspicious Home, Kitchen & Fashion Deals",
        "meta_desc": "Verified 2027 deals for Ugadi & Gudi Padwa (Apr 7), Vishu, Baisakhi & Bihu (Apr 14) on kitchenware, appliances & ethnic wear in India.",
        "keywords": "ugadi offers 2027, gudi padwa sale deals 2027, vishu kani offers kerala 2027, baisakhi shopping deals 2027, april festival sale india 2027, home appliance auspicious buying deals",
        "expected_window": "Ugadi, Gudi Padwa & Cheti Chand: Wed Apr 7 • Vishu, Baisakhi & Bihu: Wed Apr 14, 2027",
        "bank_offer": "No-Cost EMI on Appliances + Regional Festive Brand Coupons + 5% Card Cashback",
        "subtag": "bb-fest-apr27",
        "partners": ["pepperfry", "ajio_gram", "tatacliq"],
        "match_keywords": ["cookware", "pressure", "cooker", "mixer", "grinder", "purifier", "fan", "bldc", "kadhai", "flask", "dinner", "prestige", "pigeon", "havells", "crompton", "wonderchef", "kurta", "saree", "watch", "decor", "lamp"],
        "priority_categories": ["home & kitchen", "fashion & footwear"],
        "intro": (
            "April celebrates regional New Years across India—Ugadi in Andhra Pradesh, Telangana & Karnataka, Gudi Padwa in Maharashtra, "
            "Cheti Chand, Chaitra Navratri (all starting Wednesday, April 7, 2027), followed by Vishu, Baisakhi, Puthandu, and Bohag Bihu "
            "on Wednesday, April 14, 2027. Families traditionally upgrade kitchens, home appliances, and festive wardrobes during this window. "
            "Track real price drops below without falling for inflated MRPs."
        ),
        "playbook_rows": [
            ["Kitchen & Brass/Steel Upgrades", "Stainless cookware, pressure cookers, mixer grinders & casseroles", "45% – 72% Off", "Top auspicious home-upgrade category"],
            ["BLDC Fans & Energy-Saving Home", "5-Star BEE ceiling fans, water purifiers & smart lighting", "35% – 68% Off", "Prepare ahead of peak May heatwaves"],
            ["Regional Festive Fashion", "Kurtas, ethnic wear, watches, handbags & festive footwear", "50% – 82% Off", "Strong mid-spring brand markdowns"],
            ["Housewarming & Family Gifts", "Insulated flasks, dinnerware sets, decor & grooming kits", "45% – 75% Off", "Best options under ₹999"],
        ],
        "faqs": [
            (
                "What are the exact dates for Ugadi, Gudi Padwa, Vishu, and Baisakhi in 2027?",
                "In 2027, Ugadi, Gudi Padwa, Cheti Chand, and Chaitra Navratri begin on Wednesday, April 7, 2027. Vishu, Baisakhi (Vaisakhi), and Rongali Bihu fall on Wednesday, April 14, 2027.",
            ),
            (
                "Why is April a smart time to buy fans and water purifiers in India?",
                "Early April sits right before May heatwave demand peaks, giving you full stock availability, competitive EMI/card discounts, and time for free brand installation before summer hits 42°C+.",
            ),
            (
                "How do I verify an appliance discount is real during regional New Year sales?",
                "Check the 90-day interactive price chart on each BharatBazaro product page and combine clip-on coupon checkboxes with eligible bank instant discounts.",
            ),
        ],
    },
    {
        "slug": "summer-cooling-akshaya-tritiya-sale-2027",
        "short_label": "☀️ Summer & Akshaya Tritiya",
        "badge": "PLAN AHEAD • MAR–MAY 2027",
        "month_label": "May 2027",
        "event_date": "2027-05-09",
        "active_until": "2027-05-20",
        "ads_safe": True,
        "title": "Summer Sale & Akshaya Tritiya 2027 Deals | BharatBazaro",
        "h1": "Great Summer Sale & Akshaya Tritiya 2027 — BLDC Fans, Purifiers, Bottles & Cooling Appliances",
        "meta_desc": "India May 2027 Summer Sale & Akshaya Tritiya (May 9) deals on BLDC fans, water purifiers, steel flasks & cooling essentials with price checks.",
        "keywords": "summer sale 2027 india, akshaya tritiya offers 2027, bldc fan lowest price india, ro water purifier summer deals, insulated steel bottle offers india, may home appliance sale 2027",
        "expected_window": "Expected Summer Sales: Early–Mid May 2027 • Akshaya Tritiya: Sun May 9, 2027",
        "bank_offer": "No-Cost EMI + Exchange Bonus on Cooling Appliances + 10% Major Card Sale Offers (Expected)",
        "subtag": "bb-fest-sum27",
        "partners": ["pepperfry", "tatacliq", "plum"],
        "match_keywords": ["fan", "bldc", "cooler", "ac", "fridge", "refrigerator", "purifier", "ro", "water", "bottle", "flask", "thermosteel", "sunscreen", "cotton", "slipper", "blender", "juicer", "mixer", "havells", "crompton", "milton", "aquaguard"],
        "priority_categories": ["home & kitchen", "personal care & grocery"],
        "intro": (
            "May is India's peak home-cooling and hydration shopping month—anchoring major marketplace Summer Sales (historically early-to-mid May) "
            "alongside auspicious Akshaya Tritiya on Sunday, May 9, 2027. Compare live verified price drops on energy-saving BLDC ceiling fans, "
            "RO water purifiers, insulated steel water bottles, juicer-mixers, and summer skincare essentials here."
        ),
        "playbook_rows": [
            ["BLDC Ceiling Fans & Air Cooling", "5-Star BEE remote fans (Havells, Crompton) cutting electricity bills ~60%", "35% – 69% Off", "High savings over 5-month summer"],
            ["RO + UV Water Purifiers", "Mineral-balanced purifiers for borewell, tanker & municipal water", "40% – 58% Off", "Compare AMC filter costs before buying"],
            ["Insulated Steel Bottles & Flasks", "Leak-proof chilled water bottles for office, gym & school", "45% – 70% Off", "Essential summer daily carry"],
            ["Summer Skincare & Cotton Wear", "SPF sunscreens, gentle cleansers, breathable footwear & cotton basics", "30% – 65% Off", "Stack combo offers for extra off"],
        ],
        "faqs": [
            (
                "When is Akshaya Tritiya 2027 and when do India's Summer Sales usually start?",
                "Akshaya Tritiya falls on Sunday, May 9, 2027. Following 2026 patterns (May 2–17), major Indian online Summer Sales typically run across the first two weeks of May.",
            ),
            (
                "How much electricity does a BLDC ceiling fan save in an Indian summer?",
                "A 28W–32W BLDC fan consumes roughly 60% less electricity than a traditional 75W induction fan—saving around ₹1,200–₹1,500 per fan annually in heavy summer-use cities.",
            ),
            (
                "What should I check before buying an RO water purifier on sale?",
                "Match the purification tech to your source water TDS (RO+UV+TDS controller for borewell/tanker water above 300 ppm; UV+UF for soft municipal water) and compare annual filter replacement pricing.",
            ),
        ],
    },
    {
        "slug": "independence-day-freedom-sale-2027",
        "short_label": "🇮🇳 Freedom Sale Aug 2027",
        "badge": "MEGA Q3 SALE • EXPECTED AUG 2027",
        "month_label": "Aug 2027",
        "event_date": "2027-08-15",
        "active_until": "2027-08-16",
        "ads_safe": True,
        "title": "Freedom Sale 2027 India — Dates & Deals | BharatBazaro",
        "h1": "Independence Day Freedom Sale 2027 — Expected Dates, Bank Offers & Live Price Drop Tracker",
        "meta_desc": "Independence Day Freedom Sale 2027 (expected Aug 7–15) price tracker across electronics, appliances, laptops, audio & fashion in India.",
        "keywords": "independence day sale 2027 india, freedom sale 2027 dates, august online sale india 2027, freedom sale bank offers, monsoon appliance sale india 2027",
        "expected_window": "Expected Window: Aug 7 – Aug 15, 2027 (Independence Day: Sun Aug 15, 2027)",
        "bank_offer": "Expected 10% Instant Bank Card Discounts + No-Cost EMI + Exchange Bonuses",
        "subtag": "bb-fest-free27",
        "partners": ["tatacliq", "boat", "ajio_gram"],
        "match_keywords": ["laptop", "backpack", "mouse", "keyboard", "headphone", "earbud", "sony", "boat", "hp", "acer", "havells", "philips", "milton", "prestige", "shoe", "puma", "bata", "watch", "purifier"],
        "priority_categories": ["laptops & computing", "audio & headphones", "home & kitchen", "fashion & footwear"],
        "intro": (
            "India's Independence Day Freedom Sale is the marquee mid-year shopping event between Summer and Diwali—historically launching around "
            "August 7 and running through August 15. With smart back-to-college laptop gear, ANC audio, kitchen upgrades, and monsoon fashion "
            "leading discounts, BharatBazaro logs pre-sale pricing weeks ahead so you immediately spot real drops versus inflated MRPs."
        ),
        "playbook_rows": [
            ["Laptops, Backpacks & PC Gear", "Work/student bags, mice, drives, keyboards & monitors (HP, Acer, Zebronics)", "45% – 85% Off", "Strong mid-year college tech pricing"],
            ["Audio & Smart Wearables", "ANC earbuds, headphones & calling smartwatches (Sony, boAt, Fire-Boltt)", "40% – 78% Off", "Watch lightning coupon stacks"],
            ["Home & Kitchen Appliances", "Water purifiers, irons, cookware, mixer grinders & LED lighting", "45% – 75% Off", "High 90-day low probability"],
            ["Monsoon Footwear & Fashion", "Sneakers, wash-ready slip-ons, luggage & everyday apparel", "55% – 82% Off", "Extra combo discounts on 2+ units"],
        ],
        "faqs": [
            (
                "When is India's Independence Day Freedom Sale expected in 2027?",
                "Independence Day 2027 falls on Sunday, August 15. Based on 2026 schedules (August 7–15), major Freedom Sales are expected to launch around August 6–7, 2027.",
            ),
            (
                "Is Freedom Sale a good time to upgrade tech, or should I wait for Diwali?",
                "If your desired laptop accessory, audio product, or kitchen appliance hits a verified 90-day all-time low in August, Freedom Sale pricing often matches October festive lows—without festive delivery backlogs.",
            ),
            (
                "How does BharatBazaro filter fake Freedom Sale discounts?",
                "Every listing compares today's price against tracked historical selling prices and flags genuine lows while stripping suspicious MRP hikes.",
            ),
        ],
    },
    {
        "slug": "raksha-bandhan-rakhi-gifts-india-2027",
        "short_label": "🎀 Raksha Bandhan 2027",
        "badge": "EARLY ACCESS • TUE AUG 17, 2027",
        "month_label": "Aug 2027",
        "event_date": "2027-08-17",
        "active_until": "2027-08-18",
        "ads_safe": True,
        "title": "Raksha Bandhan (Rakhi) Gifts 2027 India | BharatBazaro",
        "h1": "Raksha Bandhan (Rakhi) Gifts 2027 India — Best Sibling Gift Deals Under ₹499, ₹999 & ₹1,999",
        "meta_desc": "Raksha Bandhan 2027 (Aug 17) gifts for sisters & brothers under ₹499 & ₹999: watches, skincare, perfumes, earbuds & grooming kits.",
        "keywords": "raksha bandhan gifts 2027 india, rakhi gift for sister under 500, rakhi gift for brother under 1000, rakhi sale offers 2027, sibling gift hampers india, raksha bandhan 2027 date",
        "expected_window": "Raksha Bandhan: Tue Aug 17, 2027 (Peak Gifting Window: Aug 5 – Aug 16; overlaps Freedom Sale!)",
        "bank_offer": "Freedom Sale Bank Offers + Skincare/Grooming Combo Coupons + 5% Card Cashback",
        "subtag": "bb-fest-rakhi27",
        "partners": ["plum", "boat", "ajio_gram"],
        "match_keywords": ["gift", "watch", "timex", "bag", "sling", "caprese", "perfume", "beardo", "skincare", "serum", "lotion", "cetaphil", "earbud", "smartwatch", "fire-boltt", "boat", "speaker", "grooming", "flask", "shoe", "wallet"],
        "priority_categories": ["fashion & footwear", "personal care & grocery", "audio & headphones"],
        "intro": (
            "Raksha Bandhan 2027 falls on Tuesday, August 17—right after Independence Day weekend and overlapping mid-August Freedom Sale discounts! "
            "That makes early August the smartest moment to pick gifts for sisters and brothers under ₹499, ₹999, and ₹1,999 across skincare hampers, "
            "watches, sling bags, perfumes, Bluetooth earbuds, and men's grooming kits—all verified against real price history."
        ),
        "playbook_rows": [
            ["Gifts for Sister Under ₹499–₹999", "Skincare sets, sling bags, gentle cleansers, fragrances & mugs/flasks", "40% – 80% Off", "High-value presentation with combo coupons"],
            ["Gifts for Brother Under ₹499–₹999", "Grooming kits, perfume combos, laptop sleeves, metal drives & wallets", "45% – 78% Off", "Check Freedom Sale stackable coupons"],
            ["Tech Gifts (₹999 – ₹2,499)", "TWS earbuds, calling smartwatches & portable Bluetooth speakers", "45% – 80% Off", "Compare 90-day chart before checkout"],
            ["Watches & Ethnic Apparel", "Timex analog watches, kurtas, sneakers & everyday travel bags", "50% – 82% Off", "Order before Aug 12 for timely delivery"],
        ],
        "faqs": [
            (
                "When is Raksha Bandhan in 2027?",
                "Raksha Bandhan 2027 falls on Tuesday, August 17, 2027.",
            ),
            (
                "What are the best Rakhi gifts for sisters under ₹500 and ₹1,000?",
                "Skincare combo sets (cleansers, body mists, hand creams), trendy sling pouches, insulated steel tumblers, analog fashion watches, and scented gift packs top the under-₹500 and under-₹1,000 gifting tiers.",
            ),
            (
                "When should I order Raksha Bandhan gifts online so they reach before August 17?",
                "Order by August 10–12 for outstation sibling deliveries (especially tier-2/tier-3 cities) since Independence Day weekend courier volume peaks around August 13–15.",
            ),
        ],
    },
    {
        "slug": "onam-ganesh-chaturthi-deals-2027",
        "short_label": "🌺 Ganesh & Onam 2027",
        "badge": "EARLY ACCESS • SEP 4–12, 2027",
        "month_label": "Sep 2027",
        "event_date": "2027-09-04",
        "active_until": "2027-09-14",
        "ads_safe": True,
        "title": "Ganesh Chaturthi & Onam Offers 2027 | BharatBazaro",
        "h1": "Ganesh Chaturthi & Onam Sale 2027 — Verified Festive Kitchen, Decor & Ethnic Wear Deals",
        "meta_desc": "Ganesh Chaturthi (Sep 4) & Onam (Sep 12) 2027 offers on mixer grinders, cookware, smart lighting & ethnic wear with 90-day price history.",
        "keywords": "onam offers 2027 kerala, ganesh chaturthi sale 2027 india, onam kitchen appliance deals, ganpati decoration lights offers, september festive sale india 2027, festive cookware offers",
        "expected_window": "Ganesh Chaturthi: Sat Sep 4 • Onam (Thiruvonam): Sun Sep 12, 2027 (Early Festive Deals: Aug 25 – Sep 13)",
        "bank_offer": "Early Festive Bank Offers + No-Cost EMI on Kitchen Appliances + Home Decor Combo Coupons",
        "subtag": "bb-fest-onam27",
        "partners": ["pepperfry", "ajio_gram", "tatacliq"],
        "match_keywords": ["mixer", "grinder", "cookware", "pressure", "cooker", "kadhai", "lamp", "bulb", "led", "light", "decor", "smart", "prestige", "pigeon", "wonderchef", "havells", "philips", "kurta", "saree", "watch", "dinner", "casserole"],
        "priority_categories": ["home & kitchen", "fashion & footwear"],
        "intro": (
            "September kicks off India's grand festive season with Ganesh Chaturthi on Saturday, September 4, 2027, followed immediately by "
            "Onam (Thiruvonam) on Sunday, September 12, 2027. Families across Maharashtra, Kerala, Karnataka, Telangana, and Goa shop heavily "
            "for Sadya & modak kitchen appliances, festive LED smart lighting, home decor upgrades, and ethnic wear—often ahead of peak October crowds."
        ),
        "playbook_rows": [
            ["Onam Sadya & Kitchen Appliances", "Mixer grinders, pressure cookers, induction cooktops & serving ware", "45% – 72% Off", "Best selection before October stockouts"],
            ["Ganpati Smart Lighting & Decor", "Wi-Fi RGB smart bulbs, warm festive lamps & home accents", "45% – 75% Off", "Philips WiZ & smart LED favourites"],
            ["Festive Fashion & Footwear", "Ethnic kurtas, classic watches, sarees, sandals & handbags", "50% – 82% Off", "Compare against pre-Diwali pricing"],
            ["Family Gifting & Home Care", "Dry irons, casseroles, thermosteel flasks & skincare gift sets", "40% – 75% Off", "Practical gifts under ₹999"],
        ],
        "faqs": [
            (
                "What are the exact dates for Ganesh Chaturthi and Onam in 2027?",
                "Ganesh Chaturthi falls on Saturday, September 4, 2027 (with Anant Chaturdashi on September 14), and Thiruvonam (Onam) falls on Sunday, September 12, 2027.",
            ),
            (
                "Should I buy appliances during Onam/Ganesh Chaturthi or wait for Diwali sales?",
                "Use the 90-day price history chart on each BharatBazaro listing: popular mixer grinders, smart bulbs, and cookware models often hit competitive lows in early September without the heavy October shipping congestion.",
            ),
            (
                "Which lighting upgrades give the biggest festive impact for Ganpati decor?",
                "App-controlled Wi-Fi LED smart bulbs (like Philips WiZ) let you shift from warm diya-amber tones during aarti to vibrant RGB moods for evening celebrations, and stay useful all year.",
            ),
        ],
    },
    {
        "slug": "navratri-durga-puja-dussehra-sale-2027",
        "short_label": "🪔 Navratri & Dussehra 2027",
        "badge": "EARLY ACCESS • SEP 30 – OCT 9, 2027",
        "month_label": "Sep – Oct 2027",
        "event_date": "2027-10-09",
        "active_until": "2027-10-11",
        "ads_safe": True,
        "title": "Navratri, Durga Puja & Dussehra Sale 2027 | BharatBazaro",
        "h1": "Navratri, Durga Puja & Dussehra Festive Sale 2027 — Ethnic Wear, Appliances & Audio Deals",
        "meta_desc": "Navratri (Sep 30), Durga Puja (Oct 5–9) & Dussehra (Oct 9) 2027 deals in India across fashion, appliances & audio with price history.",
        "keywords": "navratri sale 2027 india, durga puja offers 2027, dussehra sale 2027 india, festive ethnic wear deals 2027, karwa chauth gifts 2027, october mega sale india 2027",
        "expected_window": "Sharad Navratri: Sep 30 – Oct 8 • Durga Puja: Oct 5–9 • Dussehra: Sat Oct 9, 2027 (Karwa Chauth: Oct 18)",
        "bank_offer": "Expected 10% Instant Bank Card Discounts + Exchange Bonuses + No-Cost EMI (Peak Festive Wave 1)",
        "subtag": "bb-fest-nav27",
        "partners": ["ajio_gram", "pepperfry", "plum"],
        "match_keywords": ["kurta", "saree", "ethnic", "shoe", "sneaker", "watch", "bag", "sling", "perfume", "skincare", "mixer", "cookware", "purifier", "fan", "geyser", "iron", "earbud", "headphone", "speaker", "laptop", "smart"],
        "priority_categories": ["fashion & footwear", "home & kitchen", "personal care & grocery", "audio & headphones"],
        "intro": (
            "Sharad Navratri begins Thursday, September 30, 2027, building straight through Durga Puja (Oct 5–9) into Dussehra / Vijayadashami "
            "on Saturday, October 9, 2027 (and Karwa Chauth on Oct 18). Historically, Wave 1 of India's biggest annual online shopping festivals "
            "launches right around Navratri—delivering some of the year's deepest discounts on ethnic fashion, footwear, home appliances, and audio."
        ),
        "playbook_rows": [
            ["Festive Fashion, Watches & Footwear", "Kurtas, sneakers, watches, handbags & festive ethnic accessories", "55% – 85% Off", "Widest size & color stock in Wave 1"],
            ["Home & Kitchen Upgrades", "Water purifiers, mixer grinders, cookware sets, irons & BLDC fans", "45% – 75% Off", "Best stack with 10% instant bank offers"],
            ["Beauty, Skincare & Karwa Chauth Gifts", "Skincare sets, fragrances, grooming kits & gift hampers", "30% – 65% Off", "Combine combo offers + checkbox coupons"],
            ["Audio, Smartwatches & Laptops", "ANC earbuds, speakers, laptop bags & accessories", "40% – 78% Off", "Check 90-day lows before flash sellouts"],
        ],
        "faqs": [
            (
                "What are the exact dates for Navratri, Durga Puja, Dussehra, and Karwa Chauth 2027?",
                "In 2027, Sharad Navratri starts Thursday, September 30, Durga Puja main days span October 5–9 (Maha Ashtami Oct 7, Maha Navami Oct 8), Dussehra is Saturday, October 9, and Karwa Chauth falls on Monday, October 18, 2027.",
            ),
            (
                "Are Navratri Wave 1 prices better than waiting for Diwali Week?",
                "Historically, headline electronics, home appliances, and best-selling fashion sizes hit their lowest verified prices during Wave 1 (early Navratri / Durga Puja), because stock sells out rapidly before Diwali week.",
            ),
            (
                "How can I compare real discounts during mega October sales?",
                "Every deal page on BharatBazaro logs historical prices so you can confirm whether a banner discount is an authentic multi-month low or a pre-sale MRP markup.",
            ),
        ],
    },
    {
        "slug": "diwali-dhanteras-festive-sale-2027",
        "short_label": "✨ Diwali & Dhanteras 2027",
        "badge": "BIGGEST SALE OF 2027 • OCT 27–31",
        "month_label": "Oct – Nov 2027",
        "event_date": "2027-10-29",
        "active_until": "2027-11-06",
        "ads_safe": True,
        "title": "Diwali & Dhanteras Sale 2027 India Deals | BharatBazaro",
        "h1": "Diwali & Dhanteras Festive Sale 2027 — Dates, Corporate Gifts Under ₹499, Home Appliances & Bank Offers",
        "meta_desc": "Diwali 2027 (Oct 29), Dhanteras (Oct 27), Bhai Dooj (Oct 31) & Chhath Puja (Nov 4) deals, corporate gifts under ₹499, decor & bank offers.",
        "keywords": "diwali offers 2027 india, diwali sale 2027 dates, dhanteras 2027 appliance kitchen deals, corporate diwali gifts under 500 india, diwali gift ideas under 1000, bhai dooj gifts 2027, chhath puja offers 2027",
        "expected_window": "Dhanteras: Wed Oct 27 • Choti Diwali: Thu Oct 28 • Diwali: Fri Oct 29 • Bhai Dooj: Sun Oct 31 • Chhath Puja: Thu Nov 4, 2027",
        "bank_offer": "Expected 10% Instant Discounts on Major Credit/Debit Cards + 5% Unlimited Cashback + Zero-Cost EMI",
        "subtag": "bb-fest-diwali27",
        "partners": ["pepperfry", "plum", "ajio_gram", "boat"],
        "match_keywords": ["gift", "diwali", "cookware", "kadhai", "mixer", "purifier", "geyser", "fan", "bldc", "lamp", "bulb", "smart", "led", "flask", "bottle", "lunch", "tiffin", "watch", "earbud", "speaker", "bag", "trolley", "skincare", "perfume", "prestige", "milton", "havells", "philips", "crompton"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "audio & headphones"],
        "intro": (
            "Diwali 2027 falls on Friday, October 29 (earlier than 2026!), with Dhanteras on Wednesday, October 27, Govardhan Puja on October 30, "
            "Bhai Dooj on October 31, and Chhath Puja on Thursday, November 4, 2027. Because Diwali is India's biggest annual shopping festival, "
            "bookmarking and tracking real prices months in advance protects you from pre-festive MRP inflation across appliances, home decor, "
            "corporate gifts under ₹499/₹999, smart lighting, luggage, and electronics."
        ),
        "playbook_rows": [
            ["Dhanteras Home & Kitchen Buys", "Steel cookware, water purifiers, mixer grinders, geysers & BLDC fans", "45% – 75% Off", "Top auspicious & high-value picks"],
            ["Corporate & Family Gifts Under ₹499", "Insulated Milton flasks, lunch boxes, smart LED bulbs & grooming kits", "45% – 80% Off", "Practical utility gifts beat sweets boxes"],
            ["Diwali Lighting & Home Decor", "Wi-Fi RGB smart bulbs, lamps, organizers & home refresh upgrades", "45% – 78% Off", "Order early to avoid festival stockouts"],
            ["Bhai Dooj & Premium Gifting (₹999+)", "Watches, sling bags, cabin trolley luggage, skincare sets & ANC audio", "50% – 85% Off", "Verify 90-day low before bank offer stack"],
        ],
        "faqs": [
            (
                "When are Dhanteras, Diwali, Bhai Dooj, and Chhath Puja in 2027?",
                "In 2027, Dhanteras is Wednesday, October 27; Choti Diwali (Narak Chaturdashi) is Thursday, October 28; Diwali (Lakshmi Puja) is Friday, October 29; Govardhan Puja is Saturday, October 30; Bhai Dooj is Sunday, October 31; and Chhath Puja is Thursday, November 4, 2027.",
            ),
            (
                "When do India's biggest Diwali festive sales typically begin?",
                "Major marketplace festive sales generally kick off 3 to 4 weeks before Diwali—meaning late September to early October 2027—running in waves straight through Dhanteras and Diwali.",
            ),
            (
                "What are the most popular Diwali gifts for employees and colleagues under ₹500?",
                "Practical everyday gifts like insulated stainless steel water bottles, casserole/lunchbox sets, smart Wi-Fi LED bulbs, desk accessories, and grooming/skincare mini hampers consistently outperform generic gift boxes under ₹500.",
            ),
            (
                "How does BharatBazaro help shoppers avoid fake Diwali sale discounts?",
                "Our autonomous radar records prices year-round before the festive season begins, showing you verified historical lows alongside net prices after clip-on coupons and 5%–10% card cashback.",
            ),
        ],
    },
    {
        "slug": "wedding-season-black-friday-year-end-2027",
        "short_label": "💍 Wedding & Black Friday 2027",
        "badge": "Q4 SEASON • NOV – DEC 2027",
        "month_label": "Nov – Dec 2027",
        "event_date": "2027-11-26",
        "active_until": "2027-12-31",
        "ads_safe": True,
        "title": "Wedding Season & Black Friday Deals 2027 | BharatBazaro",
        "h1": "Indian Wedding Season, Black Friday & Year-End Sale 2027 — Trolleys, Appliances, Skincare & Winter Deals",
        "meta_desc": "Nov–Dec 2027 wedding gifting, Black Friday (Nov 26) tech & beauty offers, and winter appliance clearance verified by 90-day price history.",
        "keywords": "black friday sale india 2027, indian wedding gift ideas online, trolley bag luggage offers india, winter clearance sale 2027, wedding season skincare grooming deals, cyber monday india 2027",
        "expected_window": "Black Friday: Fri Nov 26, 2027 • Peak Indian Wedding & Winter Season: Nov – Dec 2027",
        "bank_offer": "International Card & Beauty Sale Discounts + Luggage/Appliance Combo Coupons + 5% Cashback Cards",
        "subtag": "bb-fest-bf27",
        "partners": ["pepperfry", "plum", "ajio_gram", "tatacliq"],
        "match_keywords": ["trolley", "luggage", "bag", "watch", "timex", "perfume", "skincare", "beauty", "grooming", "geyser", "blanket", "heater", "iron", "cookware", "mixer", "purifier", "shoe", "sneaker", "earbud", "headphone"],
        "priority_categories": ["home & kitchen", "fashion & footwear", "personal care & grocery", "audio & headphones"],
        "intro": (
            "November and December combine peak Indian wedding season, global Black Friday (Friday, November 26, 2027) and Cyber Monday beauty/tech "
            "markdowns, plus winter appliance clearance across geysers and electric blankets. Track verified drops on cabin trolley luggage, "
            "housewarming kitchen sets, bridal/grooming skincare, watches, and winter heating gear here."
        ),
        "playbook_rows": [
            ["Travel & Wedding Trolley Luggage", "Hard-shell 8-wheel cabin/check-in trolley bags & travel backpacks", "55% – 90% Off", "Huge Q4 clearance markdowns"],
            ["Wedding & Housewarming Kitchen Sets", "Cookware sets, mixer grinders, electric kettles & water purifiers", "45% – 75% Off", "High-utility family gifts"],
            ["Black Friday Beauty & Grooming", "Serums, moisturizers, perfume gift sets & premium grooming kits", "30% – 60% Off", "Peak annual beauty brand event"],
            ["Peak Winter Home Heating", "15L/25L geysers, electric underblankets & room humidifiers", "45% – 80% Off", "Lock in deals before Jan cold wave"],
        ],
        "faqs": [
            (
                "When is Black Friday 2027 in India?",
                "Black Friday falls on Friday, November 26, 2027, followed by Cyber Monday on November 29, 2027. Indian beauty, fashion, and electronics stores typically run Black Friday week events from November 21 through November 30.",
            ),
            (
                "What are the best Indian wedding or housewarming gifts under ₹2,000?",
                "Branded cookware sets, stainless thermosteel dinner/flask combos, electric multipurpose kettles, hard-shell cabin trolley bags, and classic analog watches offer lasting everyday utility.",
            ),
            (
                "How can I monitor winter appliance drops across November and December?",
                "Bookmark any product's BharatBazaro price history page and set a target drop alert—our radar continuously updates selling prices and removes out-of-stock listings automatically.",
            ),
        ],
    },
]


def _ist_today_iso() -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    return datetime.now(ist).strftime("%Y-%m-%d")


def get_festival_hub_links(featured_only: bool = False, limit: int = 6) -> List[Dict[str, Any]]:
    """
    Return metadata for Indian festival SEO hub pages.
    When featured_only=True, returns the currently live / next upcoming hubs relative to today (IST)
    so index.html always highlights the most timely shopping seasons while /sales/index.html links all 15.
    """
    today = _ist_today_iso()
    all_items = [
        {
            "slug": hub["slug"],
            "short_label": hub["short_label"],
            "badge": hub["badge"],
            "month_label": hub.get("month_label", ""),
            "title": hub["title"],
            "url": f"/sales/{hub['slug']}.html",
            "canonical": f"{SITE}/sales/{hub['slug']}.html",
            "expected_window": hub["expected_window"],
            "event_date": hub.get("event_date", "2027-12-31"),
            "active_until": hub.get("active_until", "2027-12-31"),
            "ads_safe": bool(hub.get("ads_safe", True)),
        }
        for hub in FESTIVAL_HUBS
    ]
    if not featured_only:
        return all_items

    upcoming = [h for h in all_items if h["active_until"] >= today]
    # Keep live/upcoming chronologically sorted by event date, falling back to full list end-of-year.
    upcoming.sort(key=lambda h: h["event_date"])
    return (upcoming if upcoming else all_items)[:limit]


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


def _safe_affiliate_url(d: Dict[str, Any], asin: str, raw_title: str, subtag: str) -> str:
    try:
        from dealbot.amazon_link_guard import resolve_deal_affiliate_url
        return resolve_deal_affiliate_url(d, subtag=subtag, tag=PARTNER_TAG)
    except Exception:
        from urllib.parse import quote_plus
        if d.get("link_status") == "fallback_search" or d.get("asin_verified") is False or not asin:
            q = quote_plus(raw_title[:80] or "india deals")
            return f"https://www.amazon.in/s?k={q}&tag={PARTNER_TAG}&linkCode=ll1&ascsubtag={subtag}"
        return f"https://www.amazon.in/dp/{asin}?tag={PARTNER_TAG}&linkCode=ll1&ascsubtag={subtag}"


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
        save_html = f'<div style="font-size:12px;color:#38bdf8;margin-bottom:10px;">💳 ₹{icici_net:,} net w/ 5% cashback card</div>'
    else:
        mrp_html = f'<del style="color:#94a3b8;font-size:13px;margin-left:6px;">₹{raw_mrp:,}</del>'
        disc = raw_disc if raw_disc > 0 else int(round(((raw_mrp - eff_price) / raw_mrp) * 100))
        save_inr = max(0, raw_mrp - eff_price)
        save_html = (
            f'<div style="font-size:12px;color:#34d399;margin-bottom:10px;">Save ₹{save_inr:,} · ₹{icici_net:,} net w/ 5% card</div>'
            if save_inr > 0
            else f'<div style="font-size:12px;color:#38bdf8;margin-bottom:10px;">💳 ₹{icici_net:,} net w/ 5% cashback card</div>'
        )

    aff = _safe_affiliate_url(d, asin, raw_title, subtag)
    aff_esc = html_lib.escape(aff, quote=True)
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
    brand = html_lib.escape(str(d.get("brand") or d.get("category") or "Verified Store"))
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
            aff_esc,
            asof_css="font-size:11px;color:#94a3b8;margin:0 0 10px;line-height:1.35;",
            cta_css="display:block;font-weight:700;color:#38bdf8;text-decoration:none;margin-bottom:10px;",
        )
        +
        '<div style="display:flex;gap:8px;">'
        f'<a href="{aff_esc}" target="_blank" rel="nofollow sponsored noopener" style="flex:1;text-align:center;background:#059669;color:#fff;font-weight:800;font-size:13px;padding:10px 8px;border-radius:8px;text-decoration:none;">Check Live Price ↗</a>'
        f'<a href="{deal_href}" style="text-align:center;background:rgba(56,189,248,0.14);border:1px solid rgba(56,189,248,0.35);color:#38bdf8;font-weight:700;font-size:13px;padding:10px 10px;border-radius:8px;text-decoration:none;">📈 Chart</a>'
        '</div></div></article>'
    )


def _render_partner_strip(partner_keys: List[str]) -> str:
    items = []
    for key in partner_keys:
        p = CUELINKS_PARTNERS.get(key)
        if not p:
            continue
        items.append(
            f'<a href="{html_lib.escape(p["url"], quote=True)}" target="_blank" rel="sponsored nofollow noopener" '
            f'style="display:flex;flex-direction:column;gap:3px;padding:12px 14px;border-radius:10px;background:#0f172a;border:1px solid #334155;text-decoration:none;">'
            f'<span style="font-size:11px;font-weight:700;color:#fbbf24;">#ad · {html_lib.escape(p["tag"])}</span>'
            f'<span style="font-size:13.5px;font-weight:800;color:#f8fafc;">{html_lib.escape(p["label"])} ↗</span>'
            f'</a>'
        )
    if not items:
        return ""
    return (
        '<section aria-label="Partner Festive Stores" style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:20px;margin-bottom:28px;">'
        '<h2 style="font-size:18px;margin:0 0 6px;color:#f8fafc;">🤝 More Verified Partner Festive Stores</h2>'
        '<p style="font-size:13px;color:#94a3b8;margin:0 0 12px;">Compare direct brand festive bundles alongside tracked marketplace price drops (affiliate links marked #ad):</p>'
        f'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;">{"".join(items)}</div>'
        '</section>'
    )


def _generate_calendar_index_page(sales_dir: Path, today_human: str, now_iso: str) -> str:
    """Generate /sales/index.html — Master Indian Festival Sale Calendar 2027 Hub."""
    from dealbot.ssg_engine import analytics_tags, cuelinks_tags

    canonical = f"{SITE}/sales/index.html"
    page_title = "India Festival Sale Calendar 2027 — Dates | BharatBazaro"
    page_h1 = "India Festival Sale Calendar 2027 — Every Major Shopping Event, Dates & Verified Price Drops"
    meta_desc = (
        "2027 Indian festival sale calendar: Republic Day, Sankranti, Valentine's, Holi, Ugadi, Summer, Freedom, Rakhi, Onam, Navratri, "
        "Diwali & Black Friday."
    )
    meta_kw = (
        "indian festival sale calendar 2027, upcoming online sales india 2027, republic day sale 2027, holi sale 2027, "
        "raksha bandhan gifts 2027, diwali offers 2027 india, black friday sale india 2027"
    )

    today_iso = _ist_today_iso()
    rows_html = []
    cards_html = []
    list_items = []
    for idx, hub in enumerate(FESTIVAL_HUBS, 1):
        hub_url = f"/sales/{hub['slug']}.html"
        hub_canon = f"{SITE}{hub_url}"
        status_txt = (
            "Wrapped / Archive"
            if hub.get("active_until", "2027-12-31") < today_iso
            else ("LIVE / NEXT UP" if idx <= 5 else "Indexed Early")
        )
        status_color = "#94a3b8" if status_txt == "Wrapped / Archive" else ("#34d399" if "LIVE" in status_txt else "#fbbf24")
        rows_html.append(
            f'<tr>'
            f'<td style="padding:12px 14px;border:1px solid #334155;white-space:nowrap;color:#38bdf8;font-weight:700;">{html_lib.escape(hub.get("month_label", ""))}</td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;font-weight:700;"><a href="{hub_url}" style="color:#f8fafc;text-decoration:none;">{html_lib.escape(hub["short_label"])}</a></td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;color:#cbd5e1;">{html_lib.escape(hub["expected_window"])}</td>'
            f'<td style="padding:12px 14px;border:1px solid #334155;color:{status_color};font-weight:800;white-space:nowrap;">{status_txt}</td>'
            f'</tr>'
        )
        cards_html.append(
            f'<a href="{hub_url}" style="display:flex;flex-direction:column;gap:6px;padding:16px;border-radius:14px;background:#1e293b;border:1px solid #334155;text-decoration:none;">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">'
            f'<span style="font-size:11px;font-weight:800;color:#fbbf24;">{html_lib.escape(hub.get("month_label", "").upper())}</span>'
            f'<span style="font-size:11px;font-weight:800;color:{status_color};">{status_txt}</span></div>'
            f'<div style="font-size:16px;font-weight:800;color:#f8fafc;">{html_lib.escape(hub["short_label"])} →</div>'
            f'<div style="font-size:13px;color:#cbd5e1;line-height:1.5;">{html_lib.escape(hub["meta_desc"][:135])}...</div>'
            f'</a>'
        )
        list_items.append({
            "@type": "ListItem",
            "position": idx,
            "name": hub["h1"],
            "url": hub_canon,
        })

    calendar_faqs = [
        (
            "What are the biggest online shopping festivals in India during 2027?",
            "The biggest 2027 shopping windows are Republic Day Sales (mid-Jan), Great Summer Sales & Akshaya Tritiya (early-mid May), Independence Day Freedom Sales (Aug 7–15), Navratri/Durga Puja Wave 1 (Sep 30 – Oct 9), Diwali & Dhanteras (Oct 27–31), and Black Friday / Winter Clearance (Nov–Dec).",
        ),
        (
            "When do Diwali and Dhanteras fall in 2027?",
            "In 2027, Dhanteras falls on Wednesday, October 27, Diwali (Lakshmi Puja) is Friday, October 29, Bhai Dooj is Sunday, October 31, and Chhath Puja is Thursday, November 4, 2027.",
        ),
        (
            "Why does BharatBazaro publish festival sale pages months ahead of each festival?",
            "Tracking product prices 4–12 weeks ahead of a festival lets shoppers compare genuine historical lows against fake 'festive MRP hikes'—and gives you an evergreen hub to set drop alerts before lightning deals sell out.",
        ),
        (
            "How do I avoid inflated fake discounts during Indian festival sales?",
            "Open any deal page on BharatBazaro to inspect its 90-day price history chart, compare average vs lowest selling price, clip any green checkbox coupon, and stack eligible bank card cashback.",
        ),
    ]

    schema_json = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "CollectionPage",
                "name": page_h1,
                "description": meta_desc,
                "url": canonical,
                "dateModified": now_iso,
                "isPartOf": {"@type": "WebSite", "name": "BharatBazaro", "url": SITE},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": "2027 Festival Sale Calendar", "item": canonical},
                ],
            },
            {
                "@type": "ItemList",
                "name": "India Festival Sale Hubs 2027",
                "numberOfItems": len(list_items),
                "itemListElement": list_items,
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in calendar_faqs
                ],
            },
        ],
    }, indent=2, ensure_ascii=False)

    faq_blocks = "\n".join(
        f'<details open style="background:#0f172a;border:1px solid #334155;border-radius:12px;padding:16px 18px;">'
        f'<summary style="font-weight:700;color:#f8fafc;cursor:pointer;font-size:15px;">{html_lib.escape(q)}</summary>'
        f'<p style="color:#cbd5e1;font-size:14px;line-height:1.65;margin:10px 0 0;">{html_lib.escape(a)}</p>'
        f'</details>'
        for q, a in calendar_faqs
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(page_title)}</title>
  <meta name="description" content="{html_lib.escape(meta_desc)}" />
  <meta name="keywords" content="{html_lib.escape(meta_kw)}" />
  <meta name="geo.region" content="IN" />
  <link rel="canonical" href="{canonical}" />
  <link rel="alternate" hreflang="en-IN" href="{canonical}" />
  <link rel="alternate" hreflang="x-default" href="{canonical}" />
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml" />
  <link rel="alternate" type="application/json" title="2027 Indian Festival Sale Calendar JSON" href="{SITE}/data/festival_calendar_2027.json" />
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
  {analytics_tags()}
  <meta property="og:type" content="website" />
  <meta property="og:locale" content="en_IN" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:title" content="{html_lib.escape(page_title)}" />
  <meta property="og:description" content="{html_lib.escape(meta_desc)}" />
  <meta property="og:image" content="{SITE}/og-banner.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html_lib.escape(page_title)}" />
  <meta name="twitter:description" content="{html_lib.escape(meta_desc)}" />
  <meta name="twitter:image" content="{SITE}/og-banner.png" />
  <link rel="icon" href="/favicon.ico" sizes="48x48" />
  <link rel="stylesheet" href="/style.css" />
  <script type="application/ld+json">
{schema_json}
  </script>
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
      <span style="color:#e2e8f0;">2027 India Festival Sale Calendar</span>
    </nav>

    <section style="background:linear-gradient(135deg,#1e293b,#0f172a);border:1px solid rgba(245,158,11,0.45);border-radius:16px;padding:28px;margin-bottom:28px;">
      <div style="display:inline-block;background:rgba(245,158,11,0.16);color:#fbbf24;border:1px solid rgba(245,158,11,0.4);font-size:12px;font-weight:800;padding:4px 10px;border-radius:6px;margin-bottom:12px;">
        FULL 2027 INDIA SHOPPING ROADMAP • UPDATED {today_human.upper()} IST
      </div>
      <h1 style="font-size:clamp(1.6rem,3vw,2.25rem);line-height:1.22;margin:0 0 12px;color:#f8fafc;">{html_lib.escape(page_h1)}</h1>
      <p style="color:#cbd5e1;font-size:15px;line-height:1.7;margin:0;">
        Plan smarter across every Indian festival in 2027—from Sankranti, Pongal &amp; Republic Day to Holi, Ugadi, Summer Sales, Raksha Bandhan, Onam, Navratri, Diwali, and Black Friday. Every hub below tracks real 90-day price history, bank cashback rules, and live verified drops so you never fall for inflated festive MRPs.
      </p>
    </section>

    <section style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;margin-bottom:32px;">
      <h2 style="font-size:20px;margin:0 0 14px;color:#f8fafc;">📅 Month-by-Month 2027 Indian Festival &amp; Sale Schedule</h2>
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:14px;">
          <thead>
            <tr style="background:#0f172a;text-align:left;">
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Window</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Festival / Sale Hub</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Key Dates (IST)</th>
              <th style="padding:12px 14px;border:1px solid #334155;color:#94a3b8;">Status</th>
            </tr>
          </thead>
          <tbody>
            {"".join(rows_html)}
          </tbody>
        </table>
      </div>
    </section>

    <section style="margin-bottom:32px;">
      <h2 style="font-size:22px;margin:0 0 16px;color:#f8fafc;">🧭 Browse All {len(FESTIVAL_HUBS)} Festival Sale Hubs</h2>
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:16px;">
        {"".join(cards_html)}
      </div>
    </section>

    {_render_partner_strip(["pepperfry", "plum", "ajio_gram", "boat", "tatacliq"])}

    <section style="background:#1e293b;border:1px solid #334155;border-radius:14px;padding:24px;">
      <h2 style="font-size:20px;margin:0 0 14px;color:#f8fafc;">❓ Frequently Asked Questions — 2027 Festive Shopping</h2>
      <div style="display:grid;gap:12px;">
        {faq_blocks}
      </div>
    </section>
  </main>

  <footer style="text-align:center;padding:30px 16px;color:#64748b;font-size:13px;border-top:1px solid #1e293b;margin-top:40px;">
    <p>As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Festival dates follow standard Indian 2027 Panchang calendars; marketplace sale dates are estimates based on prior years until officially announced.</p>
    <p style="margin-top:8px;">
      <a href="/" style="color:#38bdf8;">Home</a> |
      <a href="/deals.html" style="color:#38bdf8;">All Deals</a> |
      <a href="/compare/best-water-heaters-geysers-india-2026.html" style="color:#38bdf8;">Buyer Comparisons</a> |
      <a href="/about.html" style="color:#38bdf8;">About</a> |
      <a href="/affiliate-disclosure.html" style="color:#38bdf8;">Disclosure</a> |
      <a href="/privacy-policy.html" style="color:#38bdf8;">Privacy</a> |
      <a href="/contact.html" style="color:#38bdf8;">Contact</a>
    </p>
  </footer>
  {cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>
</body>
</html>
"""
    (sales_dir / "index.html").write_text(page_html, encoding="utf-8")
    logger.info("Generated master festival calendar hub: %s (%s seasonal hubs)", canonical, len(FESTIVAL_HUBS))
    return canonical


def generate_festival_hub_pages(deals: Optional[List[Dict[str, Any]]] = None, root_dir: Optional[Path] = None) -> List[str]:
    """Generate /sales/index.html and all /sales/*.html festival hub pages, returning canonical URLs for sitemap.xml."""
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
    today_human = now.strftime("%d %B %Y")

    sales_dir = root_dir / "sales"
    sales_dir.mkdir(parents=True, exist_ok=True)
    generated_urls: List[str] = [_generate_calendar_index_page(sales_dir, today_human, now.isoformat())]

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
                "name": _ssg_clean_title(d.get("title") or "Verified Deal"),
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
                    {"@type": "ListItem", "position": 2, "name": "Festival Sale Calendar 2027", "item": f"{SITE}/sales/index.html"},
                    {"@type": "ListItem", "position": 3, "name": hub["short_label"], "item": canonical},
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

        other_fest_links = (
            '<a href="/sales/index.html" style="display:inline-flex;align-items:center;gap:6px;padding:8px 13px;border-radius:10px;'
            'background:rgba(245,158,11,0.16);border:1px solid rgba(245,158,11,0.45);color:#fbbf24;font-weight:800;font-size:12.5px;text-decoration:none;">'
            '📅 Full 2027 Calendar</a>'
            + "".join(
                f'<a href="/sales/{other["slug"]}.html" style="display:inline-flex;align-items:center;gap:6px;padding:8px 12px;border-radius:10px;'
                f'background:{"rgba(16,185,129,0.18)" if other["slug"] == slug else "rgba(30,41,59,0.85)"};'
                f'border:1px solid {"#10b981" if other["slug"] == slug else "#334155"};'
                f'color:{"#34d399" if other["slug"] == slug else "#e2e8f0"};font-weight:700;font-size:12.5px;text-decoration:none;">'
                f'{html_lib.escape(other["short_label"])}</a>'
                for other in FESTIVAL_HUBS
            )
        )

        partner_strip = _render_partner_strip(hub.get("partners", ["pepperfry", "plum", "ajio_gram"]))

        page_html = f"""<!DOCTYPE html>
<html lang="en-IN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html_lib.escape(hub["title"])}</title>
  <meta name="description" content="{html_lib.escape(hub["meta_desc"])}" />
  <meta name="keywords" content="{html_lib.escape(hub["keywords"])}" />
  <meta name="geo.region" content="IN" />
  <link rel="canonical" href="{canonical}" />
  <link rel="alternate" hreflang="en-IN" href="{canonical}" />
  <link rel="alternate" hreflang="x-default" href="{canonical}" />
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml" />
  <link rel="alternate" type="application/json" title="2027 Indian Festival Sale Calendar JSON" href="{SITE}/data/festival_calendar_2027.json" />
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt" />
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />
  {analytics_tags()}
  <meta property="og:type" content="article" />
  <meta property="og:locale" content="en_IN" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:title" content="{html_lib.escape(hub["title"])}" />
  <meta property="og:description" content="{html_lib.escape(hub["meta_desc"])}" />
  <meta property="og:image" content="{SITE}/og-banner.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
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
      <a href="/sales/index.html" style="color:#fbbf24;text-decoration:none;font-weight:700;">2027 Calendar</a>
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
      <a href="/sales/index.html" style="color:#38bdf8;text-decoration:none;">Festival Sale Calendar 2027</a> &gt;
      <span style="color:#e2e8f0;">{html_lib.escape(hub["short_label"])}</span>
    </nav>

    <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:20px;">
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
        <h2 style="font-size:22px;margin:0;color:#f8fafc;">🔥 Live Verified Pre-Sale &amp; Matching Deals ({today_human})</h2>
        <span style="font-size:13px;color:#94a3b8;">Auto-refreshed from our 24/7 India price drop radar</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;">
        {cards_html}
      </div>
    </section>

    {partner_strip}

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

    <section aria-label="Today's Direct Deals and Coupons" style="background:linear-gradient(135deg,rgba(22,163,74,0.12),rgba(15,23,42,0.9));border:1px solid rgba(74,222,128,0.35);border-radius:14px;padding:22px;margin-bottom:16px;">
      <h2 style="font-size:18px;margin:0 0 8px;color:#f8fafc;">🛒 Didn't see your exact item? Unlock Today's Live Deals &amp; Coupons</h2>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0 0 14px;">Explore today's live lightning drops, free clip-on coupons, or our complete 2027 Indian festival calendar:</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;">
        <a href="https://www.amazon.in/gp/goldbox?tag={PARTNER_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-goldbox-sales" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#16a34a;color:#fff;font-weight:800;font-size:13.5px;text-decoration:none;">⚡ Today's Lightning Deals ↗</a>
        <a href="https://www.amazon.in/b?node=15325111031&amp;tag={PARTNER_TAG}&amp;linkCode=ll1&amp;ascsubtag=bb-coupons-sales" target="_blank" rel="sponsored nofollow noopener" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#fbbf24;font-weight:700;font-size:13.5px;text-decoration:none;">🎟️ Clip Free Coupons ↗</a>
        <a href="/sales/index.html" style="padding:10px 16px;border-radius:10px;background:#0f172a;border:1px solid #475569;color:#e2e8f0;font-weight:700;font-size:13.5px;text-decoration:none;">📅 Full 2027 Festival Calendar</a>
      </div>
    </section>
  </main>

  <footer style="text-align:center;padding:30px 16px;color:#64748b;font-size:13px;border-top:1px solid #1e293b;margin-top:40px;">
    <p>As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Prices, bank discounts, and availability are subject to change.</p>
    <p style="margin-top:8px;">
      <a href="/" style="color:#38bdf8;">Home</a> |
      <a href="/sales/index.html" style="color:#38bdf8;">2027 Festival Calendar</a> |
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

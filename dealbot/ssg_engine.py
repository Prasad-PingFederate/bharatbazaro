BAZAR_WIDGET_HTML = '''
  <!-- ⚡ BazarAI Floating Launcher & Chat Window -->
  <div id="bazaroAiWidget" class="bazaro-ai-widget">
    <!-- Welcome Tooltip Callout -->
    <div id="bazaroAiTooltip" class="bazaro-ai-tooltip hidden">
      <div class="tooltip-content">
        <span>👋 Looking for hidden coupons, price history, or the best deal under your budget? Ask me!</span>
        <button id="bazaroAiTooltipClose" class="tooltip-close" aria-label="Close tooltip">&times;</button>
      </div>
    </div>

    <!-- Floating Launcher Button -->
    <button id="bazaroAiLauncher" class="bazaro-ai-launcher" aria-label="Ask BazarAI Discounts Finder">
      <div class="launcher-avatar-wrap">
        <span class="launcher-icon">⚡</span>
        <span class="launcher-status-dot"></span>
      </div>
      <span class="launcher-label">⚡ Ask BazarAI • Discounts Finder</span>
      <span id="bazaroAiUnreadBadge" class="launcher-badge">1</span>
    </button>

    <!-- Chat Drawer -->
    <div id="bazaroAiDrawer" class="bazaro-ai-drawer hidden" role="dialog" aria-labelledby="bazaroAiTitle">
      <div class="drawer-header">
        <div class="drawer-header-left">
          <div class="drawer-avatar">⚡</div>
          <div class="drawer-titles">
            <h3 id="bazaroAiTitle" class="drawer-title">⚡ BazarAI — AI Discounts &amp; Coupon Finder</h3>
            <span class="drawer-subtitle">🟢 Online 24/7 • Finds Lowest Prices, Hidden Coupons &amp; Keepa Charts</span>
          </div>
        </div>
        <div class="drawer-controls">
          <button id="bazaroAiClearBtn" class="drawer-ctrl-btn" title="Clear Chat History">🗑️</button>
          <button id="bazaroAiExpandBtn" class="drawer-ctrl-btn desktop-only" title="Expand / Shrink Window">⛶</button>
          <button id="bazaroAiCloseBtn" class="drawer-ctrl-btn" title="Close Chat">&times;</button>
        </div>
      </div>

      <!-- Quick Action Chips Tray -->
      <div class="drawer-chips-tray" id="bazaroAiChips">
        <button class="ai-chip" data-prompt="🚨 Top Loot Deals">🚨 Top Loot Deals</button>
        <button class="ai-chip" data-prompt="🪙 Under ₹299 Store">🪙 Under ₹299 Store</button>
        <button class="ai-chip" data-prompt="🎟️ Hidden Coupons">🎟️ Hidden Coupons</button>
        <button class="ai-chip" data-prompt="🎧 Audio &amp; Tech Drops">🎧 Audio &amp; Tech Drops</button>
        <button class="ai-chip" data-prompt="🏠 Home &amp; Kitchen Loots">🏠 Home &amp; Kitchen Loots</button>
        <button class="ai-chip" data-prompt="📅 Amazon Sale Calendar">📅 Amazon Sale Calendar</button>
        <button class="ai-chip" data-prompt="📈 Check Amazon Link">📈 Check Amazon Link</button>
      </div>

      <!-- Message Stream Container -->
      <div class="drawer-messages" id="bazaroAiMessages"></div>

      <!-- Typing Indicator -->
      <div id="bazaroAiTyping" class="drawer-typing hidden">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-text">BazarAI is analyzing live deals...</span>
      </div>

      <!-- Input Bar -->
      <form id="bazaroAiForm" class="drawer-input-bar">
        <input type="text" id="bazaroAiInput" class="drawer-input" placeholder="Ask for any product, budget (e.g. earbuds under 999), sale info, or paste Amazon link..." autocomplete="off">
        <button type="submit" id="bazaroAiSendBtn" class="drawer-send-btn" aria-label="Send message">➤</button>
      </form>
    </div>
  </div>

  <script src="/decision_models/decision.js"></script>
  <script src="/bazaro_ai.js"></script>
'''

"""
Static Site Generation (SSG) Pre-rendering, Category Landing Pages, Price Stores,
Individual Product Pages, RSS 2.0 Feed & Rich Google Schema for BharatBazaro.com.

Pre-renders live Amazon India deals into static semantic HTML across:
1. Core Category Landing Pages:
   - index.html (Top 30 deals across all categories)
   - deals.html (Top Loot Alerts & steepest discount deals, window.INITIAL_FILTER = "loot")
   - mobiles.html (Mobile & Accessories deals, window.INITIAL_CATEGORY = "mobiles")
   - electronics.html (Electronics, Audio & Laptop deals, window.INITIAL_CATEGORY = "electronics")
   - home.html (Home & Kitchen deals, window.INITIAL_CATEGORY = "home")
   - fashion.html (Fashion & Footwear deals, window.INITIAL_CATEGORY = "fashion")
   - grocery.html (Grocery & Personal Care deals, window.INITIAL_CATEGORY = "grocery")

2. High-Intent Price Stores & Coupon Pages:
   - under-99.html (Amazon ₹99 Store, window.INITIAL_MAX_PRICE = 99)
   - under-299.html (Amazon Deals Under ₹299, window.INITIAL_MAX_PRICE = 299)
   - under-499.html (Amazon Deals Under ₹499, window.INITIAL_MAX_PRICE = 499)
   - under-999.html (Earbuds, Watches & Gadgets Under ₹999, window.INITIAL_MAX_PRICE = 999)
   - coupons.html (Hidden On-Page Coupons & Bank Offers, window.INITIAL_FILTER = "coupons")

3. Programmatic Individual Product Pages (/deal/{asin}.html):
   - Fast, SEO-optimized page per live deal with Keepa chart, price waterfall, how-to-claim, and Product schema.

4. Multi-Channel Syndication Feed:
   - feed.xml (RSS 2.0 + Yahoo Media Feed for Pinterest, X, IFTTT, Telegram, Google Discover)

5. Comprehensive XML Sitemap:
   - sitemap.xml (All 60+ canonical URLs with lastmod, priorities, and changefreq)
"""

import html as html_lib
import json
import logging
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealbot.dynamic_scorer import calculate_dynamic_deal_score, is_strict_all_time_low
from dealbot.price_freshness import (
    PRICE_GUARD_SNIPPET,
    PRICE_NOTE,
    price_asof_html,
    price_asof_label,
    price_epoch,
    price_is_fresh,
    CARD_CTA_TEXT,
    facts_html,
    scope_attr,
    stale_cta_html,
)

logger = logging.getLogger(__name__)

def _primary_tag(asin: Optional[str] = None) -> str:
    """Resolve Amazon affiliate tag via env/affiliate_tags module without hardcoded fallbacks scattered inline."""
    try:
        from dealbot.affiliate_tags import get_affiliate_tag_for_asin, get_primary_affiliate_tag
        return get_affiliate_tag_for_asin(asin) if asin else get_primary_affiliate_tag()
    except Exception:
        return (
            os.getenv("AMAZON_TAG")
            or os.getenv("AMAZON_AFFILIATE_TAG")
            or os.getenv("AMAZON_PARTNER_TAG")
            or "dammaiprasad-21"
        ).strip()


def _replace_ascsubtag(url: str, subtag: str) -> str:
    """Replace or append ascsubtag cleanly using urllib.parse (never leaves '&&' or '?&')."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
    s = str(url or "").strip()
    if not s:
        return s
    try:
        parts = urlsplit(s)
        pairs = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() != "ascsubtag"]
        pairs.append(("ascsubtag", subtag))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(pairs), parts.fragment))
    except Exception:
        sep = "&" if "?" in s else "?"
        return f"{s}{sep}ascsubtag={subtag}"


def speculation_rules_tag() -> str:
    """Emit progressive-enhancement Speculation Rules API prefetch (excludes affiliate/api/admin routes)."""
    rules = {
        "prefetch": [
            {
                "source": "document",
                "where": {
                    "and": [
                        {"href_matches": "/*"},
                        {"not": {"href_matches": "/go/*"}},
                        {"not": {"href_matches": "/a/*"}},
                        {"not": {"href_matches": "/out*"}},
                        {"not": {"href_matches": "/api/*"}},
                        {"not": {"href_matches": "/admin*"}},
                        {"not": {"href_matches": "/db*"}},
                        {"not": {"href_matches": "/promote*"}},
                        {"not": {"href_matches": "/track-b*"}},
                        {"not": {"selector_matches": "[rel~='sponsored'], [rel~='nofollow'], [data-bb-cuelinks], [target='_blank']"}},
                    ]
                },
                "eagerness": "moderate",
            }
        ]
    }
    return f'<script type="speculationrules">{json.dumps(rules, separators=(",", ":"))}</script>'


def render_share_button_html(url: str, title: str, css_class: str = "btn btn-outline", label: str = "🔗 Share / Copy Link") -> str:
    """Vanilla JS Web Share API + clipboard copy link fallback (zero external deps)."""
    esc_url = html_lib.escape(str(url or ""), quote=True)
    esc_title = html_lib.escape(str(title or "BharatBazaro Deal"), quote=True)
    return (
        f'<button type="button" class="{css_class}" data-bb-share-url="{esc_url}" '
        f'data-bb-share-title="{esc_title}" '
        'onclick="(function(b){var u=b.getAttribute(\'data-bb-share-url\')||location.href;'
        'var t=b.getAttribute(\'data-bb-share-title\')||document.title;'
        'if(navigator.share){navigator.share({title:t,url:u}).catch(function(){});return;}'
        'if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(function(){'
        'var o=b.innerHTML;b.innerHTML=\'✓ Link Copied!\';setTimeout(function(){b.innerHTML=o;},1800);}).catch(function(){});}'
        '})(this);" '
        'style="cursor:pointer;">'
        f'<span>{label}</span></button>'
    )


def _write_if_changed(path: Path, content: str) -> bool:
    """Write file only when content changed, preserving honest file mtime for sitemap lastmod."""
    try:
        if path.is_file() and path.read_text(encoding="utf-8") == content:
            return False
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def render_ssr_disclosure_banner() -> str:
    """Concise above-the-fold affiliate disclosure visible without JS (Amazon Associates + ASCI)."""
    return (
        '<div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);'
        'border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;'
        'text-align:center;font-size:0.78rem;color:#cbd5e1;">'
        '#ad As an Amazon Associate I earn from qualifying purchases. '
        'We also participate in affiliate partner programs (including Cuelinks) '
        'and may earn a commission at no extra cost to you.</div>'
    )


PAGE_CONFIGS = [
    {
        "filename": "index.html",
        "title": "BharatBazaro — Amazon India deals today & curated offers",
        "canonical": "https://bharatbazaro.com/",
        "meta_description": "Curated Amazon India picks across electronics, home, kitchen, beauty and fashion. Confirm live prices and availability on Amazon before checkout.",
        "meta_keywords": "india deals today, amazon india deals, daily offers and coupons india, online shopping deals india, festival sale deals 2027 india, bharatbazaro",
        "hero_title": 'Amazon India deals, <span class="gradient-text">priced for today</span>',
        "hero_subtitle": "We show a price only when we checked it on Amazon in the last 24 hours. For everything else, tap to see today's price.",
        "category_slug": "all",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": None,
    },
    {
        "filename": "deals.html",
        "title": "Today's Curated Amazon India Deals & Offers | BharatBazaro",
        "canonical": "https://bharatbazaro.com/deals.html",
        "meta_description": "Today's curated Amazon India deals, category highlights, and buying picks on BharatBazaro. Confirm live prices and availability on Amazon before checkout.",
        "meta_keywords": "deals today india, online offers today, curated deals india, amazon india daily picks, shopping offers india",
        "hero_title": 'Today\'s Curated <span class="gradient-text">Amazon India Deals &amp; Offers</span>',
        "hero_subtitle": "Curated Amazon India deals, category highlights, and shopping guides. Always confirm the live price on Amazon before buying.",
        "category_slug": None,
        "initial_filter": "loot",
        "initial_max_price": None,
        "breadcrumb_name": "Curated Deals",
    },
    {
        "filename": "electronics.html",
        "title": "Electronics, Headphones & Laptop Deals India | BharatBazaro",
        "canonical": "https://bharatbazaro.com/electronics.html",
        "meta_description": "Curated electronics, noise-cancelling headphones, laptops, smartwatches, and computing gear on Amazon India. Check today's price on Amazon.",
        "meta_keywords": "electronics deals india, headphones india, earbuds deals under 1000, laptop accessories offers india, smartwatch india, audio deals today",
        "hero_title": 'Electronics, Audio &amp; <span class="gradient-text">Laptop Picks Today</span>',
        "hero_subtitle": "Compare noise-cancelling headphones, laptops, PC accessories, and smart electronics. Confirm current price and warranty on Amazon.",
        "category_slug": "electronics",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": "Electronics, Audio & Computing",
    },
    {
        "filename": "home.html",
        "title": "Home & Kitchen Appliance Deals on Amazon India | BharatBazaro",
        "canonical": "https://bharatbazaro.com/home.html",
        "meta_description": "Home and kitchen appliance picks in India: air fryers, mixer grinders, cookware, water purifiers, and everyday home essentials on Amazon India.",
        "meta_keywords": "home kitchen appliances india, mixer grinder deals, air fryer india, water purifier offers india, cookware set india, geyser india",
        "hero_title": 'Home &amp; Kitchen Appliance <span class="gradient-text">Picks &amp; Offers</span>',
        "hero_subtitle": "Practical picks for air fryers, mixer grinders, cookware, water purifiers, and everyday home essentials. Check today's price on Amazon.",
        "category_slug": "home",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": "Home & Kitchen",
    },
    {
        "filename": "fashion.html",
        "title": "Branded Fashion, Shoes & Watch Picks India | BharatBazaro",
        "canonical": "https://bharatbazaro.com/fashion.html",
        "meta_description": "Curated branded fashion, footwear, sneakers, and watch picks on Amazon India. Confirm today's price, sizes, and bank offers on Amazon.",
        "meta_keywords": "branded shoes india, sneakers under 1500 india, watches india, festive ethnic wear, backpack trolley bag india, fashion deals india",
        "hero_title": 'Branded Fashion, Footwear &amp; <span class="gradient-text">Watch Picks Today</span>',
        "hero_subtitle": "Curated picks from Puma, Adidas, Casio, Levi's, sneakers, everyday wear, and accessories. Confirm sizes and live price on Amazon.",
        "category_slug": "fashion",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": "Fashion & Footwear",
    },
    {
        "filename": "grocery.html",
        "title": "Amazon India Grocery & Subscribe & Save Deals | BharatBazaro",
        "canonical": "https://bharatbazaro.com/grocery.html",
        "meta_description": "Online grocery, personal care, and daily essentials to check for on-page coupons and Subscribe & Save offers on Amazon India.",
        "meta_keywords": "daily essentials offers india, grocery combo deals india, household supplies discount, subscribe and save india, dry fruits festive pack deals",
        "hero_title": 'Online Grocery &amp; Daily <span class="gradient-text">Essentials Picks</span>',
        "hero_subtitle": "Check on-page coupons and Subscribe & Save options on daily groceries, personal care, and dry fruits.",
        "category_slug": "grocery",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": "Personal Care & Grocery",
    },
    {
        "filename": "beauty.html",
        "title": "Best Beauty, Skincare & Grooming Deals India | BharatBazaro",
        "canonical": "https://bharatbazaro.com/beauty.html",
        "meta_description": "Curated beauty, skincare & grooming picks on Amazon India: Dove, Minimalist, Cetaphil, Plum, L'Oreal & Nivea. Check today's price on Amazon.",
        "meta_keywords": "skincare deals india, beauty combo offers india, mens grooming kit discount, cetaphil plum minimalist offers, perfume gift set deals india, sunscreen deals india",
        "hero_title": 'Beauty, Skincare &amp; <span class="gradient-text">Grooming Picks India</span>',
        "hero_subtitle": "Curated skincare and grooming picks from Dove, Minimalist, Cetaphil, L'Oreal, Nivea, and more. Check expiry dates and live prices on Amazon.",
        "category_slug": "beauty",
        "initial_filter": None,
        "initial_max_price": None,
        "breadcrumb_name": "Beauty & Grooming",
        "subtag": "bb-seo-beauty",
    },
    # ── High-Intent Price Stores & Coupon Landing Pages ──
    {
        "filename": "under-99.html",
        "title": "Budget Picks Under ₹99 — Amazon India | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-99.html",
        "meta_description": "Curated everyday essentials, cables, and kitchen accessories to check under ₹99 on Amazon India. Confirm today's price before checkout.",
        "meta_keywords": "deals under 99 india, 99 store online india, products under 99 rs, cart fillers under 99, budget kitchen gadgets under 99",
        "hero_title": 'Amazon India Picks — <span class="gradient-text">Budget Under ₹99</span>',
        "hero_subtitle": "Everyday essentials, mobile accessories, and kitchen helpers to check under ₹99. Confirm live price and shipping on Amazon.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 99,
        "breadcrumb_name": "₹99 Store",
    },
    {
        "filename": "under-199.html",
        "title": "Best Amazon India Deals Under ₹199 Today | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-199.html",
        "meta_description": "Today's curated Amazon India picks under ₹199: groceries, cables, grooming tools, and daily essentials. Check live price on Amazon.",
        "meta_keywords": "deals under 199 india, products under 199 online, gifts under 200 india, budget essentials under 199, daily offers under 199",
        "hero_title": 'Top Curated Picks <span class="gradient-text">Under ₹199</span>',
        "hero_subtitle": "Curated daily essentials, cables, grooming tools, and kitchen helpers. Confirm today's price on Amazon before buying.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 199,
        "breadcrumb_name": "Deals Under ₹199",
        "subtag": "bb-seo-under199",
    },
    {
        "filename": "under-299.html",
        "title": "Daily Essentials & Value Deals Under ₹299 | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-299.html",
        "meta_description": "Everyday essentials, FMCG value packs, skincare picks, and budget finds under ₹299 on Amazon India. Check live prices on Amazon.",
        "meta_keywords": "deals under 299 india, gifts under 300 india, skincare value packs under 299, home tools under 299, return gifts under 300 india",
        "hero_title": 'Daily Essentials &amp; <span class="gradient-text">Value Picks Under ₹299</span>',
        "hero_subtitle": "Practical value packs across skincare, personal care, cables, and home essentials. Confirm live price on Amazon.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 299,
        "breadcrumb_name": "Deals Under ₹299",
        "subtag": "bb-seo-under299",
    },
    {
        "filename": "under-499.html",
        "title": "Curated Amazon India Picks Under ₹499 | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-499.html",
        "meta_description": "Curated Amazon India picks under ₹499: earbuds, everyday apparel, power accessories, and home essentials. Confirm live prices on Amazon.",
        "meta_keywords": "best products under 499 india, gifts under 500 india, deals under 499 online, festive return gifts under 500, office gift ideas under 499",
        "hero_title": 'Curated Amazon Picks <span class="gradient-text">Under ₹499</span>',
        "hero_subtitle": "Explore Bluetooth earbuds, apparel, power accessories, and home items. Confirm today's price and bank offers on Amazon.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 499,
        "breadcrumb_name": "Deals Under ₹499",
    },
    {
        "filename": "under-999.html",
        "title": "Best Earbuds, Watches & Gadgets Under ₹999 | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-999.html",
        "meta_description": "Curated earbuds, smartwatches, shoes, and gadgets under ₹999 on Amazon India. Confirm today's price, coupons, and warranty on Amazon.",
        "meta_keywords": "best gadgets under 999 india, deals under 1000 india, earbuds under 999, gifts under 1000 india, smartwatches shoes under 999",
        "hero_title": 'Best Gadgets &amp; Shoes <span class="gradient-text">Under ₹999 Today</span>',
        "hero_subtitle": "Curated picks on wireless earbuds, smartwatches, sneakers, and smart home gadgets—check live prices on Amazon.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 999,
        "breadcrumb_name": "Deals Under ₹999",
    },
    {
        "filename": "coupons.html",
        "title": "Amazon India Hidden Coupons & Bank Offers | BharatBazaro",
        "canonical": "https://bharatbazaro.com/coupons.html",
        "meta_description": "Amazon India coupon tips, Subscribe & Save offers, and bank card discounts curated by BharatBazaro. Check eligibility at checkout.",
        "meta_keywords": "hidden checkbox coupons india, extra discount coupons today, bank card cashback offers india, festive coupon stacking india, online shopping coupons",
        "hero_title": 'Hidden Checkbox Coupons & <span class="gradient-text">Bank Offer Finder</span>',
        "hero_subtitle": "Autonomous scanner tracking clip-on Amazon coupons, extra 10%–20% Subscribe & Save discounts, and promo codes.",
        "category_slug": None,
        "initial_filter": "coupons",
        "initial_max_price": None,
        "breadcrumb_name": "Hidden Coupons",
    },
    # ── Curated Budget Collections (/collections/*) ──
    {
        "filename": "collections/under-99.html",
        "title": "Curated Amazon Deals Under ₹99 & Cart Fillers | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-99.html",
        "meta_description": "Curated Amazon India deals under ₹99. Mobile cables, kitchen gadgets, stationery, and daily essentials to activate free delivery.",
        "meta_keywords": "deals under 99 india, cart fillers under 99, budget shopping india",
        "hero_title": 'Curated Deals <span class="gradient-text">Under ₹99</span>',
        "hero_subtitle": "Impulse cart fillers, mobile accessories, kitchen loots, and daily essentials under ₹99.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 99,
        "breadcrumb_name": "Under ₹99 Collection",
        "subtag": "web_col_under99",
    },
    {
        "filename": "collections/under-199.html",
        "title": "Best Amazon India Deals Under ₹199 Today | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-199.html",
        "meta_description": "Today's curated Amazon India deals under ₹199. Hand-picked groceries, cables, grooming tools, and daily essentials—check live price on Amazon.",
        "meta_keywords": "deals under 199 india, budget picks under 200, curated offers india",
        "hero_title": 'Top Curated Deals <span class="gradient-text">Under ₹199</span>',
        "hero_subtitle": "Curated daily essentials, cables, grooming tools, and kitchen helpers under ₹199.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 199,
        "breadcrumb_name": "Under ₹199 Collection",
        "subtag": "web_col_under199",
    },
    {
        "filename": "collections/under-499.html",
        "title": "Top Amazon Deals Under ₹499 — Tech & Fashion | BharatBazaro",
        "canonical": "https://bharatbazaro.com/under-499.html",
        "meta_description": "Top Amazon India loot deals under ₹499. 50%–85% off Bluetooth earbuds, watches, power banks, and branded accessories.",
        "meta_keywords": "deals under 499 india, gifts under 499, curated steals under 500 india",
        "hero_title": 'Best Steals <span class="gradient-text">Under ₹499</span>',
        "hero_subtitle": "High-value steals on Bluetooth earphones, smart accessories, home tools, and fashion under ₹499.",
        "category_slug": None,
        "initial_filter": None,
        "initial_max_price": 499,
        "breadcrumb_name": "Under ₹499 Collection",
        "subtag": "web_col_under499",
    },
    {
        "filename": "collections/loot-of-the-day.html",
        "title": "Loot of the Day — 70%–90% Off Flash Deals | BharatBazaro",
        "canonical": "https://bharatbazaro.com/deals.html",
        "meta_description": "Today's top viral loot deals and screaming price drops on Amazon India. 70% to 90% off deals updated live every 30 minutes.",
        "meta_keywords": "loot of the day india, flash deals today india, steepest price drops india",
        "hero_title": 'Loot of the Day <span class="gradient-text">(70%–90% Off)</span>',
        "hero_subtitle": "Hand-picked deals, budget finds, and daily offers—confirm the live price on Amazon before checkout.",
        "category_slug": None,
        "initial_filter": "loot",
        "initial_max_price": None,
        "breadcrumb_name": "Loot of the Day Collection",
        "subtag": "web_col_loot",
    },
]


def ensure_og_banner(root_dir: Path) -> Path:
    """Ensure a high-resolution 1200x630 landscape social preview banner exists."""
    banner_path = root_dir / "og-banner.png"
    try:
        from PIL import Image, ImageDraw, ImageFont
        if banner_path.exists():
            try:
                with Image.open(banner_path) as im:
                    if im.size == (1200, 630):
                        return banner_path
            except Exception:
                pass

        W, H = 1200, 630
        img = Image.new("RGBA", (W, H), (11, 17, 32, 255))
        draw = ImageDraw.Draw(img)

        # Gradient background
        for y in range(H):
            t = y / H
            r = int(10 * (1 - t) + 4 * t)
            g = int(22 * (1 - t) + 38 * t)
            b = int(40 * (1 - t) + 30 * t)
            draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

        # Ambient radial glow
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow)
        for rad in range(450, 0, -15):
            alpha = int(40 * (1 - rad / 450))
            gdraw.ellipse([980 - rad, 160 - rad, 980 + rad, 160 + rad], fill=(16, 185, 129, alpha))
            gdraw.ellipse([180 - rad, 480 - rad, 180 + rad, 480 + rad], fill=(6, 182, 212, int(alpha * 0.8)))
        img = Image.alpha_composite(img, glow)
        draw = ImageDraw.Draw(img)

        # Border accents
        draw.rounded_rectangle([15, 15, W - 16, H - 16], radius=24, outline=(16, 185, 129, 70), width=2)
        draw.rounded_rectangle([25, 25, W - 26, H - 26], radius=18, outline=(255, 255, 255, 20), width=1)

        # Fonts
        windir = os.environ.get("WINDIR", "C:/Windows")
        f_pill = f_title = f_h2 = f_sub = f_chip = f_url = None
        font_candidates = [
            os.path.join(windir, "Fonts", "segoeuib.ttf"),
            os.path.join(windir, "Fonts", "arialbd.ttf"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for fc in font_candidates:
            if os.path.exists(fc):
                try:
                    f_pill = ImageFont.truetype(fc, 18)
                    f_title = ImageFont.truetype(fc, 64)
                    f_h2 = ImageFont.truetype(fc, 36)
                    f_chip = ImageFont.truetype(fc, 18)
                    f_url = ImageFont.truetype(fc, 20)
                    break
                except Exception:
                    pass
        reg_candidates = [
            os.path.join(windir, "Fonts", "segoeui.ttf"),
            os.path.join(windir, "Fonts", "arial.ttf"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for rc in reg_candidates:
            if os.path.exists(rc):
                try:
                    f_sub = ImageFont.truetype(rc, 24)
                    break
                except Exception:
                    pass

        if not f_pill:
            f_pill = f_title = f_h2 = f_sub = f_chip = f_url = ImageFont.load_default()

        # Top Pill Badge
        pill_text = "⚡ AUTONOMOUS DEAL & PRICE DROP RADAR"
        bbox = draw.textbbox((0, 0), pill_text, font=f_pill)
        pw = bbox[2] - bbox[0] + 36
        ph = bbox[3] - bbox[1] + 16
        px, py = 70, 60
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(16, 185, 129, 35), outline=(16, 185, 129, 120), width=1)
        draw.text((px + 18, py + 7), pill_text, font=f_pill, fill=(52, 211, 153))

        # Icon
        icon_path = root_dir / "icon-512.png"
        if icon_path.exists():
            with Image.open(icon_path) as icon_img:
                icon_res = icon_img.convert("RGBA").resize((130, 130), Image.Resampling.LANCZOS)
                img.paste(icon_res, (70, 130), icon_res)

        # Brand Title
        draw.text((225, 135), "Bharat", font=f_title, fill=(255, 255, 255))
        b_w = draw.textbbox((225, 135), "Bharat", font=f_title)[2]
        draw.text((b_w + 5, 135), "Bazaro", font=f_title, fill=(52, 211, 153))

        # Headline & Subtitle
        draw.text((70, 290), "Live Amazon India Loot Deals, Price Drops & Hidden Coupons", font=f_h2, fill=(241, 245, 249))
        draw.text((70, 350), "Real-time price error alerts, stackable on-page coupons & Keepa charts verified 24/7", font=f_sub, fill=(148, 163, 184))

        # Feature Chips
        chips = ["🔥 Curated Daily Picks", "🛒 Check Live on Amazon", "🎟️ Coupon & Bank Tips", "📦 India Stores"]
        cx = 70
        cy = 430
        for ch in chips:
            c_box = draw.textbbox((0, 0), ch, font=f_chip)
            cw = c_box[2] - c_box[0] + 28
            ch_h = c_box[3] - c_box[1] + 14
            draw.rounded_rectangle([cx, cy, cx + cw, cy + ch_h], radius=10, fill=(30, 41, 59, 200), outline=(51, 65, 85, 255), width=1)
            draw.text((cx + 14, cy + 6), ch, font=f_chip, fill=(226, 232, 240))
            cx += cw + 16

        # Footer Bar
        draw.line([(70, 520), (W - 70, 520)], fill=(30, 41, 59, 255), width=1)
        draw.text((70, 545), "🌐 bharatbazaro.com", font=f_url, fill=(52, 211, 153))

        img.convert("RGB").save(banner_path, "PNG", optimize=True)
        logger.info(f"Generated 1200x630 og-banner at {banner_path}")
    except Exception as e:
        logger.debug(f"ensure_og_banner error: {e}")
    return banner_path


_SSG_PLACEHOLDER_TITLE_RE = re.compile(
    r"^(?:Amazon\s+Deal|Trending\s+Amazon\s+Deal|Amazon\s+Special\s+Deal|Amazon\s+Verified\s+Deal|Deal\s+on\s+Amazon)[\s\-:]*\(?B0[A-Z0-9]{8}\)?$|^B0[A-Z0-9]{8}$",
    re.IGNORECASE,
)


def _ssg_clean_title(raw_title: Any) -> str:
    """Strip scraped forum/RSS price & tag clutter (e.g. 'Rs.599 @ Amazon', '[HDFC CC]')."""
    try:
        from dealbot.sanitizers import clean_title as _clean_t
        cleaned = _clean_t(str(raw_title or ""))
        if cleaned:
            return cleaned
    except Exception:
        pass
    return html_lib.unescape(str(raw_title or "")).strip()


def _ssg_is_placeholder_title(raw_title: str) -> bool:
    clean = _ssg_clean_title(raw_title)
    if len(clean) < 8:
        return True
    if _SSG_PLACEHOLDER_TITLE_RE.match(clean):
        return True
    if re.match(r"^Amazon\s+Deal\s+B0[A-Z0-9]{8}$", clean, re.IGNORECASE):
        return True
    return False


def _ssg_is_synthetic_mrp(eff_price: int, mrp: int, disc_pct: int, mrp_verified: Optional[bool] = None) -> bool:
    if mrp_verified is False:
        return True
    if eff_price <= 0 or mrp <= eff_price:
        return True
    synthetic_15x = int(round(eff_price * 1.5))
    calc_disc = int(round(((mrp - eff_price) / mrp) * 100)) if mrp > 0 else 0
    if abs(mrp - synthetic_15x) <= 2 and (disc_pct in (33, 34) or calc_disc in (33, 34)):
        return True
    # Catch back-calculated MRPs (round(price / (1 - disc/100))) producing non-retail endings
    # even when upstream feeds mark mrp_verified=True (e.g. ₹2,889 vs real ₹1,650, ₹10,006 vs ₹5,090).
    check_disc = disc_pct if 10 <= disc_pct < 95 else calc_disc
    if 10 <= check_disc < 95:
        back_calc = int(round(eff_price / (1.0 - check_disc / 100.0)))
        odd_ending = (mrp % 10 != 0) and (mrp % 50 != 49) and (mrp % 100 != 95)
        if odd_ending and (abs(mrp - back_calc) <= 2 or abs(((mrp - eff_price) / mrp) * 100 - check_disc) <= 0.6):
            return True
    return False


def _ssg_is_synthetic_rating(rating: Any, review_count: Any, rating_verified: Optional[bool] = None) -> bool:
    if rating_verified is False:
        return True
    if rating is None or review_count is None:
        return True
    try:
        r_val = float(rating)
        c_val = int(review_count)
    except (TypeError, ValueError):
        return True
    if r_val <= 0 or c_val <= 0:
        return True
    if rating_verified is not True and abs(r_val - 4.2) < 0.01 and c_val == 1500:
        return True
    return False


def _ssg_parse_epoch_sec(raw_ts: Any) -> int:
    if raw_ts is None or raw_ts == "":
        return 0
    if isinstance(raw_ts, (int, float)):
        val = int(raw_ts)
        if val <= 0:
            return 0
        return val // 1000 if val > 100_000_000_000 else val
    s = str(raw_ts).strip()
    if not s:
        return 0
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        val = int(float(s))
        return val // 1000 if val > 100_000_000_000 else val
    m_ist = re.match(r"^(\d{4}-\d{2}-\d{2})[T\s]+(\d{2}:\d{2}(?::\d{2})?)\s*IST$", s, re.I)
    if m_ist:
        t_part = m_ist.group(2) if len(m_ist.group(2)) > 5 else f"{m_ist.group(2)}:00"
        try:
            dt = datetime.fromisoformat(f"{m_ist.group(1)}T{t_part}+05:30")
            return int(dt.timestamp())
        except Exception:
            return 0
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return int(dt.timestamp())
    except Exception:
        return 0


def render_deal_card_html(d: Dict[str, Any], card_index: int = 0, subtag: Optional[str] = None) -> str:
    """Render a decluttered, semantic HTML deal card matching client-side createDealCardHtml in app.js."""
    asin = html_lib.escape(str(d.get("asin") or "B0UNKNOWN0"))
    raw_title = _ssg_clean_title(d.get("title") or "")
    if _ssg_is_placeholder_title(raw_title):
        return ""
    title = html_lib.escape(raw_title)

    eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)))
    if eff_price <= 0:
        return ""

    raw_mrp = int(round(float(d.get("mrp") or 0)))
    raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
    if _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, d.get("mrp_verified")):
        mrp = 0
        disc_pct = 0
        savings_inr = 0
    else:
        mrp = raw_mrp
        disc_pct = raw_disc if raw_disc > 0 else int(round(((mrp - eff_price) / mrp) * 100))
        savings_inr = max(0, mrp - eff_price)

    brand_chip = html_lib.escape(str(d.get("brand") or d.get("retailer") or d.get("category") or "Amazon"))

    card_subtag = subtag or "bb-grid"
    from dealbot.amazon_link_guard import build_amazon_search_url, is_broken_deal_record, is_valid_asin

    retailer_lower = str(d.get("retailer") or d.get("merchant") or "amazon").strip().lower()
    raw_existing_url = str(d.get("affiliate_url_grid") or d.get("affiliate_url") or d.get("url") or "").strip()
    is_non_amazon_deal = (
        retailer_lower not in ("", "amazon", "amazon india")
        or any(h in raw_existing_url.lower() for h in ("linksredirect.com", "clnk.in", "flipkart.", "myntra.", "ajio.", "croma.", "nykaa.", "tatacliq.", "plumgoodness.", "oppo.", "realme."))
    )

    if is_non_amazon_deal and raw_existing_url.startswith(("http://", "https://")):
        raw_aff = raw_existing_url
    elif is_broken_deal_record(d) or not is_valid_asin(d.get("asin")):
        raw_aff = build_amazon_search_url(d.get("title"), subtag=card_subtag)
    elif card_subtag == "bb-grid" and d.get("affiliate_url_grid"):
        raw_aff = d.get("affiliate_url_grid")
    elif d.get("base_affiliate_url"):
        raw_aff = _replace_ascsubtag(d.get("base_affiliate_url"), card_subtag)
    elif d.get("affiliate_url"):
        raw_aff = _replace_ascsubtag(d.get("affiliate_url"), card_subtag)
    else:
        raw_aff = f"https://www.amazon.in/dp/{asin}?tag={_primary_tag(asin)}&linkCode=ll1&ascsubtag={card_subtag}"
    cuelinks_attr = ' data-bb-cuelinks="1"' if is_non_amazon_deal else ""
    link_rel = "sponsored nofollow noopener"
    aff_btn_url = html_lib.escape(raw_aff)
    aff_img_url = html_lib.escape(raw_aff)
    aff_title_url = html_lib.escape(raw_aff)
    aff_price_url = html_lib.escape(raw_aff)
    aff_coupon_url = html_lib.escape(raw_aff)

    raw_img_url = str(d.get("image_url") or "")
    svg_placeholder = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg=="
    if not raw_img_url or "/images/P/" in raw_img_url:
        image_url = svg_placeholder
    else:
        image_url = html_lib.escape(raw_img_url)

    is_loot = bool(d.get("is_loot"))
    deal_page_url = f"/deal/{asin}.html"

    real_deal_score = calculate_dynamic_deal_score(d)
    strict_atl = is_strict_all_time_low(d)

    # Declutter badges: max 1 primary badge per card
    primary_badge = ""
    if strict_atl:
        primary_badge = '<span class="badge-tag badge-loot">📉 LOWEST PRICE WE HAVE SEEN</span>'
    elif is_loot and disc_pct >= 40:
        primary_badge = '<span class="badge-tag badge-loot">🚨 LOOT ALERT</span>'
    elif (d.get("coupon_discount") or 0) > 0 or d.get("coupon_text") or d.get("promo_code"):
        primary_badge = '<span class="badge-tag badge-drop">🎟️ COUPON DEAL</span>'
    elif disc_pct >= 30 or savings_inr >= 1000:
        primary_badge = '<span class="badge-tag badge-drop">⚡ PRICE DROP</span>'
    elif d.get("brand_tier") == "tier1":
        primary_badge = '<span class="badge-tag badge-tier1">🏆 TIER-1 BRAND</span>'
    elif price_is_fresh(d):
        primary_badge = '<span class="badge-tag badge-new">✓ PRICE CHECKED</span>'
    else:
        primary_badge = '<span class="badge-tag badge-new">🛍️ ON AMAZON</span>'

    reels_num = card_index + 1

    # Amazon Associates: a price is shown only with its "as of" time and only
    # when fetched within 24h; otherwise a neutral "Check price on Amazon" CTA.
    price_fresh = price_is_fresh(d)
    price_scope = scope_attr(d) if price_fresh else ""
    # Verified-only rating & reviews
    rating = d.get("rating")
    review_count = d.get("review_count")
    rating_html = ""
    if not _ssg_is_synthetic_rating(rating, review_count, d.get("rating_verified")):
        rev_str = f'<span class="reviews-count">({int(review_count):,})</span>'
        rating_html = f'''
            <div class="rating-chip">
              <span>⭐ {float(rating):.1f}</span>
              {rev_str}
            </div>'''

    mrp_html = f'<span class="original-mrp">₹{mrp:,}</span>' if (mrp > eff_price) else ""
    disc_html = f'<span class="discount-badge">{disc_pct}% OFF</span>' if (mrp > eff_price and disc_pct > 0) else ""
    savings_html = f'<div class="savings-line">Save ₹{savings_inr:,} off the MRP on Amazon</div>' if savings_inr > 0 else ""

    coupon_claim_banner = ""
    coupon_disc = d.get("coupon_discount")
    coupon_text = d.get("coupon_text")
    promo_code = d.get("promo_code")
    if coupon_disc or coupon_text:
        c_label = coupon_text or f"Apply ₹{coupon_disc:,} coupon"
        c_tag = f'<span class="coupon-discount-tag">(-₹{coupon_disc:,})</span>' if coupon_disc else ""
        coupon_claim_banner = f'''
          <div class="coupon-claim-banner clickable-coupon-pill" data-aff="{aff_coupon_url}" data-promo="{html_lib.escape(str(promo_code or ''))}" title="Click to copy promo code and open Amazon deal">
            <span class="coupon-tick-icon">☑️</span>
            <span class="coupon-claim-text">Tick <b>"{html_lib.escape(str(c_label))}"</b> on Amazon {c_tag}</span>
          </div>'''

    # Historical context line (only shown when meaningful historical reference exists)
    low_ref = min(eff_price, int(d.get("historical_min") or eff_price))
    high_ref = int(mrp if mrp > eff_price else (d.get("historical_max") or 0))
    high_label = "MRP" if mrp > eff_price else "High"
    has_history = int(d.get("tracked_days") or 0) >= 2
    price_range_html = ""
    if has_history and high_ref > eff_price and high_ref > low_ref:
        spread = max(1, high_ref - low_ref)
        pos_pct = min(92, max(4, round(((eff_price - low_ref) / spread) * 100)))
        price_range_html = f'''
          <div class="buyhatke-range-box" title="Current Price vs Tracked Low &amp; MRP">
            <div class="range-labels-row">
              <span class="range-lbl range-low">Low: ₹{low_ref:,}</span>
              <span class="range-lbl range-now">Now: ₹{eff_price:,} ✓</span>
              <span class="range-lbl range-high">{high_label}: ₹{high_ref:,}</span>
            </div>
            <div class="range-track">
              <div class="range-marker" style="left: {pos_pct}%;">●</div>
            </div>
          </div>'''
    elif has_history:
        price_range_html = f'''
          <div class="historical-context-pill" style="font-size:0.78rem; color:var(--text-secondary); margin:6px 0;">
            📉 Tracked Low: <b>₹{low_ref:,}</b> · AI Score: <b>{real_deal_score}/100</b>
          </div>'''

    loot_class = "is-loot" if is_loot else ""
    facts_markup = facts_html(d)
    no_facts_class = " is-no-facts" if (not price_fresh and not facts_markup and not coupon_claim_banner) else ""
    stale_cta = stale_cta_html(aff_price_url, cuelinks_attr)
    if price_fresh:
        price_block_html = f'''<div class="bb-fresh-only">
          <div class="price-waterfall-box">
            <a href="{aff_price_url}" target="_blank" rel="{link_rel}"{cuelinks_attr} class="price-main-row-link" title="Grab at this price" style="text-decoration:none; color:inherit; display:flex; align-items:baseline; gap:8px;">
              <span class="effective-price">₹{eff_price:,}</span>
              {mrp_html}
              {disc_html}
            </a>
            {savings_html}
          </div>
          {price_asof_html(d)}
          {price_range_html}
          </div>
          <div class="bb-stale-only" hidden>{facts_markup or stale_cta}</div>
          {coupon_claim_banner}'''
    else:
        price_block_html = f'''{facts_markup}
          {coupon_claim_banner}'''
    img_fallback = f"if(this.naturalWidth<=1||this.naturalHeight<=1){{this.onload=null;this.src='{svg_placeholder}';}}"
    loading_attr = 'fetchpriority="high" decoding="async"' if card_index < 3 else 'loading="lazy" decoding="async"'
    img_tag = f'<img src="{image_url}" alt="{title}" class="card-img" data-asin="{asin}" {loading_attr} width="220" height="220" onload="{img_fallback}" onerror="this.onerror=null;this.src=\'{svg_placeholder}\';">'

    return f'''      <article class="deal-card {loot_class}{no_facts_class}" data-asin="{asin}" id="deal-{reels_num}" data-reels-num="{reels_num}"{price_scope}>
        <div class="card-top">
          <div class="card-badges">
            {primary_badge}
          </div>
          <div class="card-top-actions">
            <button type="button" class="btn-watchlist" data-asin="{asin}" title="Save to Watchlist">
              🤍
            </button>
          </div>
        </div>

        <div class="card-media">
          <div class="card-image-wrap">
            <a href="{aff_img_url}" target="_blank" rel="{link_rel}"{cuelinks_attr} class="card-img-anchor" title="View Deal">
              {img_tag}
            </a>
          </div>
          <div class="card-meta-bar">
            <span class="brand-chip">{brand_chip}</span>{rating_html}
          </div>
        </div>

        <div class="card-content">
          <a href="{aff_title_url}" target="_blank" rel="{link_rel}"{cuelinks_attr} class="card-title" title="{title}">
            {title}
          </a>

          {price_block_html}
        </div>

        <div class="card-footer">
          <a href="{aff_btn_url}" target="_blank" rel="{link_rel}"{cuelinks_attr} class="btn-buy-deal">
            <span>{'🛒 Grab Daily Steal on Amazon ↗' if d.get('is_cookie_magnet') else f'🛒 {CARD_CTA_TEXT} ↗'}</span>
          </a>
          <button type="button" class="btn-price-alert" data-asin="{asin}" data-title="{title}" data-price="{eff_price if price_fresh else 0}" title="Set Target Price Drop Alert">
            <span>🔔 Set Price Alert</span>
          </button>
          <a href="{deal_page_url}" class="btn-chart-deal" data-asin="{asin}" title="View Price History &amp; Keepa Chart">
            <span>📈 Chart</span>
          </a>
        </div>
      </article>'''


def build_structured_data(page_cfg: dict, page_deals: list) -> str:
    """Generate rich Google Schema JSON-LD for WebSite, Organization, BreadcrumbList, and ItemList."""
    canonical = page_cfg["canonical"]
    is_home = page_cfg["filename"] == "index.html"

    graph = [
        {
            "@type": "WebSite",
            "@id": "https://bharatbazaro.com/#website",
            "url": "https://bharatbazaro.com/",
            "name": "BharatBazaro",
            "description": "Live Amazon India Loot Deals, Price Drop Radar & Hidden Coupon Finder",
            "potentialAction": {
                "@type": "SearchAction",
                "target": "https://bharatbazaro.com/?q={search_term_string}",
                "query-input": "required name=search_term_string"
            }
        },
        {
            "@type": "Organization",
            "@id": "https://bharatbazaro.com/#organization",
            "name": "BharatBazaro",
            "url": "https://bharatbazaro.com/",
            "email": "prasadpc2512@gmail.com",
            "areaServed": "IN",
            "founder": {
                "@type": "Person",
                "name": "Prasad D.",
                "jobTitle": "Founder & Lead Deal Editor"
            },
            "logo": {
                "@type": "ImageObject",
                "url": "https://bharatbazaro.com/icon-512.png",
                "width": 512,
                "height": 512
            },
            "sameAs": [
                "https://t.me/Flash_Deals_Flipkart_Amazon",
                "https://x.com/PrasadDammai",
                "https://www.reddit.com/r/Indiashopping/"
            ]
        }
    ]

    if not is_home and page_cfg.get("breadcrumb_name"):
        graph.append({
            "@type": "BreadcrumbList",
            "@id": f"{canonical}#breadcrumb",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": 1,
                    "name": "Home",
                    "item": "https://bharatbazaro.com/"
                },
                {
                    "@type": "ListItem",
                    "position": 2,
                    "name": page_cfg["breadcrumb_name"],
                    "item": canonical
                }
            ]
        })

    # Use Google's Summary-Page ItemList pattern (ListItem with canonical /deal/{asin}.html URL)
    # so category hubs feed Googlebot directly to product pages without triggering Product-snippet
    # "Missing field 'aggregateRating'" warnings on listing hubs.
    items = []
    for d in page_deals[:30]:
        eff_price = d.get("effective_price") or d.get("list_price") or 0
        asin = str(d.get("asin") or "").strip().upper()
        if eff_price <= 0 or not _is_valid_amazon_asin(asin):
            continue
        title = _ssg_clean_title(d.get("title") or "Amazon Deal")
        if _ssg_is_placeholder_title(title):
            continue
        items.append({
            "@type": "ListItem",
            "position": len(items) + 1,
            "name": title,
            "url": f"https://bharatbazaro.com/deal/{asin}.html",
        })

    if items:
        graph.append({
            "@type": "ItemList",
            "@id": f"{canonical}#itemlist",
            "name": page_cfg["title"],
            "numberOfItems": len(items),
            "itemListElement": items
        })

    data = {
        "@context": "https://schema.org",
        "@graph": graph
    }
    return f'<script type="application/ld+json">\n{json.dumps(data, indent=2, ensure_ascii=False)}\n  </script>'


def _disc(d: Dict[str, Any]) -> float:
    try:
        return float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)
    except (TypeError, ValueError):
        return 0.0


def _savings(d: Dict[str, Any]) -> float:
    try:
        return float(d.get("savings_inr") or 0)
    except (TypeError, ValueError):
        return 0.0


def is_high_commission_impulse(d: Dict[str, Any]) -> int:
    """Prioritize high-commission (5%-9%) impulse categories on homepage:
    Home & Kitchen, Small Appliances (geysers, kettles, air fryers, mixers),
    Personal Care / Beauty, and Daily Essentials / Grocery."""
    cat = str(d.get("category") or "").lower()
    t = str(d.get("title") or "").lower()
    if any(c in cat for c in ("home", "kitchen", "beauty", "personal care", "grocery", "daily essential")):
        return 1
    if any(w in t for w in (
        "geyser", "kettle", "air fryer", "mixer", "grinder", "cooker", "pan", "blender",
        "iron", "toaster", "purifier", "skincare", "shampoo", "serum", "sunscreen",
        "facewash", "moisturizer", "cream", "detergent", "dry fruit", "chocolate", "dove",
        "nivea", "colgate", "surf excel", "ariel", "vim", "comfort", "harpic", "lizol"
    )):
        return 1
    return 0


def visitor_rank(d: Dict[str, Any]) -> tuple:
    """Higher tuple sorts first. High-velocity impulse & sweet-spot anchor steals outrank heavy appliances & weak discounts."""
    disc = _disc(d)
    price = float(d.get("effective_price") or d.get("list_price") or 0)
    loot = 1 if d.get("is_loot") else 0
    coupon = 1 if ((d.get("coupon_discount") or 0) > 0 or d.get("coupon_text")) else 0
    impulse_boost = is_high_commission_impulse(d)
    # Anything under 25% off is a normal price unless explicitly flagged as loot
    not_weak = 0 if (disc < 25 and not loot) else 1
    # Sweet-spot impulse & mid-ticket anchor (₹99-₹9,999) outranks heavy >₹15k appliances
    sweet_spot = 1 if (49 <= price <= 9999) else 0
    # Placeholder titles ("Amazon Deal B0XXXXXXXX") are never rendered as cards, so rank them last;
    # otherwise they use up the 30/12 page slots and leave real products off the page.
    real_title = 0 if _ssg_is_placeholder_title(str(d.get("title") or "")) else 1
    return (
        real_title,
        1 if price_is_fresh(d) else 0,
        not_weak,
        sweet_spot,
        impulse_boost,
        float(d.get("epc_score") or d.get("trending_score") or d.get("score") or 0),
        loot,
        coupon,
        disc,
    )


_PHONE_ACC_ALLOW = re.compile(
    r"\b(case|cover|back\s*cover|tempered|glass|screen\s*protector|charger|adapter|cable|cord|power\s*bank|holder|mount|stand|dock|earphone|headphone|buds|airpods)\b",
    re.I,
)
_SMARTPHONE_BLOCK = re.compile(
    r"\b(smartphone|5g\s*phone|mobile\s*phone|iphone\s*(1[1-9]|[6789]|se|pro|max|plus|air)|galaxy\s*(s[1-9]|z|a[0-9]|m[0-9]|f[0-9]|ultra|fe)|redmi\s*note|realme|poco|iqoo|oneplus\s*(1[0-9]|[6-9]|nord|ce)|pixel\s*[0-9]|vivo\s*[vtyx]|oppo\s*(reno|f|a))\b",
    re.I,
)
_LAPTOP_BLOCK = re.compile(
    r"\b(laptop|macbook|notebook|chromebook|thinkpad|ideapad|vivobook|zenbook|pavilion|inspiron|omen|tuf\s*gaming|legion)\b",
    re.I,
)

def is_low_roi_or_zero_commission(d: Dict[str, Any]) -> bool:
    """Filter out 0% commission smartphones and capped laptops > ₹35,000 so homepage prioritizes 5%-9% categories."""
    title = str(d.get("title") or "")
    cat = str(d.get("category") or "").lower()
    price = d.get("effective_price") or d.get("list_price") or 0

    # Laptops > 35,000 (0.2%-1% commission cap, terrible ROI)
    if price > 35000 and ("laptop" in cat or "computing" in cat or _LAPTOP_BLOCK.search(title)):
        return True

    # 0% commission smartphones
    if not _PHONE_ACC_ALLOW.search(title):
        if cat in ("mobile", "mobiles", "smartphone", "smartphones") or "mobiles & accessories" in cat:
            return True
        if _SMARTPHONE_BLOCK.search(title):
            return True

    # Quarantine static fallback/seed items where hotness == 180 and low_price == current_price unless verified < 12h
    hotness = d.get("hotness") or d.get("score")
    hist_min = d.get("historical_min")
    if hotness == 180 and hist_min and price == hist_min:
        verified_epoch = d.get("last_verified_at_epoch") or d.get("updated_at") or 0
        if (time.time() - verified_epoch) > (12 * 3600):
            return True

    return False


def filter_deals_for_page(page_cfg: dict, all_deals: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter deals matching category, price threshold, or filter, backfilling so pages are never thin."""
    slug = page_cfg.get("category_slug")
    filt = page_cfg.get("initial_filter")
    max_price = page_cfg.get("initial_max_price")

    if filt == "loot":
        loots = [d for d in all_deals if d.get("is_loot") and not is_low_roi_or_zero_commission(d)]
        steep = [d for d in all_deals if not d.get("is_loot") and not is_low_roi_or_zero_commission(d) and (d.get("effective_discount_pct") or d.get("discount_pct") or 0) >= 50]
        combined = loots + [d for d in steep if d not in loots]
        if len(combined) < 15:
            combined += [d for d in all_deals if d not in combined and not is_low_roi_or_zero_commission(d)]
        def _loot_key(d):
            eff_p = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
            raw_m = int(round(float(d.get("mrp") or d.get("original_price") or 0)))
            raw_d = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
            has_real_mrp = not _ssg_is_synthetic_mrp(eff_p, raw_m, raw_d, d.get("mrp_verified"))
            return (1 if has_real_mrp else 0, 1 if d.get("is_loot") else 0, raw_d if has_real_mrp else 0, visitor_rank(d))
        combined.sort(key=_loot_key, reverse=True)
        return combined[:30]

    if filt == "coupons":
        coupons = [
            d for d in all_deals
            if not is_low_roi_or_zero_commission(d)
            and ((d.get("coupon_discount") and d.get("coupon_discount") > 0)
            or d.get("coupon_text")
            or d.get("promo_code")
            or d.get("bank_offer"))
        ]
        if len(coupons) < 10:
            extra = [d for d in all_deals if d not in coupons and not is_low_roi_or_zero_commission(d) and (d.get("effective_discount_pct") or d.get("discount_pct") or 0) >= 40]
            coupons += extra
        if len(coupons) < 10:
            coupons += [d for d in all_deals if d not in coupons and not is_low_roi_or_zero_commission(d)]
        return coupons[:30]

    if max_price is not None:
        matched = [
            d for d in all_deals
            if not is_low_roi_or_zero_commission(d)
            and 0 < (d.get("effective_price") or d.get("list_price") or 0) <= max_price
        ]
        matched.sort(key=lambda x: (x.get("effective_price") or x.get("list_price") or 999999))
        return matched[:30]

    if not slug or slug == "all":
        filtered = [d for d in all_deals if not is_low_roi_or_zero_commission(d)] or list(all_deals)
        # Round-robin across categories so index.html showcases diverse deals instead of mirroring home.html
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for d in sorted(filtered, key=visitor_rank, reverse=True):
            c = str(d.get("category") or "Other").strip()
            buckets.setdefault(c, []).append(d)
        cat_order = [
            c for c in ("Electronics & Audio", "Fashion & Footwear", "Personal Care & Grocery", "Laptops & Computing", "Audio & Headphones", "Mobiles & Accessories", "Home & Kitchen")
            if c in buckets
        ] + [c for c in sorted(buckets) if c not in ("Electronics & Audio", "Fashion & Footwear", "Personal Care & Grocery", "Laptops & Computing", "Audio & Headphones", "Mobiles & Accessories", "Home & Kitchen")]
        mixed: List[Dict[str, Any]] = []
        round_idx = 0
        while len(mixed) < 30:
            added = False
            for c in cat_order:
                if round_idx < len(buckets[c]):
                    mixed.append(buckets[c][round_idx])
                    added = True
                    if len(mixed) >= 30:
                        break
            if not added:
                break
            round_idx += 1
        return mixed

    matched = []
    for d in all_deals:
        cat = (d.get("category") or "").lower()
        t = (d.get("title") or "").lower()
        if slug == "electronics":
            if (any(c in cat for c in ("electronic", "audio", "laptop", "computing")) or any(w in t for w in ("headphone", "earphone", "audio", "speaker", "soundbar", "laptop", "monitor", "keyboard", "mouse", "ssd", "smartwatch"))) and not is_low_roi_or_zero_commission(d):
                matched.append(d)
        elif slug == "home":
            if "home" in cat or "kitchen" in cat or any(w in t for w in ("cooker", "fryer", "air fryer", "pan", "bottle", "purifier", "mixer", "grinder", "kitchen", "kettle", "bedsheet", "curtain", "appliance", "blender", "iron", "toaster")):
                matched.append(d)
        elif slug == "fashion":
            if "fashion" in cat or "footwear" in cat or any(w in t for w in ("shirt", "shoe", "shoes", "sneaker", "jeans", "saree", "kurta", "jacket", "sandals", "wallet", "backpack", "watch", "watches")):
                matched.append(d)
        elif slug == "grocery":
            if any(c in cat for c in ("grocery", "personal care", "beauty")) or any(w in t for w in ("shampoo", "cream", "serum", "perfume", "soap", "tea", "coffee", "biscuit", "almond", "oil", "chocolate", "snack", "diaper", "sunscreen", "lotion", "moisturizer")):
                matched.append(d)
        elif slug == "beauty":
            if any(c in cat for c in ("beauty", "personal care", "grooming", "skincare", "haircare")) or any(w in t for w in ("body wash", "shampoo", "cream", "serum", "lotion", "moisturizer", "sunscreen", "cleanser", "facewash", "face wash", "perfume", "deodorant", "soap", "toothpaste", "colgate", "dove", "nivea", "cetaphil", "minimalist", "derma co", "cerave", "l'oreal", "garnier", "neutrogena", "pears", "plum", "lakme", "maybelline", "tresemme", "listerine", "dettol", "savlon", "gillette", "trimmer", "grooming")):
                matched.append(d)

    # Backfill with top featured deals if category has fewer than 6 deals so Googlebot gets full indexable content
    if len(matched) < 6:
        backfill = [d for d in all_deals if d not in matched]
        matched += backfill

    matched.sort(key=visitor_rank, reverse=True)
    return matched[:30]


def analytics_tags() -> str:
    """Emit Search Console + Google Ads / GA4 + Clarity only when real IDs are configured. Never ship placeholder IDs."""
    verify = os.getenv("GOOGLE_SITE_VERIFICATION", "").strip()
    ga = os.getenv("GA_MEASUREMENT_ID", "").strip()
    aw_id = os.getenv("GOOGLE_ADS_TAG_ID", "AW-953303116").strip()
    clarity = os.getenv("CLARITY_PROJECT_ID", "").strip()
    parts = ['<!-- BB-ANALYTICS-START -->']
    if verify and re.fullmatch(r"[A-Za-z0-9_-]{8,128}", verify) and "search-console-verify" not in verify:
        parts.append(f'<meta name="google-site-verification" content="{html_lib.escape(verify)}" />')
    has_ga = bool(re.fullmatch(r"G-[A-Z0-9]{4,16}", ga) and ga != "G-BHARATBAZARO")
    has_aw = bool(re.fullmatch(r"AW-[0-9]{6,14}", aw_id))
    # Google Ads goal "Outbound click": counts clicks to Amazon. It only sends a signal; the link stays as it is.
    label = os.getenv("GOOGLE_ADS_CLICK_LABEL", "supUCMyz-9gdEMyAycYD").strip()
    ads_conversion = (
        f"    if (/(^|\\.)amazon\\./.test(a.hostname)) gtag('event', 'conversion', {{ 'send_to': '{aw_id}/{label}' }});\n"
        if has_aw and re.fullmatch(r"[A-Za-z0-9_-]{10,40}", label)
        else ""
    )
    if has_ga:
        parts.append(
            f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script>\n'
            "<script>\n"
            "window.dataLayer = window.dataLayer || [];\n"
            "function gtag(){dataLayer.push(arguments);}\n"
            "gtag('js', new Date());\n"
            f"gtag('config', '{ga}', {{ 'anonymize_ip': true }});\n"
            + (f"gtag('config', '{aw_id}');\n" if has_aw else "")
            + "document.addEventListener('click', function(e) {\n"
            "  var a = e.target.closest('a[href*=\"amazon.\"],a[href*=\"linksredirect.com\"],a[href*=\"clnk.in\"],a[href*=\"flipkart.\"],a[href*=\"myntra.\"],a[href*=\"ajio.\"],a[href*=\"croma.\"],a[href*=\"nykaa.\"],a[href*=\"tatacliq.\"],a[href*=\"plumgoodness.\"],a[href*=\"oppo.\"],a[href*=\"realme.\"]');\n"
            "  if (a && typeof gtag === 'function') {\n"
            "    gtag('event', 'affiliate_click', { 'event_category': 'outbound', 'event_label': a.href });\n"
            f"{ads_conversion}"
            "  }\n"
            "});\n"
            "</script>"
        )
    elif has_aw:
        parts.append(
            f'<script async src="https://www.googletagmanager.com/gtag/js?id={aw_id}"></script>\n'
            "<script>\n"
            "window.dataLayer = window.dataLayer || [];\n"
            "function gtag(){dataLayer.push(arguments);}\n"
            "gtag('js', new Date());\n"
            f"gtag('config', '{aw_id}');\n"
            "document.addEventListener('click', function(e) {\n"
            "  var a = e.target.closest('a[href*=\"amazon.\"],a[href*=\"linksredirect.com\"],a[href*=\"clnk.in\"],a[href*=\"flipkart.\"],a[href*=\"myntra.\"],a[href*=\"ajio.\"],a[href*=\"croma.\"],a[href*=\"nykaa.\"],a[href*=\"tatacliq.\"],a[href*=\"plumgoodness.\"],a[href*=\"oppo.\"],a[href*=\"realme.\"]');\n"
            "  if (a && typeof gtag === 'function') {\n"
            "    gtag('event', 'affiliate_click', { 'event_category': 'outbound', 'event_label': a.href });\n"
            f"{ads_conversion}"
            "  }\n"
            "});\n"
            "</script>"
        )
    if re.fullmatch(r"[a-z0-9]{6,20}", clarity):
        parts.append(
            '<script type="text/javascript">'
            '(function(c,l,a,r,i,t,y){'
            'c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};'
            't=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;'
            'y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y);'
            f'}})(window, document, "clarity", "script", "{clarity}");'
            '</script>'
        )
    parts.append("<!-- BB-ANALYTICS-END -->")
    return "\n".join(parts)


def cuelinks_tags() -> str:
    """Emit global Cuelinks loader across all pages. Keeps Amazon direct; monetizes non-Amazon stores."""
    pub_id = re.sub(r"[^A-Za-z0-9_-]", "", (os.getenv("CUELINKS_PUB_ID", "") or "343988").strip())
    channel_id = re.sub(r"[^A-Za-z0-9_-]", "", (os.getenv("CUELINKS_CHANNEL_ID", "") or "343988").strip())
    return (
        "<!-- BB-CUELINKS-START -->\n"
        f'<script>window.BB_CUELINKS_CHANNEL_ID = "{channel_id}"; window.BB_CUELINKS_CID = "{pub_id}";</script>\n'
        '<script defer src="/cuelinks_loader.js"></script>\n'
        "<!-- BB-CUELINKS-END -->"
    )


def load_cuelinks_campaigns(root_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Safely load synced Cuelinks partner store campaigns from data/cuelinks_campaigns.json."""
    base = root_dir or Path(__file__).resolve().parent.parent
    cfg_path = base / "data" / "cuelinks_campaigns.json"
    if not cfg_path.exists():
        return []
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def render_partner_stores_strip_html(
    campaigns: List[Dict[str, Any]],
    page_category: Optional[str] = None,
    max_items: int = 12,
) -> str:
    """Render a clean 'Top Verified Partner Stores' affiliate strip from Cuelinks campaigns."""
    if not campaigns:
        return ""

    target_cat = (page_category or "").strip().lower()
    ordered = list(campaigns)
    if target_cat and target_cat != "all":
        ordered.sort(
            key=lambda c: (
                1 if str(c.get("category") or "").lower() == target_cat else 0,
                float(c.get("epc_7d") or 0),
                float(c.get("payout_num") or 0),
            ),
            reverse=True,
        )

    cards = []
    for c in ordered[:max_items]:
        url = str(c.get("tracking_url") or "").strip()
        if not url.startswith("https://"):
            continue
        name = html_lib.escape(str(c.get("name") or c.get("merchant") or "Partner Store"))
        cat_label = html_lib.escape(str(c.get("category") or "deals").title())
        payout_raw = str(c.get("payout") or "").strip()
        if not payout_raw:
            payout_label = "Partner Deal"
        elif any(tok in payout_raw for tok in ("%", "₹", "$")) or not re.search(r"\d", payout_raw):
            payout_label = payout_raw
        else:
            payout_label = f"Up to {payout_raw}% / Sale"
        payout_badge = html_lib.escape(payout_label)
        meta_parts = [cat_label]
        if c.get("cookie_duration"):
            meta_parts.append(f"Cookie: {html_lib.escape(str(c['cookie_duration']))}")
        if c.get("deeplink_allowed") is False:
            meta_parts.append("Homepage only")
        if c.get("social_allowed") is False:
            meta_parts.append("Web only")
        val_rate = c.get("validation_rate")
        if isinstance(val_rate, (int, float)) and val_rate < 60:
            meta_parts.append(f"Val: {val_rate:.0f}%")
        meta_line = " • ".join(meta_parts)
        cards.append(
            f'<a href="{html_lib.escape(url)}" target="_blank" rel="sponsored nofollow noopener" '
            'data-bb-cuelinks="1" '
            'style="display:flex;flex-direction:column;gap:4px;padding:12px 14px;border-radius:10px;'
            'border:1px solid rgba(148,163,184,0.28);background:rgba(15,23,42,0.55);color:#f8fafc;'
            'text-decoration:none;min-width:168px;flex:1 1 168px;">'
            f'<span style="font-weight:700;font-size:14px;">{name}</span>'
            f'<span style="font-size:12px;color:#34d399;font-weight:600;">{payout_badge}</span>'
            f'<span style="font-size:11px;color:#cbd5e1;">{meta_line}</span>'
            '</a>'
        )

    if not cards:
        return ""

    return (
        '<section class="bb-partner-stores" id="bbPartnerStores" '
        'style="margin:24px auto;max-width:1280px;padding:16px 20px;border-radius:14px;'
        'border:1px solid rgba(52,211,153,0.28);background:rgba(15,23,42,0.4);">\n'
        '  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;margin-bottom:12px;">\n'
        '    <h2 style="margin:0;font-size:16px;font-weight:700;color:#f8fafc;">🛍️ More Verified Partner Stores (via Cuelinks)</h2>\n'
        '    <span style="font-size:11px;color:#cbd5e1;">Affiliate disclosure: we may earn a commission at no extra cost to you.</span>\n'
        '  </div>\n'
        f'  <div style="display:flex;flex-wrap:wrap;gap:10px;">{"".join(cards)}</div>\n'
        '</section>'
    )


def build_head_html(page_cfg: dict, page_deals: list) -> str:
    """Build a clean, standard, Google + AI-agent compliant head block for any page."""
    ld_json = build_structured_data(page_cfg, page_deals)
    title_esc = html_lib.escape(str(page_cfg["title"]))
    desc_esc = html_lib.escape(str(page_cfg["meta_description"]))
    canon = html_lib.escape(str(page_cfg["canonical"]), quote=True)
    return f'''<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="max-image-preview:large, max-snippet:-1, max-video-preview:-1">
  <meta name="geo.region" content="IN">
  <meta name="geo.country" content="IN">
  {analytics_tags()}
  <title>{title_esc}</title>
  <meta name="description" content="{desc_esc}">
  <meta name="keywords" content="{html_lib.escape(page_cfg.get('meta_keywords') or 'india deals today, amazon india deals, daily offers and coupons india, festival sale deals 2027, bharatbazaro')}">
  <link rel="canonical" href="{canon}">
  <link rel="alternate" hreflang="en-IN" href="{canon}">
  <link rel="alternate" hreflang="x-default" href="{canon}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals Feed" href="https://bharatbazaro.com/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="https://bharatbazaro.com/llms.txt">
  <link rel="alternate" type="application/json" title="BharatBazaro Agent Deals Feed" href="https://bharatbazaro.com/data/agent_deals.json">

  <!-- OpenGraph / Social Sharing -->
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_IN">
  <meta property="og:url" content="{canon}">
  <meta property="og:title" content="{title_esc}">
  <meta property="og:description" content="{desc_esc}">
  <meta property="og:image" content="https://bharatbazaro.com/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title_esc}">
  <meta name="twitter:description" content="{desc_esc}">
  <meta name="twitter:image" content="https://bharatbazaro.com/og-banner.png">

  <!-- Favicons, Touch Icons & PWA Manifest -->
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
  <link rel="icon" type="image/png" sizes="512x512" href="/icon-512.png">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <link rel="manifest" href="/manifest.json">
  <meta name="theme-color" content="#0b1120">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">

  <!-- Schema.org Structured Data -->
  {ld_json}

  <!-- Fonts & Stylesheet -->
  <link rel="preload" as="image" type="image/webp" fetchpriority="high" href="/src/assets/images/hero_deals_showcase_1796750471190.webp">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,640&family=Outfit:wght@360;460;560&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,640&family=Outfit:wght@360;460;560&display=swap" rel="stylesheet"></noscript>
  <link rel="stylesheet" href="/style.css">
  {speculation_rules_tag()}
<script src="/bb-fix.js"></script>{PRICE_GUARD_SNIPPET}</head>'''


def render_top5_quick_compare_table(deals: List[Dict[str, Any]]) -> str:
    """Pre-render Google Featured-Snippet & AI-Agent-ready Top 5 Quick-Compare HTML table."""
    top5 = [
        d for d in deals
        if (d.get("effective_price") or d.get("list_price") or 0) > 0
        and not _ssg_is_placeholder_title(d.get("title") or "")
        and price_is_fresh(d)
    ][:5]
    if not top5:
        return ""

    oldest_ep = min(price_epoch(d) for d in top5)
    now_ist = price_asof_label(oldest_ep)
    rows = []
    for rank, d in enumerate(top5, 1):
        asin = d.get("asin")
        clean_t = _ssg_clean_title(d.get("title") or "Amazon Deal")
        title = html_lib.escape(clean_t[:88])
        brand = html_lib.escape(str(d.get("brand") or d.get("category") or "Amazon India"))
        eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        icici_net = max(1, int(round(eff_price * 0.95)))
        raw_mrp = int(round(float(d.get("mrp") or 0)))
        raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        has_verified_disc = not _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, d.get("mrp_verified"))
        savings = max(0, raw_mrp - eff_price) if has_verified_disc else 0
        tracked_days = int(d.get("tracked_days") or 0)
        raw_hist_avg = float(d.get("historical_avg") or 0)
        hist_avg = int(round(raw_hist_avg)) if (tracked_days >= 2 and raw_hist_avg > 0) else 0
        hist_min = int(round(float(d.get("historical_min") or eff_price)))

        if has_verified_disc and raw_disc > 0:
            disc_cell = f"{raw_disc}% OFF (Save ₹{savings:,})"
        else:
            disc_cell = "No discount shown"

        if tracked_days >= 14 and eff_price <= hist_min * 1.02 and (has_verified_disc and raw_disc >= 30):
            verdict_html = '<span style="color:#10b981; font-weight:700;">🔥 Tracked Low</span>'
        elif hist_avg > eff_price * 1.08:
            below_pct = int(round(((hist_avg - eff_price) / hist_avg) * 100))
            verdict_html = f'<span style="color:#38bdf8; font-weight:700;">✅ {below_pct}% below avg</span>'
        else:
            verdict_html = '<span style="color:#10b981; font-weight:700;">✓ Price checked</span>'

        _t5_tag = _primary_tag(asin)
        from dealbot.amazon_link_guard import resolve_deal_affiliate_url
        # Broken/unverified ASINs fall back to a tagged search instead of a dead /dp/ page
        aff_url = html_lib.escape(resolve_deal_affiliate_url(d, subtag="bb-top5", tag=_t5_tag), quote=True)
        deal_url = f"/deal/{asin}.html"
        avg_note = f"{tracked_days}D Avg: ₹{hist_avg:,}" if hist_avg > 0 else "Tracked Price"

        rows.append(f"""          <tr style="border-bottom: 1px solid var(--border-card);">
            <td style="padding: 10px; text-align:center; font-weight:800; color:#10b981;">#{rank}</td>
            <td style="padding: 10px;">
              <a href="{deal_url}" style="font-weight:600; color:var(--text-main); text-decoration:none; display:block;">{title}</a>
              <span style="font-size:0.75rem; color:var(--text-muted);">{brand} · {avg_note}</span>
            </td>
            <td style="padding: 10px; font-weight:800; color:#10b981; white-space:nowrap;">₹{eff_price:,}</td>
            <td style="padding: 10px; font-weight:700; color:#f97316; white-space:nowrap;">{disc_cell}</td>
            <td style="padding: 10px; font-weight:700; color:#38bdf8; white-space:nowrap;">₹{icici_net:,} net</td>
            <td style="padding: 10px; white-space:nowrap;">{verdict_html}</td>
            <td style="padding: 10px; text-align:center; white-space:nowrap;">
              <a href="{aff_url}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary" style="padding:6px 12px; font-size:0.8rem; border-radius:14px; text-decoration:none; display:inline-block; font-weight:700;">Grab Deal ↗</a>
            </td>
          </tr>""")

    rows_html = "\n".join(rows)
    return f"""    <!-- Google Featured Snippet & AI-Agent Quick-Compare Table -->
    <section class="quick-compare-section bb-fresh-only" id="top5CompareSection" data-price-ts="{oldest_ep}" style="margin-top: 36px; margin-bottom: 24px;">
      <div class="section-header" style="margin-bottom: 16px;">
        <h2 style="font-size: 1.35rem; font-weight: 800; display: flex; align-items: center; gap: 8px;">
          <span>📊 Quick Compare: Amazon Prices We Checked Today</span>
        </h2>
        <p style="color: var(--text-secondary); font-size: 0.88rem; margin-top: 4px;">
          Prices as of {now_ist} (oldest in this table) · {PRICE_NOTE} Includes tracked price history check &amp; Amazon Pay ICICI 5% cashback net price.
        </p>
      </div>
      <div class="table-responsive" style="overflow-x: auto; background: var(--bg-card); border: 1px solid var(--border-card); border-radius: var(--radius-md); padding: 12px;">
        <table class="quick-compare-table" style="width: 100%; border-collapse: collapse; text-align: left; font-size: 0.9rem;">
          <thead>
            <tr style="border-bottom: 2px solid var(--border-card); color: var(--text-muted); font-size: 0.76rem; text-transform: uppercase;">
              <th style="padding: 10px; text-align: center;">Rank</th>
              <th style="padding: 10px;">Product &amp; Tracked Avg</th>
              <th style="padding: 10px;">Today's Price</th>
              <th style="padding: 10px;">Discount on Amazon</th>
              <th style="padding: 10px;">ICICI 5% Net</th>
              <th style="padding: 10px;">Buy Verdict</th>
              <th style="padding: 10px; text-align: center;">Amazon Link</th>
            </tr>
          </thead>
          <tbody>
{rows_html}
          </tbody>
        </table>
      </div>
    </section>"""


def select_top3_picks(deals: List[Dict[str, Any]], active_category: Optional[str] = None) -> List[tuple]:
    """Select up to 3 distinct Top Must-Buy Picks scoped to active_category."""
    eligible = [
        d for d in deals
        if d.get("asin")
        and (d.get("effective_price") or d.get("list_price") or 0) > 0
        and not _ssg_is_placeholder_title(d.get("title") or "")
        and d.get("image_url")
        and "/images/P/" not in str(d.get("image_url"))
    ]
    if active_category and active_category != "all":
        cat_filtered = [
            d for d in eligible
            if str(d.get("category") or "").lower() == active_category.lower()
        ]
        if len(cat_filtered) >= 3:
            eligible = cat_filtered

    if len(eligible) < 3:
        return []

    shareable = [d for d in eligible if d.get("is_loot") or _disc(d) >= 35]
    pool = shareable or list(eligible)
    pick1 = sorted(pool, key=visitor_rank, reverse=True)[0]

    under_499 = [d for d in eligible if (d.get("effective_price") or 999999) <= 499 and d.get("asin") != pick1.get("asin")]
    if under_499:
        pick2 = sorted(under_499, key=lambda d: (d.get("effective_discount_pct") or 0, -(d.get("effective_price") or 0)), reverse=True)[0]
    else:
        rem = [d for d in eligible if d.get("asin") != pick1.get("asin")]
        pick2 = sorted(rem, key=visitor_rank, reverse=True)[0] if rem else eligible[0]

    picked_ids = {pick1.get("asin"), pick2.get("asin")}
    coupon_deals = [
        d for d in eligible
        if ((d.get("coupon_discount") or 0) > 0 or d.get("coupon_text"))
        and d.get("asin") not in picked_ids
    ]
    if coupon_deals:
        pick3 = coupon_deals[0]
        p3_ribbon = "🎟️ PICK 3 · COUPON"
    else:
        rem2 = [d for d in eligible if d.get("asin") not in picked_ids]
        pick3 = sorted(rem2, key=visitor_rank, reverse=True)[0] if rem2 else eligible[0]
        p3_ribbon = "PICK 3"

    return [
        ("PICK 1", pick1),
        ("PICK 2", pick2),
        (p3_ribbon, pick3),
    ]


def render_top3_spotlight_strip(deals: List[Dict[str, Any]], active_category: Optional[str] = None) -> str:
    """Render the "3 picks to check today" strip."""
    picks = select_top3_picks(deals, active_category=active_category)
    if not picks:
        return ""

    cards_html = []
    svg_placeholder = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg=="
    img_fallback = f"if(this.naturalWidth<=1||this.naturalHeight<=1){{this.onload=null;this.src='{svg_placeholder}';}}"

    for ribbon, d in picks:
        asin = html_lib.escape(str(d.get("asin") or ""))
        title = html_lib.escape(_ssg_clean_title(d.get("title") or "Amazon Deal"))
        eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        raw_mrp = int(round(float(d.get("mrp") or 0)))
        raw_disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        if _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, d.get("mrp_verified")):
            mrp = 0
            disc = 0
        else:
            mrp = raw_mrp
            disc = raw_disc if raw_disc > 0 else int(round(((mrp - eff_price) / mrp) * 100))

        raw_img = str(d.get("image_url") or "")
        img = svg_placeholder if (not raw_img or "/images/P/" in raw_img) else html_lib.escape(raw_img)
        try:
            from dealbot.affiliate_tags import get_affiliate_tag_for_asin
            _t3_tag = get_affiliate_tag_for_asin(asin)
        except Exception:
            _t3_tag = "dammaiprasad-21"
        from dealbot.amazon_link_guard import resolve_deal_affiliate_url
        # Broken/unverified ASINs fall back to a tagged search instead of a dead /dp/ page
        aff_url = html_lib.escape(resolve_deal_affiliate_url(d, subtag="bb-top3", tag=_t3_tag), quote=True)
        deal_url = f"/deal/{asin}.html"

        mrp_str = f'<span style="font-size:0.78rem; text-decoration:line-through; color:var(--text-muted);">₹{mrp:,}</span>' if (mrp > eff_price) else ""
        disc_str = f'<span style="font-size:0.75rem; font-weight:700; color:#ef4444; background:rgba(239,68,68,0.12); padding:2px 6px; border-radius:4px;">{disc}% OFF</span>' if (mrp > eff_price and disc > 0) else ""

        t3_fresh = price_is_fresh(d)
        if t3_fresh:
            t3_price_html = f'''<div class="bb-fresh-only" style="display:flex; align-items:baseline; gap:6px; flex-wrap:wrap;">
                <span style="font-size:1.1rem; font-weight:800; color:#10b981;">₹{eff_price:,}</span>
                {mrp_str}
                {disc_str}
              </div>
              {price_asof_html(d)}
              <div class="bb-stale-only" hidden>{stale_cta_html(aff_url)}</div>'''
        else:
            t3_price_html = stale_cta_html(aff_url)
        cards_html.append(f'''        <div class="spotlight-mini-card" data-asin="{asin}"{scope_attr(d) if t3_fresh else ""}>
          <div class="spotlight-ribbon">{ribbon}</div>
          <div style="display:flex; gap:12px; align-items:center; margin-bottom:10px;">
            <a href="{aff_url}" target="_blank" rel="sponsored nofollow noopener" style="flex-shrink:0; width:70px; height:70px; display:flex; align-items:center; justify-content:center; background:#ffffff; border-radius:8px; overflow:hidden; border:1px solid var(--border-card);">
              <img src="{img}" alt="{title}" data-asin="{asin}" width="60" height="60" style="max-height:60px; max-width:60px; object-fit:contain;" fetchpriority="high" decoding="async" onload="{img_fallback}" onerror="this.onerror=null;this.src=\'{svg_placeholder}\';">
            </a>
            <div style="flex:1; min-width:0;">
              <a href="{aff_url}" target="_blank" rel="sponsored nofollow noopener" style="font-size:0.86rem; font-weight:700; color:var(--text-main); text-decoration:none; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; line-height:1.3; margin-bottom:4px;">
                {title}
              </a>
              {t3_price_html}
            </div>
          </div>
          <div style="display:flex; gap:8px;">
            <a href="{aff_url}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary" style="flex:1; text-align:center; padding:7px 10px; font-size:0.82rem; font-weight:700; border-radius:var(--radius-full); text-decoration:none;">View Deal on Amazon ↗</a>
            <button type="button" class="btn-price-alert" data-asin="{asin}" data-title="{title}" data-price="{eff_price if t3_fresh else 0}" title="Set Target Price Drop Alert" style="padding:7px 10px; font-size:0.82rem; font-weight:600; border-radius:var(--radius-full); background:var(--bg-input); color:var(--text-main); border:1px solid var(--border-card); cursor:pointer;">🔔</button>
            <a href="{deal_url}" title="View Price History &amp; Keepa Chart" style="padding:7px 10px; font-size:0.82rem; font-weight:600; border-radius:var(--radius-full); background:var(--bg-input); color:var(--text-main); border:1px solid var(--border-card); text-decoration:none;">📈</a>
          </div>
        </div>''')

    cards_joined = "\n".join(cards_html)
    return f'''    <!-- 3 picks spotlight strip -->
    <section id="top3SpotlightStrip" class="top3-spotlight-strip" aria-label="3 picks to check today">
      <div class="spotlight-header">
        <h2 class="spotlight-title">
          <span>⚡ 3 PICKS TO CHECK TODAY</span>
        </h2>
        <span style="font-size:0.8rem; color:var(--text-secondary); font-weight:600;">See today's price on Amazon</span>
      </div>
      <div class="spotlight-cards-grid">
{cards_joined}
      </div>
    </section>'''


_VALID_ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")
_DUMMY_ASIN_RE = re.compile(r"^B0{6,}[0-9A-Z]*$")


def _is_valid_amazon_asin(asin: Any) -> bool:
    clean = str(asin or "").replace("amz-", "").replace("amazon:", "").strip().upper()
    if not _VALID_ASIN_RE.fullmatch(clean):
        return False
    if _DUMMY_ASIN_RE.fullmatch(clean):
        return False
    return True


def _category_to_hub_url(category: str) -> str:
    c = str(category or "").lower()
    if any(k in c for k in ("beauty", "groom", "skin", "cosmetic")):
        return "https://bharatbazaro.com/beauty.html"
    if any(k in c for k in ("grocery", "personal care", "fmcg", "pantry")):
        return "https://bharatbazaro.com/grocery.html"
    if any(k in c for k in ("fashion", "footwear", "apparel", "watch", "shoe", "clothing")):
        return "https://bharatbazaro.com/fashion.html"
    if any(k in c for k in ("home", "kitchen", "appliance", "furniture", "decor")):
        return "https://bharatbazaro.com/home.html"
    if any(k in c for k in ("electronic", "audio", "headphone", "laptop", "comput", "mobile", "tech")):
        return "https://bharatbazaro.com/electronics.html"
    return "https://bharatbazaro.com/deals.html"


def select_sitemap_top_deals(deals: List[Dict[str, Any]], limit: int = 60) -> List[Dict[str, Any]]:
    """Select the highest-value live, non-placeholder deals for sitemap.xml & homepage SEO link graph."""
    valid = []
    seen = set()
    for d in sorted(deals or [], key=visitor_rank, reverse=True):
        if not isinstance(d, dict):
            continue
        if d.get("is_expired") or d.get("status") == "expired":
            continue
        asin = str(d.get("asin") or d.get("id") or "").replace("amz-", "").replace("amazon:", "").strip().upper()
        if not _is_valid_amazon_asin(asin) or asin in seen:
            continue
        if _ssg_is_placeholder_title(d.get("title") or ""):
            continue
        eff_price = float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0)
        if eff_price <= 0:
            continue
        seen.add(asin)
        valid.append(d)
        if len(valid) >= limit:
            break
    return valid


def render_seo_crawl_hub_section(
    all_deals: List[Dict[str, Any]],
    active_brands: Optional[List[Dict[str, Any]]] = None,
    today_slug: str = "",
) -> str:
    """
    Render a clean, user-friendly directory section on index.html so every active brand hub,
    curated collection, buying guide, and Top 60 sitemap deal page has a direct static HTML link
    from the homepage (eliminating orphan pages & 'Discovered - currently not indexed').
    """
    top_deals = select_sitemap_top_deals(all_deals, limit=60)
    brand_chips = "\n".join(
        f'          <a href="{b["url"]}" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🏷️ {html_lib.escape(b["name"])} Deals ({b["count"]})</a>'
        for b in (active_brands or [])
    )
    deal_links = []
    for d in top_deals:
        asin = str(d.get("asin") or "").strip().upper()
        raw_t = _ssg_clean_title(d.get("title") or "")
        short_t = (raw_t[:58].rsplit(" ", 1)[0] + "…") if len(raw_t) > 60 else raw_t
        price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        disc_badge = f" · {disc}% off" if disc > 0 else ""
        deal_links.append(
            f'          <a href="/deal/{asin}.html" style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 12px;border-radius:8px;background:rgba(15,23,42,0.55);border:1px solid rgba(148,163,184,0.16);color:#cbd5e1;font-size:0.82rem;text-decoration:none;">'
            f'<span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{html_lib.escape(short_t)}</span>'
            f'<span style="color:#34d399;font-weight:700;white-space:nowrap;">Price history →</span>'
            f'</a>'
        )
    daily_chip = (
        f'          <a href="/deals/{today_slug}.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(14,165,233,0.14);border:1px solid rgba(56,189,248,0.35);color:#38bdf8;font-size:0.84rem;font-weight:700;text-decoration:none;">📅 Today\'s Digest ({today_slug})</a>'
        if today_slug
        else ""
    )
    festival_cards = ""
    try:
        from dealbot.festival_pages import FESTIVAL_HUBS, get_festival_hub_links
        fest_items = get_festival_hub_links(featured_only=True, limit=6)
        total_fest = len(FESTIVAL_HUBS)
        festival_cards = "\n".join(
            f'          <a href="{f["url"]}" style="display:flex;flex-direction:column;gap:4px;padding:12px 14px;border-radius:10px;background:linear-gradient(135deg,rgba(245,158,11,0.12),rgba(15,23,42,0.85));border:1px solid rgba(245,158,11,0.38);text-decoration:none;">'
            f'<span style="font-size:0.72rem;font-weight:800;color:#fbbf24;letter-spacing:0.03em;">{html_lib.escape(f["badge"])}</span>'
            f'<span style="font-size:0.92rem;font-weight:800;color:#f8fafc;">{html_lib.escape(f["short_label"])} →</span>'
            f'<span style="font-size:0.76rem;color:#94a3b8;">{html_lib.escape(f["expected_window"])}</span>'
            f'</a>'
            for f in fest_items
        )
    except Exception:
        total_fest = 0
        festival_cards = ""

    festival_block = (
        f'''      <div style="margin-bottom:18px;">
        <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;margin-bottom:10px;">
          <div style="font-size:0.88rem;font-weight:800;color:#fbbf24;">🎉 India Festival Sale Calendar 2027 — Live &amp; Next Upcoming Hubs</div>
          <a href="/sales/index.html" style="font-size:0.8rem;font-weight:700;color:#38bdf8;text-decoration:none;">View All {total_fest} Festival Hubs (Full 2027 Calendar) →</a>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px;">
{festival_cards}
        </div>
      </div>'''
        if festival_cards
        else ""
    )
    return f'''
    <section id="seoCrawlHub" class="seo-crawl-hub" style="margin: 36px 0 12px; padding: 24px; border-radius: 16px; background: rgba(15, 23, 42, 0.72); border: 1px solid rgba(148, 163, 184, 0.18);">
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:10px;margin-bottom:14px;">
        <h2 style="font-size:1.15rem;font-weight:800;color:#f8fafc;margin:0;">🧭 Browse Festival Sales, Brand Hubs &amp; Price History Directory</h2>
        <span style="font-size:0.8rem;color:#94a3b8;">Direct links to tracked Amazon India price charts</span>
      </div>
{festival_block}
      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px;">
        <a href="/deals.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🔥 All Live Deals</a>
        <a href="/home.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🏠 Home &amp; Kitchen</a>
        <a href="/beauty.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">💄 Beauty &amp; Grooming</a>
        <a href="/fashion.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">👕 Fashion &amp; Footwear</a>
        <a href="/electronics.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">⚡ Electronics &amp; Audio</a>
        <a href="/grocery.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🧴 Grocery &amp; Essentials</a>
        <a href="/under-99.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">⚡ Under ₹99</a>
        <a href="/under-199.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🎯 Under ₹199</a>
        <a href="/under-299.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🏷️ Under ₹299</a>
        <a href="/under-499.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🔥 Under ₹499</a>
        <a href="/under-999.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🎧 Under ₹999</a>
        <a href="/deals.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🚨 Loot of the Day</a>
        <a href="/coupons.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">🎟️ Hidden Coupons</a>
        <a href="/credit-cards.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">💳 Credit Cards</a>
        <a href="/compare/index.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">⚖️ All Comparisons</a>
        <a href="/guides/index.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(30,41,59,0.75);border:1px solid rgba(148,163,184,0.22);color:#e2e8f0;font-size:0.84rem;font-weight:600;text-decoration:none;">📚 Buying Guides</a>
        <a href="/tools/savings-calculators.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(16,185,129,0.14);border:1px solid rgba(52,211,153,0.35);color:#34d399;font-size:0.84rem;font-weight:700;text-decoration:none;">🧮 Savings Calculators</a>
        <a href="/sales/index.html" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;background:rgba(245,158,11,0.14);border:1px solid rgba(251,191,36,0.35);color:#fbbf24;font-size:0.84rem;font-weight:700;text-decoration:none;">📅 2027 Sale Calendar</a>
{daily_chip}
{brand_chips}
      </div>
      <details open style="margin-top:10px;">
        <summary style="cursor:pointer;font-size:0.9rem;font-weight:700;color:#fbbf24;margin-bottom:10px;">📈 Top {len(deal_links)} Tracked Amazon India Deals &amp; Price History Pages</summary>
        <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:8px;margin-top:10px;">
{chr(10).join(deal_links)}
        </div>
      </details>
    </section>'''


# Real channel links (also used in publisher.py / trust_pages.py); env vars override, as in the 24x7 workflow.
JOIN_ALERTS_TELEGRAM_URL = os.getenv("TELEGRAM_CHANNEL_LINK") or "https://t.me/Flash_Deals_Flipkart_Amazon"
JOIN_ALERTS_WHATSAPP_URL = os.getenv("WHATSAPP_CHANNEL_LINK") or "https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2"


def render_join_alerts_strip_html() -> str:
    """'Free Instant Deal Alerts' strip (#bbJoinAlerts) for the core landing pages."""
    tg = html_lib.escape(JOIN_ALERTS_TELEGRAM_URL)
    wa = html_lib.escape(JOIN_ALERTS_WHATSAPP_URL)
    return f'''<section id="bbJoinAlerts" class="bb-join-alerts" aria-label="Free Instant Deal Alerts" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px;margin:12px auto;padding:12px 14px;max-width:1200px;border-radius:12px;background:#0f172a;border:1px solid #334155;">
      <strong style="color:#fbbf24;font-size:0.95rem;">🔔 Free Instant Deal Alerts</strong>
      <span style="color:#cbd5e1;font-size:0.85rem;">Loot drops last minutes. Get them first:</span>
      <a href="{tg}" target="_blank" rel="noopener noreferrer" class="btn btn-telegram btn-sm" style="background:#0284c7;color:#fff;font-weight:700;padding:8px 14px;border-radius:10px;text-decoration:none;">📢 Join Telegram</a>
      <a href="{wa}" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp btn-sm" style="background:#16a34a;color:#fff;font-weight:700;padding:8px 14px;border-radius:10px;text-decoration:none;">💬 Join WhatsApp</a>
    </section>'''


CORE_PAGE_EDITORIAL: Dict[str, Dict[str, Any]] = {
    "deals.html": {
        "heading": "How BharatBazaro Ranks Today's Steepest Verified Loot Deals",
        "intro": (
            "Our loot feed filters out synthetic back-calculated MRPs and unverified coupon spam so genuinely sharp drops rise first. "
            "Compare each listing's tracked low against historical averages, tick any green clip-on coupon checkbox on the merchant page, "
            "and stack eligible 5%–10% bank card offers before flash inventory sells out."
        ),
        "links": [
            ("/sales/index.html", "2027 Festival Sale Calendar"),
            ("/coupons.html", "Hidden Coupon Finder"),
            ("/editorial-policy.html", "How We Reject Fake MRPs"),
        ],
        "faqs": [
            ("How often are loot deals on this page refreshed?", "Our automated radar scans and refreshes active listings roughly every 15 minutes, rotating expired or out-of-stock offers out automatically."),
            ("Why do some deals omit a percentage-off badge?", "Whenever an upstream feed sends a mathematically back-calculated MRP with a non-retail ending, we suppress the strikethrough MRP rather than showing an inflated fake discount."),
        ],
    },
    "home.html": {
        "heading": "Smart Home & Kitchen Buying Guide for Indian Households",
        "intro": (
            "Home & Kitchen upgrades—storage geysers, RO+UV water purifiers, BLDC ceiling fans, mixer grinders, and multi-cooker kettles—"
            "deliver the biggest real rupee savings across Indian winter, Sankranti, Pongal, Ugadi, and Diwali sales. Check 8-bar pressure ratings "
            "for high-rise flats, BEE 5-Star power savings, and tank/motor warranty terms before checkout."
        ),
        "links": [
            ("/compare/best-water-heaters-geysers-india-2026.html", "10L vs 15L Geysers Compared"),
            ("/compare/best-ro-water-purifiers-india-2026.html", "RO Water Purifiers Compared"),
            ("/compare/best-mixer-grinders-kitchen-appliances-india.html", "Mixer Grinders Compared"),
            ("/compare/best-bldc-ceiling-fans-led-lighting-india-2027.html", "BLDC Fans & Smart LEDs"),
            ("/compare/best-dry-irons-home-appliances-under-1500-india.html", "Dry Irons Under ₹1,500"),
            ("/compare/best-electric-kettles-cookware-under-1500-india.html", "Kettles & Cookware Under ₹1,500"),
            ("/compare/best-winter-room-heaters-blankets-india-2026.html", "Electric Blankets & Humidifiers"),
        ],
        "faqs": [
            ("What should I check before buying a kitchen appliance online in India?", "Verify motor wattage (750W copper motors handle Indian spices best), stainless-steel jar quality, local brand service-center availability, and installation inclusion."),
            ("When are home appliances cheapest in India?", "Major drops cluster around mid-January Republic Day sales, early May Summer Cooling sales, early September Onam/Ganesh Chaturthi, and late September–October Navratri/Diwali waves."),
        ],
    },
    "electronics.html": {
        "heading": "Electronics, Audio & Laptop Gear Buying Checklist (India)",
        "intro": (
            "From ANC wireless earbuds and soundbars to laptop backpacks, metal drives, and gaming peripherals, electronics prices swing rapidly "
            "around product refreshes and quarterly sales. Always verify warranty coverage, codec/connectivity specs, and logged historical lows "
            "so you never overpay right before a price cut."
        ),
        "links": [
            ("/guides/best-earbuds-headphones-deals-india.html", "Earbuds & Headphones Guide"),
            ("/compare/best-earbuds-headphones-speakers-india-2027.html", "ANC Earbuds & Soundbars Compared"),
            ("/compare/best-smart-home-led-bulbs-security-safes-india.html", "Smart Bulbs & Safes Compared"),
            ("/compare/best-laptop-backpacks-luggage-india-2027.html", "Laptop Backpacks & Trolleys"),
            ("/brand/sony.html", "Sony Price Drops"),
            ("/brand/zebronics.html", "Zebronics Deals"),
        ],
        "faqs": [
            ("How do I tell if an earbuds or headphones discount is real?", "Compare today's selling price with the 30-to-90-day tracked low on its BharatBazaro chart rather than relying on the printed MRP."),
            ("Are bank card offers worth stacking on electronics?", "Yes—during major Indian sales, instant 10% credit/debit card discounts and no-cost EMI frequently cut another ₹1,000–₹3,500 off mid-range and flagship electronics."),
        ],
    },
    "fashion.html": {
        "heading": "Branded Footwear, Watches & Ethnic Fashion Savings Guide",
        "intro": (
            "Fashion, running shoes, analog watches, sling bags, and travel luggage routinely post steep clearance markdowns during end-of-season "
            "windows (late December–January, June, and October festive waves). Check seller authenticity, size exchange windows, and fabric/sole specs "
            "before placing orders."
        ),
        "links": [
            ("/compare/best-running-shoes-sneakers-under-2000-india.html", "Running Shoes Under ₹2,000"),
            ("/compare/best-smartwatches-analog-watches-india-2027.html", "Smartwatches & Analog Watches"),
            ("/compare/best-laptop-backpacks-luggage-india-2027.html", "Laptop Backpacks & Trolleys"),
            ("/sales/wedding-season-black-friday-year-end-2027.html", "Wedding & Trolley Deals"),
            ("/brand/puma.html", "Puma Deals"),
        ],
        "faqs": [
            ("When do branded sneakers and watches hit their lowest prices in India?", "End-of-season clearance (late December to mid-January and late May to June) plus Navratri/Diwali fashion waves generally offer the deepest genuine markdowns."),
            ("Should I check return policies on discounted footwear and ethnic wear?", "Always confirm free size exchange or 7–10 day return eligibility on the merchant page—especially on heavy clearance discounts."),
        ],
    },
    "grocery.html": {
        "heading": "Daily Essentials & Pantry Value-Pack Stacking Guide",
        "intro": (
            "Household staples, dry fruits, soaps, oral care, and personal essentials reward quantity-pack comparisons and recurring-delivery coupons. "
            "Calculate the effective per-100g or per-unit price before ordering, and stack clip-on checkbox coupons with 5% cashback cards."
        ),
        "links": [
            ("/coupons.html", "Hidden Clip-On Coupons"),
            ("/under-299.html", "Value Packs Under ₹299"),
            ("/beauty.html", "Beauty & Skincare Deals"),
        ],
        "faqs": [
            ("How can I lower monthly grocery bills on online orders?", "Buy multipack combos during the first week of the month, enable Subscribe & Save only on repeat staples you definitely use, and verify price per gram."),
            ("Can coupons stack with Subscribe & Save discounts?", "In many categories, first-delivery clip-on checkbox coupons stack directly on top of the 5%–10% Subscribe & Save discount—verify in checkout before paying."),
        ],
    },
    "beauty.html": {
        "heading": "Skincare, Grooming & Fragrance Deals Checklist (India)",
        "intro": (
            "Save meaningfully on dermatologist-favourite cleansers, sunscreens, serums, body lotions, and men's grooming combos across verified "
            "marketplaces and official brand partners (including Plum Goodness). Always verify manufacturing/expiry dates on delivery and compare "
            "price per ml across single bottles versus combo packs."
        ),
        "links": [
            ("/compare/best-plum-skincare-beauty-india-2026.html", "Plum Skincare Guide"),
            ("/brand/cetaphil.html", "Cetaphil Deals"),
            ("/brand/beardo.html", "Beardo Grooming Deals"),
        ],
        "faqs": [
            ("How do I avoid counterfeit skincare when buying online?", "Stick to authorized brand storefronts or top-rated fulfilled sellers, inspect sealed tamper bands on arrival, and cross-check batch codes."),
            ("Which Indian festivals bring the best skincare gift hamper offers?", "Valentine's Week (Feb), Holi skin-prep (Mar), Raksha Bandhan (Aug), Diwali gifting (Oct), and Black Friday (Nov) deliver the deepest beauty combo savings."),
        ],
    },
    "under-99.html": {
        "heading": "Smart Budget Finds & Cart Fillers Under ₹99",
        "intro": (
            "Under-₹99 picks are ideal for topping up an order past free-delivery thresholds, picking up spare kitchen helpers, cables, "
            "stationery, and personal-care minis. Check shipping fees on standalone single orders below ₹499 so delivery charges do not erase your savings."
        ),
        "links": [
            ("/under-199.html", "Deals Under ₹199"),
            ("/under-299.html", "Deals Under ₹299"),
            ("/guides/best-amazon-deals-under-99-299-499-india.html", "Budget Strategy Guide"),
        ],
        "faqs": [
            ("Why do standalone orders under ₹99 sometimes show delivery charges?", "Non-member carts below free-shipping thresholds (typically ₹499) often incur ₹40 delivery—pair items or use member free delivery to keep the real price under ₹99."),
        ],
    },
    "under-199.html": {
        "heading": "Curated Daily Essentials & Mini Gifts Under ₹199",
        "intro": (
            "Find practical kitchen gadgets, grooming refills, travel pouches, and everyday essentials priced strictly under ₹199—handy for "
            "college hostels, office desk kits, and bulk festival return gifting."
        ),
        "links": [
            ("/under-99.html", "Deals Under ₹99"),
            ("/under-499.html", "Deals Under ₹499"),
            ("/sales/index.html", "Festival Gift Calendar"),
        ],
        "faqs": [
            ("What are the best practical items to grab under ₹199?", "Perfume discovery packs, durable cables, pantry jars, microfiber cleaning cloths, and grooming refills consistently deliver the best quality-per-rupee under ₹199."),
        ],
    },
    "under-299.html": {
        "heading": "Value Packs, Skincare & Home Helpers Under ₹299",
        "intro": (
            "The ₹199–₹299 sweet spot captures full-sized personal care combos, stainless utensils, insulated tumblers, and budget accessories "
            "with far better build quality than rock-bottom novelty items."
        ),
        "links": [
            ("/under-199.html", "Deals Under ₹199"),
            ("/under-499.html", "Deals Under ₹499"),
            ("/coupons.html", "Clip-On Coupons"),
        ],
        "faqs": [
            ("Is ₹299 better than ₹99 for everyday essentials?", "Yes—per-gram value and build durability jump noticeably between ₹199 and ₹299, making this the best tier for regular home restocks and return gifts."),
        ],
    },
    "under-499.html": {
        "heading": "Best Gifts & Everyday Upgrades Under ₹499 (₹500 Budget)",
        "intro": (
            "Whether you need office Secret Santa gifts, Rakhi/Diwali return gifts under ₹500, or reliable home upgrades like dry irons, "
            "smart LED bulbs, and stainless flasks, this hub surfaces verified deals priced under ₹499 with historical context."
        ),
        "links": [
            ("/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html", "Gifts Under ₹500 vs ₹1,000"),
            ("/sales/valentines-day-gifts-india-2027.html", "Valentine's Gifts 2027"),
            ("/sales/diwali-dhanteras-festive-sale-2027.html", "Diwali Corporate Gifts"),
        ],
        "faqs": [
            ("What are the most popular gifts under ₹500 in India?", "Insulated stainless bottles, smart Wi-Fi LED bulbs, leak-proof tiffins, grooming kits, perfume combos, and skincare sets consistently outperform generic gift boxes."),
        ],
    },
    "under-999.html": {
        "heading": "Top Gadgets, Audio, Watches & Footwear Under ₹999",
        "intro": (
            "Sub-₹1,000 deals unlock wireless earbuds, calling smartwatches, percussion massagers, sling bags, non-stick cookware, and branded "
            "sneakers. Check warranty duration and tracked price logs to separate genuine markdowns from routine ₹999 listings."
        ),
        "links": [
            ("/under-499.html", "Deals Under ₹499"),
            ("/guides/best-earbuds-headphones-deals-india.html", "Earbuds Guide"),
            ("/compare/best-lunch-boxes-thermosteel-flasks-india.html", "Flasks & Lunch Boxes"),
        ],
        "faqs": [
            ("Can I find durable branded tech and footwear under ₹999?", "Yes—during major seasonal clearances and flash coupon windows, entry-level TWS earbuds, laptop backpacks, dry irons, and casual sneakers regularly drop under ₹999."),
        ],
    },
    "coupons.html": {
        "heading": "How to Stack Hidden Checkbox Coupons & Bank Offers in India",
        "intro": (
            "Hidden on-page checkbox coupons (₹50 to ₹1,000+ off) do not show up inside sitewide banners. Tick the green coupon box right below "
            "the price before adding to cart, then combine eligible bank instant discounts or 5% co-branded cashback cards at checkout."
        ),
        "links": [
            ("/guides/amazon-india-hidden-coupon-price-error-tricks.html", "Hidden Coupon Tricks Guide"),
            ("/credit-cards.html", "Best Cashback Cards India"),
            ("/sales/index.html", "2027 Festival Bank Offers"),
        ],
        "faqs": [
            ("Why didn't my clipped coupon apply at checkout?", "Coupons are typically single-use per account, expire quickly when budgets run out, or apply only to the specific fulfilled seller listed on the product page."),
            ("Do clip-on coupons stack with instant bank card discounts?", "Often yes—the coupon reduces the cart subtotal first, and the bank instant discount checks whether the remaining cart value still meets the minimum spend threshold."),
        ],
    },
}


def render_page_editorial_section(page_cfg: dict) -> str:
    """Return unique editorial copy + visible FAQs + FAQPage JSON-LD for core category/budget hubs."""
    fn = page_cfg.get("filename", "")
    spec = CORE_PAGE_EDITORIAL.get(fn)
    if not spec:
        return ""
    links_html = "".join(
        f'<a href="{href}" style="display:inline-flex;padding:6px 12px;border-radius:8px;background:rgba(30,41,59,0.85);border:1px solid rgba(56,189,248,0.32);color:#38bdf8;font-size:0.82rem;font-weight:700;text-decoration:none;">{html_lib.escape(label)} →</a>'
        for href, label in spec.get("links", [])
    )
    faqs_html = "".join(
        f'<details open style="background:#0f172a;border:1px solid #334155;border-radius:10px;padding:12px 14px;">'
        f'<summary style="font-weight:700;color:#f8fafc;cursor:pointer;font-size:0.9rem;">{html_lib.escape(q)}</summary>'
        f'<p style="color:#cbd5e1;font-size:0.86rem;line-height:1.6;margin:8px 0 0;">{html_lib.escape(a)}</p>'
        f'</details>'
        for q, a in spec.get("faqs", [])
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in spec.get("faqs", [])
        ],
    }
    return (
        f'<section id="pageEditorialFaq" style="margin:28px 0 12px;padding:22px;border-radius:16px;background:rgba(15,23,42,0.78);border:1px solid rgba(148,163,184,0.2);">'
        f'<h2 style="font-size:1.15rem;font-weight:800;color:#f8fafc;margin:0 0 10px;">{html_lib.escape(spec["heading"])}</h2>'
        f'<p style="color:#cbd5e1;font-size:0.92rem;line-height:1.68;margin:0 0 14px;">{html_lib.escape(spec["intro"])}</p>'
        f'<div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px;">{links_html}</div>'
        f'<div style="display:grid;gap:10px;">{faqs_html}</div>'
        f'<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>'
        f'</section>'
    )


def generate_page_html(
    base_html: str,
    page_cfg: dict,
    page_deals: List[Dict[str, Any]],
    all_deals: List[Dict[str, Any]],
    stats: Dict[str, Any],
    campaigns: Optional[List[Dict[str, Any]]] = None,
    active_brands: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Generate complete standalone static HTML for a given page configuration."""
    html_out = base_html

    # 1. Cleanly replace the entire <head>...</head> section & normalize lang/assets
    html_out = re.sub(r'<html\s+lang=["\']en["\']', '<html lang="en-IN"', html_out, count=1)
    new_head = build_head_html(page_cfg, page_deals)
    html_out = re.sub(r'<head>.*?</head>', new_head, html_out, count=1, flags=re.DOTALL)
    html_out = html_out.replace('href="style.css"', 'href="/style.css"').replace('src="app.js"', 'src="/app.js"')

    # 1a. Inject concise above-the-fold SSR disclosure idempotently after </header>
    if 'class="bb-ssr-disclosure"' not in html_out and '</header>' in html_out:
        html_out = html_out.replace('</header>', f'</header>\n  {render_ssr_disclosure_banner()}', 1)

    # 1b. Keep featured daily deals chip pointing to today's valid daily deals page
    today_ist = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
    html_out = re.sub(
        r'href=["\']/deals/\d{4}-\d{2}-\d{2}\.html["\']',
        f'href="/deals/{today_ist}.html"',
        html_out,
    )

    # 2. Hero Title & Subtitle (preserve studio hero classes like bb-hero-headline / bb-hero-sub)
    html_out = re.sub(
        r'<h1\s+class=["\'](hero-title[^"\']*)["\']>.*?</h1>',
        lambda m: f'<h1 class="{m.group(1)}">\n          {page_cfg["hero_title"]}\n        </h1>',
        html_out,
        count=1,
        flags=re.DOTALL
    )
    html_out = re.sub(
        r'<p\s+class=["\'](hero-subtitle[^"\']*)["\']>.*?</p>',
        lambda m: f'<p class="{m.group(1)}">\n          {page_cfg["hero_subtitle"]}\n        </p>',
        html_out,
        count=1,
        flags=re.DOTALL
    )

    # 3. Stats values
    html_out = re.sub(r'(<span\s+class=["\']stat-val["\']\s+id=["\']statLiveDeals["\']>)[^<]*(</span>)', f'\\g<1>{stats.get("total_live_deals", len(all_deals))}\\g<2>', html_out)
    html_out = re.sub(r'(<span\s+class=["\']stat-val["\']\s+id=["\']statLootCount["\']>)[^<]*(</span>)', f'\\g<1>{stats.get("loot_count", 0)}\\g<2>', html_out)
    html_out = re.sub(r'(<span\s+class=["\']stat-val["\']\s+id=["\']statMaxDiscount["\']>)[^<]*(</span>)', f'\\g<1>{stats.get("max_discount_pct", 0)}%\\g<2>', html_out)
    total_sav = stats.get("total_savings_available", 0)
    sav_str = f'₹{(total_sav / 100000):.2f}L' if total_sav >= 100000 else f'₹{total_sav:,}'
    html_out = re.sub(r'(<span\s+class=["\']stat-val["\']\s+id=["\']statTotalSavings["\']>)[^<]*(</span>)', f'\\g<1>{sav_str}\\g<2>', html_out)

    # A card with nothing confirmed to show is hidden instead of claiming "0%" or "₹0"
    for card_id, value in (("statCardLoot", stats.get("loot_count")), ("statCardMaxDiscount", stats.get("max_discount_pct")), ("statCardSavings", total_sav)):
        html_out = re.sub(rf'(id="{card_id}") hidden', r"\1", html_out)
        if not value:
            html_out = html_out.replace(f'id="{card_id}"', f'id="{card_id}" hidden', 1)

    # 3b. Static hero deal card: the base template keeps whatever price was baked
    # in last time (no "as of" time). Neutralize it; app.js fills in a fresh
    # price with its "as of" IST time on load.
    html_out = re.sub(r'(id="heroDealPrice">)[^<]*(<)', r'\1Check price on Amazon\2', html_out)
    html_out = re.sub(r'(id="heroDealMrp">)[^<]*(<)', r'\1\2', html_out)
    html_out = re.sub(r'(id="heroDealDisc">)[^<]*(<)', r'\1AMAZON DEAL\2', html_out)
    html_out = re.sub(r'(id="heroDealSavings">)[^<]*(<)', r'\1Prices on Amazon change often; see the current price there.\2', html_out)

    # 4. Tab counts (hide price-dependent zero badges so no "0" clutters the bar)
    html_out = re.sub(r'(<span\s+class=["\']tab-count["\']\s+id=["\']countAll["\']>)[^<]*(</span>)', f'\\g<1>{len(all_deals)}\\g<2>', html_out)
    for tab_id, tab_val in (
        ("countLoot", int(stats.get("loot_count", 0) or 0)),
        ("countDrops", int(stats.get("all_time_lows_count", 0) or 0)),
        ("countCoupons", int(stats.get("coupon_deals_count", 0) or 0)),
    ):
        html_out = re.sub(rf'(id="{tab_id}")\s+hidden', r"\1", html_out)
        html_out = re.sub(rf'(<span\s+class=["\']tab-count["\']\s+id=["\']{tab_id}["\']>)[^<]*(</span>)', f'\\g<1>{tab_val}\\g<2>', html_out)
        if tab_val <= 0:
            html_out = html_out.replace(f'id="{tab_id}"', f'id="{tab_id}" hidden', 1)
    html_out = re.sub(r'(<span\s+class=["\']tab-count["\']\s+id=["\']countTier1["\']>)[^<]*(</span>)', f'\\g<1>{sum(1 for d in all_deals if d.get("brand_tier") == "tier1")}\\g<2>', html_out)

    # 5. Category pills, price pills & active states
    cat_slug = page_cfg.get("category_slug")
    init_filter = page_cfg.get("initial_filter")
    init_max_price = page_cfg.get("initial_max_price")

    if 'data-category="Electronics & Audio"' not in html_out and '<button class="cat-pill active" data-category="all">All Categories</button>' in html_out:
        html_out = html_out.replace(
            '<button class="cat-pill active" data-category="all">All Categories</button>',
            '<button class="cat-pill active" data-category="all">All Categories</button>\n        <button class="cat-pill" data-category="Home & Kitchen">🏠 Home & Kitchen</button>\n        <button class="cat-pill" data-category="Personal Care & Grocery">🧴 Beauty &amp; Essentials</button>\n        <button class="cat-pill" data-category="Fashion & Footwear">👕 Fashion</button>\n        <button class="cat-pill" data-category="Electronics & Audio">⚡ Electronics</button>'
        )

    html_out = re.sub(r'class="cat-pill active"', 'class="cat-pill"', html_out)
    slug_to_cat = {
        "all": "all",
        "electronics": "Electronics & Audio",
        "home": "Home & Kitchen",
        "fashion": "Fashion & Footwear",
        "grocery": "Personal Care & Grocery",
        "beauty": "Personal Care & Grocery",
    }
    target_cat = slug_to_cat.get(cat_slug, "all") if cat_slug else "all"
    html_out = html_out.replace(f'class="cat-pill" data-category="{target_cat}"', f'class="cat-pill active" data-category="{target_cat}"')

    html_out = re.sub(r'class="filter-tab active"', 'class="filter-tab"', html_out)
    html_out = re.sub(r'class="filter-tab loot-tab active"', 'class="filter-tab loot-tab"', html_out)
    if init_filter == "loot":
        html_out = html_out.replace('class="filter-tab loot-tab" data-tab="loot"', 'class="filter-tab loot-tab active" data-tab="loot"')
    elif init_filter == "coupons":
        html_out = html_out.replace('class="filter-tab" data-tab="coupons"', 'class="filter-tab active" data-tab="coupons"')
    else:
        html_out = html_out.replace('class="filter-tab" data-tab="all"', 'class="filter-tab active" data-tab="all"')

    if init_max_price is not None:
        html_out = re.sub(r'class="price-pill active"', 'class="price-pill"', html_out)
        html_out = html_out.replace(f'class="price-pill" data-price="{init_max_price}"', f'class="price-pill active" data-price="{init_max_price}"')

    # 6. Select Top 3 Spotlight Picks (category & budget-scoped!) & deduplicate from main grid
    is_scoped_hub = (target_cat != "all") or (init_max_price is not None)
    top3_pool = page_deals if is_scoped_hub else (all_deals or page_deals)
    top3_picks = select_top3_picks(top3_pool, active_category=target_cat)
    top3_asins = {d.get("asin") for _, d in top3_picks if d.get("asin")}

    # Ensure pocket-store & category hero featured card shows an in-scope deal (never ₹4,029 safe on /under-99.html)
    if is_scoped_hub and page_deals and 'id="heroFeaturedDealCard"' in html_out:
        _hd = page_deals[0]
        _h_asin = html_lib.escape(str(_hd.get("asin") or ""))
        if _h_asin:
            _h_title = html_lib.escape(_ssg_clean_title(_hd.get("title") or "Amazon product"))
            _h_brand = html_lib.escape(str(_hd.get("brand") or "Amazon"))
            _h_cat = html_lib.escape(str(_hd.get("category") or "Amazon India"))
            _h_img_raw = str(_hd.get("image_url") or "")
            _h_img = html_lib.escape(_h_img_raw) if (_h_img_raw and "/images/P/" not in _h_img_raw) else ""
            try:
                from dealbot.affiliate_tags import get_affiliate_tag_for_asin
                _h_tag = get_affiliate_tag_for_asin(_h_asin)
            except Exception:
                _h_tag = "dammaiprasad-21"
            from dealbot.amazon_link_guard import resolve_deal_affiliate_url
            _h_url = html_lib.escape(resolve_deal_affiliate_url(_hd, subtag="bb-hero-loot", tag=_h_tag), quote=True)
            _h_price = int(round(float(_hd.get("effective_price") or _hd.get("list_price") or 0)))
            _h_fresh = _h_price > 0 and price_is_fresh(_hd)
            _h_price_inner = (
                f'<span class="bb-hero-deal-price bb-fresh-only" id="heroDealPrice">₹{_h_price:,}</span>'
                f'<span class="bb-hero-deal-price bb-stale-only" hidden>Check price on Amazon</span>'
                if _h_fresh else
                '<span class="bb-hero-deal-price" id="heroDealPrice">Check price on Amazon</span>'
            )
            _h_scope = scope_attr(_hd) if _h_fresh else ""
            _h_img_tag = (
                f'<img id="heroDealImg" src="{_h_img}" alt="{_h_title}" width="260" height="260" fetchpriority="high" decoding="async" referrerpolicy="no-referrer">'
                if _h_img else
                '<img id="heroDealImg" src="/icon-192.png" alt="Amazon product" width="260" height="260" fetchpriority="high" decoding="async">'
            )
            _hero_card_html = f'''<aside class="bb-hero-deal-card" id="heroFeaturedDealCard" data-asin="{_h_asin}"{_h_scope} aria-label="Featured product">
          <div class="bb-hero-deal-top">
            <span class="bb-hero-deal-kicker">Top Pick for This Page</span>
            <span class="bb-hero-deal-off" id="heroDealDisc">AMAZON DEAL</span>
          </div>
          <div class="bb-hero-deal-body">
            <a id="heroDealImgLink" href="{_h_url}" target="_blank" rel="sponsored nofollow noopener" class="bb-hero-deal-stage">
              {_h_img_tag}
            </a>
            <div class="bb-hero-deal-meta">
              <div class="bb-hero-deal-brand" id="heroDealBrand">{_h_brand} · {_h_cat}</div>
              <a id="heroDealTitle" href="{_h_url}" target="_blank" rel="sponsored nofollow noopener" class="bb-hero-deal-title">
                {_h_title}
              </a>
              <div class="bb-hero-deal-pricing">
                {_h_price_inner}
                <span class="bb-hero-deal-mrp" id="heroDealMrp"></span>
              </div>
              <div class="bb-hero-deal-savings" id="heroDealSavings">Prices on Amazon change often; confirm the current price there.</div>
            </div>
          </div>
          <div class="bb-hero-deal-footer">
            <a id="heroDealBuyBtn" href="{_h_url}" target="_blank" rel="sponsored nofollow noopener" class="bb-hero-buy-btn">
              <span>Grab Deal on Amazon ↗</span>
            </a>
            <button type="button" id="heroDealRoomBtn" class="bb-hero-chart-btn btn-open-studio" data-asin="{_h_asin}" data-studio-mode="room" title="Preview this product in a room or your own photo">
              Room View
            </button>
            <button type="button" id="heroDealChartBtn" class="bb-hero-chart-btn btn-open-modal" data-asin="{_h_asin}" title="Inspect Price History">
              Chart
            </button>
          </div>
        </aside>'''
            html_out = re.sub(
                r'<aside\s+class="bb-hero-deal-card"\s+id="heroFeaturedDealCard"[^>]*>.*?</aside>',
                lambda _m: _hero_card_html,
                html_out,
                count=1,
                flags=re.DOTALL,
            )

    if page_cfg.get("filename") == "index.html":
        deduped_grid_deals = [d for d in page_deals if d.get("asin") not in top3_asins]
        if not deduped_grid_deals:
            deduped_grid_deals = page_deals
    else:
        deduped_grid_deals = page_deals

    page_subtag = page_cfg.get("subtag")
    cards_html = "\n".join(
        card_html
        for idx, d in enumerate(deduped_grid_deals)
        if (card_html := render_deal_card_html(d, idx, subtag=page_subtag))
    )
    html_out = re.sub(
        r'(<div\s+id=["\']dealsGrid["\'][^>]*>).*?(</div>\s*<!--\s*Empty State)',
        rf'\g<1>\n{cards_html}\n    \g<2>',
        html_out,
        count=1,
        flags=re.DOTALL
    )

    # Inject Wirecutter Top 3 Spotlight Strip above #dealsGrid (category/budget-scoped for every hub)
    if page_deals:
        top3_html = render_top3_spotlight_strip(top3_pool, active_category=target_cat)
        if '<section id="top3SpotlightStrip"' in html_out:
            html_out = re.sub(
                r'(?:\s*<!--\s*Wirecutter-Style[^\n]*-->)*\s*<section\s+id=["\']top3SpotlightStrip["\'][^>]*>.*?</section>',
                f'\n    {top3_html.strip()}',
                html_out,
                count=1,
                flags=re.DOTALL
            )
        else:
            html_out = html_out.replace(
                '<div id="dealsGrid"',
                f'{top3_html}\n    <div id="dealsGrid"'
            )

    # Inject MySmartPrice Top 5 Quick-Compare table above guides section or before </main>
    top5_table = render_top5_quick_compare_table(page_deals)
    top5_pat = re.compile(
        r'<section\s+[^>]*(?:id=["\']top5CompareSection["\']|class=["\'][^"\']*quick-compare-section[^"\']*["\'])[^>]*>.*?</section>',
        re.DOTALL | re.IGNORECASE,
    )
    if top5_pat.search(html_out):
        _top5_inserted = {"done": False}
        def _replace_top5_once(_m):
            if not _top5_inserted["done"]:
                _top5_inserted["done"] = True
                return top5_table.strip()
            return ""
        html_out = top5_pat.sub(_replace_top5_once, html_out)
    elif '<!-- 📚 Latest AI Buying Guides & Deal Tricks -->' in html_out:
        html_out = html_out.replace(
            '<!-- 📚 Latest AI Buying Guides & Deal Tricks -->',
            f'{top5_table}\n\n    <!-- 📚 Latest AI Buying Guides & Deal Tricks -->'
        )
    elif '<section class="guides-section"' in html_out:
        html_out = html_out.replace(
            '<section class="guides-section"',
            f'{top5_table}\n\n    <section class="guides-section"'
        )
    elif '</main>' in html_out:
        html_out = html_out.replace(
            '</main>',
            f'{top5_table}\n  </main>'
        )

    # Inject crawlable Brand Hub & Top 60 Tracked Deals directory on index.html
    if page_cfg.get("filename") == "index.html":
        crawl_hub_html = render_seo_crawl_hub_section(all_deals, active_brands=active_brands, today_slug=today_ist)
        if '<section id="seoCrawlHub"' in html_out:
            html_out = re.sub(
                r'<section\s+id=["\']seoCrawlHub["\'][^>]*>.*?</section>',
                crawl_hub_html.strip(),
                html_out,
                count=1,
                flags=re.DOTALL,
            )
        elif '</main>' in html_out:
            html_out = html_out.replace('</main>', f'{crawl_hub_html}\n  </main>', 1)
    else:
        html_out = re.sub(r'\s*<section\s+id=["\']seoCrawlHub["\'][^>]*>.*?</section>', '', html_out, flags=re.DOTALL)

    # Inject unique per-page editorial guide & FAQPage JSON-LD so core hubs are not duplicate shells
    editorial_html = render_page_editorial_section(page_cfg)
    if editorial_html:
        if '<section id="pageEditorialFaq"' in html_out:
            html_out = re.sub(
                r'<section\s+id=["\']pageEditorialFaq["\'][^>]*>.*?</section>',
                editorial_html.strip(),
                html_out,
                count=1,
                flags=re.DOTALL,
            )
        elif '</main>' in html_out:
            html_out = html_out.replace('</main>', f'\n    {editorial_html}\n  </main>', 1)
    else:
        html_out = re.sub(r'\s*<section\s+id=["\']pageEditorialFaq["\'][^>]*>.*?</section>', '', html_out, flags=re.DOTALL)

    # 7. Visible count
    html_out = re.sub(r'(<span\s+id=["\']visibleCount["\']\s+class=["\']font-bold["\']>)[^<]*(</span>)', f'\\g<1>{len(deduped_grid_deals)}\\g<2>', html_out)

    # 8. Ensure comprehensive footer links & verbatim Amazon Associate disclosure
    if 'footer-stores' not in html_out:
        store_links_block = '''
        <div class="footer-links footer-stores" style="margin-top: 10px; display: flex; flex-wrap: wrap; gap: 12px;">
          <a href="/under-99.html" class="footer-link">⚡ ₹99 Store</a>
          <a href="/under-199.html" class="footer-link">🎯 Under ₹199</a>
          <a href="/under-299.html" class="footer-link">🏷️ Under ₹299 Deals</a>
          <a href="/under-499.html" class="footer-link">🔥 Under ₹499 Loots</a>
          <a href="/under-999.html" class="footer-link">🎧 Under ₹999 Deals</a>
          <a href="/deals.html" class="footer-link">🚨 Loot of the Day</a>
          <a href="/coupons.html" class="footer-link">🎟️ Hidden Coupons</a>
          <a href="/compare/index.html" class="footer-link">⚖️ Comparisons</a>
          <a href="/guides/index.html" class="footer-link">📚 Buying Guides</a>
          <a href="/tools/savings-calculators.html" class="footer-link">🧮 Calculators</a>
          <a href="/about.html" class="footer-link">About</a>
          <a href="/affiliate-disclosure.html" class="footer-link">Disclosure</a>
          <a href="/privacy-policy.html" class="footer-link">Privacy Policy</a>
          <a href="/terms-of-service.html" class="footer-link">Terms of Service</a>
          <a href="/contact.html" class="footer-link">Contact</a>
          <a href="/feed.xml" class="footer-link" target="_blank" rel="alternate" type="application/rss+xml">📡 RSS 2.0 Feed</a>
        </div>'''
        html_out = re.sub(r'(<div class="footer-links">.*?</div>)', r'\g<1>' + store_links_block, html_out, count=1, flags=re.DOTALL)

    html_out = html_out.replace('href="/collections/under-199.html"', 'href="/under-199.html"')
    if '/under-199.html' not in html_out:
        html_out = html_out.replace(
            '<a href="/under-99.html" class="footer-link">⚡ ₹99 Store</a>',
            '<a href="/under-99.html" class="footer-link">⚡ ₹99 Store</a>\n          <a href="/under-199.html" class="footer-link">🎯 Under ₹199</a>'
        )
    if '/deals.html' not in html_out and '/collections/loot-of-the-day.html' not in html_out:
        html_out = html_out.replace(
            '<a href="/coupons.html" class="footer-link">🎟️ Hidden Coupons</a>',
            '<a href="/deals.html" class="footer-link">🚨 Loot of the Day</a>\n          <a href="/coupons.html" class="footer-link">🎟️ Hidden Coupons</a>'
        )
    html_out = html_out.replace('href="/privacy-policy"', 'href="/privacy-policy.html"')
    html_out = html_out.replace('href="/terms-of-service"', 'href="/terms-of-service.html"')

    if '<a href="/home.html"' not in html_out:
        html_out = html_out.replace(
            '<a href="/electronics.html" class="footer-link">⚡ Electronics</a>',
            '<a href="/electronics.html" class="footer-link">⚡ Electronics</a>\n          <a href="/home.html" class="footer-link">🏠 Home & Kitchen</a>'
        )
    if '/beauty.html' not in html_out:
        html_out = html_out.replace(
            '<a href="/grocery.html" class="footer-link">🧴 Grocery</a>',
            '<a href="/grocery.html" class="footer-link">🧴 Grocery</a>\n          <a href="/beauty.html" class="footer-link">💄 Beauty & Grooming</a>'
        )
    if '/credit-cards.html"' not in html_out or 'footer-link">💳 Credit Cards</a>' not in html_out:
        html_out = re.sub(
            r'(<a href="/coupons\.html" class="footer-link">[^<]*Hidden Coupons</a>)',
            r'\1\n          <a href="/credit-cards.html" class="footer-link">💳 Credit Cards</a>',
            html_out,
            count=1,
        )
    for hub_href, hub_label in (
        ("/compare/index.html", "⚖️ Comparisons"),
        ("/guides/index.html", "📚 Guides"),
        ("/tools/savings-calculators.html", "🧮 Calculators"),
    ):
        if f'href="{hub_href}"' not in html_out:
            html_out = re.sub(
                r'(<a href="/about\.html" class="footer-link">)',
                f'<a href="{hub_href}" class="footer-link">{hub_label}</a>\n          \\1',
                html_out,
                count=1,
            )

    if "As an Amazon Associate I earn from qualifying purchases." not in html_out:
        html_out = re.sub(
            r'(<div class="footer-disclosure">\s*<p><i>)',
            r'\g<1>As an Amazon Associate I earn from qualifying purchases. ',
            html_out,
            count=1
        )

    # 9. Clean any existing window.INITIAL_* scripts
    html_out = re.sub(r'\s*<script>\s*window\.INITIAL_[^<]*</script>', '', html_out)

    # 10. Initial routing injection script
    script_injections = []
    if cat_slug and cat_slug != "all":
        script_injections.append(f'<script>window.INITIAL_CATEGORY = "{cat_slug}";</script>')
    if init_filter:
        script_injections.append(f'<script>window.INITIAL_FILTER = "{init_filter}";</script>')
    if init_max_price is not None:
        script_injections.append(f'<script>window.INITIAL_MAX_PRICE = {init_max_price};</script>')

    if script_injections:
        injection_code = "  " + "\n  ".join(script_injections) + '\n  <script src="/app.js">'
        html_out = re.sub(r'\s*<script\s+src=["\']/?app\.js["\']>', f'\n{injection_code}', html_out, count=1)

    # 10a. Inject Credit Cards drawer controls & panel right inside .card-discount-section (idempotent)
    from dealbot.partner_promos import (
        render_credit_cards_drawer_controls_html,
        render_credit_cards_panel_html,
        render_featured_partner_ads_html,
    )
    html_out = re.sub(r'\s*<!-- BB-CC-CONTROLS-START -->.*?<!-- BB-CC-CONTROLS-END -->', '', html_out, flags=re.DOTALL)
    html_out = re.sub(r'\s*<!-- BB-CC-PANEL-START -->.*?<!-- BB-CC-PANEL-END -->', '', html_out, flags=re.DOTALL)
    if '<section class="card-discount-section">' in html_out:
        cc_controls = f"<!-- BB-CC-CONTROLS-START -->\n            {render_credit_cards_drawer_controls_html()}\n            <!-- BB-CC-CONTROLS-END -->"
        cc_panel = f"<!-- BB-CC-PANEL-START -->\n        {render_credit_cards_panel_html()}\n        <!-- BB-CC-PANEL-END -->"
        html_out = re.sub(
            r'(<section class="card-discount-section">.*?<div class="card-discount-buttons">.*?)(</div>\s*</div>\s*</section>)',
            lambda m: f'{m.group(1)}\n            {cc_controls}\n          </div>\n        </div>\n        {cc_panel}\n      </section>',
            html_out,
            count=1,
            flags=re.DOTALL,
        )

    # 10b. Inject Sponsored Partner Spotlight (BigRock, boAt, World of Warships, Pepperfry, Firstcry)
    #      and verified Cuelinks partner stores strip idempotently
    html_out = re.sub(r'\s*<section\s+class=["\']bb-featured-ads["\'][^>]*>.*?</section>', '', html_out, flags=re.DOTALL)
    html_out = re.sub(r'\s*<section\s+class=["\']bb-partner-stores["\'][^>]*>.*?</section>', '', html_out, flags=re.DOTALL)
    featured_ads_html = render_featured_partner_ads_html()
    partner_html = render_partner_stores_strip_html(campaigns or [], page_category=cat_slug)
    combined_partner_html = "\n".join(x for x in (featured_ads_html, partner_html) if x)
    if combined_partner_html:
        if '</main>' in html_out:
            html_out = html_out.replace('</main>', f'{combined_partner_html}\n  </main>', 1)
        elif '</body>' in html_out:
            html_out = html_out.replace('</body>', f'{combined_partner_html}\n</body>', 1)

    # 10c. Inject "Free Instant Deal Alerts" strip idempotently above the deal grid
    html_out = re.sub(r'\s*<section\s+id=["\']bbJoinAlerts["\'][^>]*>.*?</section>', '', html_out, flags=re.DOTALL)
    _alerts_html = render_join_alerts_strip_html()
    if '<section id="top3SpotlightStrip"' in html_out:
        html_out = html_out.replace('<section id="top3SpotlightStrip"', f'{_alerts_html}\n    <section id="top3SpotlightStrip"', 1)
    elif '<div id="dealsGrid"' in html_out:
        html_out = html_out.replace('<div id="dealsGrid"', f'{_alerts_html}\n    <div id="dealsGrid"', 1)
    elif '</main>' in html_out:
        html_out = html_out.replace('</main>', f'{_alerts_html}\n  </main>', 1)

    # 11. Inject BazarAI Chat Widget, Conversion Engine & Site-Wide Cuelinks Loader
    if 'conversion_engine.js' not in html_out:
        html_out = html_out.replace('</body>', '  <script src="/conversion_engine.js" defer></script>\n</body>')
    html_out = re.sub(r'\s*<!-- BB-CUELINKS-START -->.*?<!-- BB-CUELINKS-END -->', '', html_out, flags=re.DOTALL)
    if 'cuelinks_loader.js' not in html_out:
        html_out = html_out.replace('</body>', f'  {cuelinks_tags()}\n</body>')
    if 'id="bazaroAiWidget"' not in html_out:
        html_out = html_out.replace('</body>', f'''{BAZAR_WIDGET_HTML}\n</body>''')
    elif 'bazaro_ai.js' not in html_out:
        html_out = html_out.replace('</body>', '  <script src="/decision_models/decision.js" defer></script>\n  <script src="/bazaro_ai.js" defer></script>\n  <script src="/conversion_engine.js" defer></script>\n</body>')

    return html_out


def render_product_page_html(
    deal: Dict[str, Any],
    related_deals: List[Dict[str, Any]],
    stats: Dict[str, Any],
    is_indexable: bool = True,
) -> str:
    """
    Generate an individual programmatic SEO product page for /deal/{asin}.html.
    Includes interactive 90-day price history chart, ICICI/Bank net price breakdown,
    crawlable Buy/Wait FAQ & verdict, and zero-warning Schema.org Product + FAQPage JSON-LD.
    """
    asin = html_lib.escape(str(deal.get("asin") or ""))
    raw_title = _ssg_clean_title(deal.get("title") or "")
    if _ssg_is_placeholder_title(raw_title):
        raw_title = f"Amazon India product ({asin})"
    title = html_lib.escape(raw_title)
    eff_price = int(round(float(deal.get("effective_price") or deal.get("list_price") or 0)))
    raw_mrp = int(round(float(deal.get("mrp") or 0)))
    raw_disc = int(round(float(deal.get("effective_discount_pct") or deal.get("discount_pct") or 0)))
    if _ssg_is_synthetic_mrp(eff_price, raw_mrp, raw_disc, deal.get("mrp_verified")):
        mrp = 0
        disc_pct = 0
        savings_inr = 0
    else:
        mrp = raw_mrp
        disc_pct = raw_disc if raw_disc > 0 else int(round(((mrp - eff_price) / mrp) * 100))
        savings_inr = max(0, mrp - eff_price)

    icici_net = max(1, int(round(eff_price * 0.95)))
    icici_save = max(0, eff_price - icici_net)
    bank_10_save = min(1500, int(round(eff_price * 0.10))) if eff_price >= 1500 else 0
    bank_10_net = max(1, eff_price - bank_10_save) if bank_10_save > 0 else icici_net

    buy_conf = deal.get("buy_confidence") or 75
    raw_brand = str(deal.get("brand") or deal.get("category") or "Amazon").strip()
    raw_category = html_lib.unescape(str(deal.get("category") or "Electronics & Audio")).strip()
    brand = html_lib.escape(raw_brand)
    category = html_lib.escape(raw_category)

    raw_rating = deal.get("rating")
    raw_reviews = deal.get("review_count")
    has_verified_rating = not _ssg_is_synthetic_rating(raw_rating, raw_reviews, deal.get("rating_verified"))
    rating = float(raw_rating) if has_verified_rating else None
    review_count = int(raw_reviews) if has_verified_rating else None

    is_expired = bool(deal.get("is_expired") or deal.get("status") == "expired")

    from dealbot.amazon_link_guard import build_amazon_search_url, is_broken_deal_record, is_valid_asin

    retailer_lower = str(deal.get("retailer") or deal.get("merchant") or "amazon").strip().lower()
    raw_existing_url = str(deal.get("affiliate_url_seo") or deal.get("base_affiliate_url") or deal.get("affiliate_url") or deal.get("url") or "").strip()
    is_non_amazon = (
        retailer_lower not in ("", "amazon", "amazon india")
        or any(h in raw_existing_url.lower() for h in ("linksredirect.com", "clnk.in"))
        or (
            raw_existing_url.startswith(("http://", "https://"))
            and not re.search(r"https?://(?:[^/]*\.)?(?:amazon\.(?:in|com|co\.uk|ae)|amzn\.(?:to|in|eu))\b", raw_existing_url, re.I)
        )
    )

    if is_non_amazon and raw_existing_url.startswith(("http://", "https://")):
        raw_aff = raw_existing_url
    elif is_broken_deal_record(deal) or not is_valid_asin(deal.get("asin")):
        raw_aff = build_amazon_search_url(raw_title, subtag="bb-seo")
    elif deal.get("base_affiliate_url"):
        raw_aff = _replace_ascsubtag(deal.get("base_affiliate_url"), "bb-seo")
    elif deal.get("affiliate_url_seo"):
        raw_aff = deal.get("affiliate_url_seo")
    else:
        raw_aff = deal.get("affiliate_url") or f"https://www.amazon.in/dp/{asin}?tag={_primary_tag(asin)}&linkCode=ll1&ascsubtag=bb-seo"
        if "ascsubtag=" in raw_aff:
            raw_aff = _replace_ascsubtag(raw_aff, "bb-seo")
        elif "tag=" in raw_aff:
            raw_aff += ("&" if "?" in raw_aff else "?") + "ascsubtag=bb-seo"
        else:
            raw_aff = f"https://www.amazon.in/dp/{asin}?tag={_primary_tag(asin)}&linkCode=ll1&ascsubtag=bb-seo"
    affiliate_url = html_lib.escape(raw_aff)

    bot_username = os.getenv("TELEGRAM_BOT_USERNAME", "DealDash_ai_Bot").lstrip("@")
    target_price = max(1, int(eff_price * 0.90))
    raw_title_clean = re.sub(r"[^A-Za-z0-9\s-]", "", raw_title).strip()
    kw_slug = re.sub(r"[^a-z0-9-]+", "", "-".join(raw_title_clean.split()[:4]).lower())[:28] or "deal"
    cat_slug = re.sub(r"[^a-z0-9]+", "", raw_category.lower())[:12] or "general"
    track_telegram_url = f"https://t.me/{bot_username}?start=track_{cat_slug}_{target_price}_{kw_slug}"

    svg_placeholder = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg=="
    raw_img = str(deal.get("image_url") or "")
    image_url = svg_placeholder if (not raw_img or "/images/P/" in raw_img) else html_lib.escape(raw_img)
    canonical = f"https://bharatbazaro.com/deal/{asin}.html"

    def _compact_seo(text: str, limit: int) -> str:
        clean = re.sub(r"\s+", " ", str(text or "")).strip()
        if len(clean) <= limit:
            return clean
        cut = clean[:limit].rsplit(" ", 1)[0].rstrip(" ,-|/([:")
        return cut if len(cut) >= 16 else clean[:limit].rstrip(" ,-|/([:")

    # No current price in <title>/meta/schema: crawlers and social previews cache
    # these for days, and Amazon prices may only be shown with a <24h "as of" time.
    price_fresh = price_is_fresh(deal)
    title_suffix = " Price History | BharatBazaro"
    price_asof_txt = html_lib.escape(price_asof_label(price_epoch(deal))) if price_fresh else ""
    detail_price_hidden = "" if price_fresh else " hidden"
    detail_stale_html = (
        f'<div class="price-waterfall-box bb-stale-only"{"" if not price_fresh else " hidden"} style="margin-bottom: 20px; padding: 20px; background: rgba(15, 23, 42, 0.7); border: 1px solid var(--border-card); border-radius: var(--radius-lg);">'
        f'{stale_cta_html(affiliate_url, css="display:inline-block;font-size:1.1rem;font-weight:800;color:#34d399;text-decoration:none;")}'
        f'<div style="margin-top: 6px; font-size: 0.8rem; color: var(--text-muted);">Prices on Amazon change often; see the current price there.</div></div>'
    )
    body_scope = scope_attr(deal) if price_fresh else ""
    h1_title = _compact_seo(raw_title, 78)
    full_title_sub_html = (
        f'<p style="font-size: 0.88rem; color: var(--text-muted); line-height: 1.45; margin: -8px 0 16px;">{title}</p>'
        if len(raw_title) > len(h1_title)
        else ""
    )
    max_title_prefix = max(18, 64 - len(title_suffix))
    short_title = _compact_seo(raw_title, max_title_prefix)
    page_title = f"{short_title}{title_suffix}"

    tracked_days = int(deal.get("tracked_days") or 0)
    # Low/average need at least two days on which the price was read on Amazon.
    hist_min = int(round(float(deal.get("historical_min") or 0))) if tracked_days >= 2 else 0
    raw_hist_avg = float(deal.get("historical_avg") or 0)
    hist_avg = int(round(raw_hist_avg)) if (tracked_days >= 2 and raw_hist_avg > 0) else 0
    raw_hist_max = int(round(float(deal.get("historical_max") or 0)))
    if raw_hist_max > 0 and raw_hist_max == raw_mrp and mrp == 0:
        hist_max = eff_price
    else:
        hist_max = raw_hist_max or (mrp if mrp > eff_price else eff_price)
    coupon_disc = int(deal.get("coupon_discount") or 0)
    window_label = f"{tracked_days}-day" if tracked_days >= 2 else "tracked"

    if hist_avg > 0:
        desc_tail = f" on Amazon India: {window_label} price history (lowest tracked ₹{hist_min:,}), coupons & bank offers. Check today's price."
    else:
        desc_tail = " on Amazon India: price history, coupons & bank offers. Check today's price on Amazon."
    max_desc_prefix = max(24, 158 - len(desc_tail))
    short_desc_name = _compact_seo(raw_title, max_desc_prefix)
    meta_desc = f"{short_desc_name}{desc_tail}"

    keepa_chart_url = f"https://graph.keepa.com/pricehistory.png?asin={asin}&domain=in&salesrank=1&range=90"

    expired_banner_html = ""
    if is_expired:
        expired_banner_html = '''
    <div class="expired-deal-banner" style="background: rgba(239, 68, 68, 0.15); border: 2px solid #ef4444; border-radius: 12px; padding: 16px 20px; margin-bottom: 24px; text-align: center;">
      <div style="font-size: 1.3rem; font-weight: 800; color: #f87171;">⚠️ Deal Expired / Out of Stock</div>
      <p style="color: #cbd5e1; margin-top: 4px; font-size: 0.95rem;">This deal has ended or sold out. See top active alternatives below ranked by Expected Profit!</p>
    </div>'''

    real_deal_score = calculate_dynamic_deal_score(deal)
    strict_atl = is_strict_all_time_low(deal)

    # Single primary badge
    if is_expired:
        badges_html = '<span class="badge-tag badge-expired" style="background: #ef4444; color: #fff;">⚠️ EXPIRED</span>'
    elif strict_atl:
        badges_html = '<span class="badge-tag badge-loot">📉 LOWEST PRICE WE HAVE SEEN</span>'
    elif deal.get("is_loot"):
        badges_html = '<span class="badge-tag badge-loot">🚨 LOOT ALERT</span>'
    elif deal.get("brand_tier") == "tier1":
        badges_html = '<span class="badge-tag badge-tier1">🏆 TIER-1 BRAND</span>'
    elif price_fresh:
        badges_html = '<span class="badge-tag badge-drop">✓ PRICE CHECKED</span>'
    else:
        badges_html = '<span class="badge-tag badge-new">🛍️ ON AMAZON</span>'

    coupon_claim_html = ""
    promo_code = deal.get("promo_code") or deal.get("coupon_code")
    copy_coupon_btn_html = ""
    if promo_code and not is_expired:
        clean_promo = html_lib.escape(str(promo_code))
        copy_coupon_btn_html = f'''
        <button class="btn-copy-coupon-fast" onclick="copyCouponAndOpen('{clean_promo}', '{affiliate_url}', '{asin}')" title="Click to copy promo code and open Amazon deal">
          <span>✂️ COPY CODE &amp; VIEW DEAL ON AMAZON ↗</span>
        </button>'''
        coupon_claim_html = f'''
        <div class="coupon-claim-banner" style="margin: 16px 0; padding: 12px 16px; border-radius: 12px; background: rgba(16, 185, 129, 0.12); border: 1px dashed #10b981; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
          <div style="display: flex; align-items: center; gap: 10px;">
            <span style="font-size: 1.2rem;">🎟️</span>
            <span style="color: #34d399; font-weight: 600;">Promo Code: <b style="font-family: var(--font-mono); font-size: 1.1rem; color: #fff; background: rgba(0,0,0,0.3); padding: 2px 8px; border-radius: 4px;">{clean_promo}</b></span>
          </div>
          {copy_coupon_btn_html}
        </div>'''
    else:
        coupon_disc = int(deal.get("coupon_discount") or 0)
        coupon_text = deal.get("coupon_text")
        if coupon_disc or coupon_text:
            c_label = coupon_text or f"Apply ₹{coupon_disc:,} coupon"
            coupon_claim_html = f'''
            <div class="coupon-claim-banner" style="margin: 16px 0; padding: 12px 16px; border-radius: 12px; background: rgba(16, 185, 129, 0.12); border: 1px dashed #10b981;">
              <span style="font-size: 1.2rem;">☑️</span>
              <span style="color: #34d399; font-weight: 600;">How to claim coupon: Tick <b>"{html_lib.escape(str(c_label))}"</b> checkbox on Amazon India product page before adding to cart.</span>
            </div>'''

    category_hub_url = _category_to_hub_url(raw_category)
    category_hub_path = "/" + category_hub_url.split("https://bharatbazaro.com/", 1)[-1]
    price_valid_until = (datetime.now(timezone.utc) + timedelta(hours=24)).strftime("%Y-%m-%d")
    below_avg_inr = max(0, hist_avg - eff_price) if hist_avg > 0 else 0
    below_avg_pct = int(round((below_avg_inr / hist_avg) * 100)) if (hist_avg > eff_price and hist_avg > 0) else 0
    if not price_fresh:
        verdict_headline = "Check Today's Price on Amazon"
    elif tracked_days >= 14 and eff_price <= hist_min * 1.02 and (disc_pct >= 25 or below_avg_pct >= 10):
        verdict_headline = f"Good Price — Matches {tracked_days}-Day Lowest Tracked Price"
    elif below_avg_pct >= 10:
        verdict_headline = f"Good Buy — {below_avg_pct}% Below {window_label.title()} Tracked Average"
    else:
        verdict_headline = "Price Checked — Confirm It on Amazon Before You Pay"

    if hist_avg > 0:
        editorial_summary = (
            f"{window_label.title()} tracked average is ₹{hist_avg:,} (lowest recorded ₹{hist_min:,}). "
            "Amazon Pay ICICI Prime card gives 5% unlimited cashback. Check today's price on Amazon before buying."
        )
        faq_avg_sentence = f"Compare today's price on Amazon with the {window_label} tracked average of ₹{hist_avg:,} and the lowest recorded price of ₹{hist_min:,}. "
        faq_track_sentence = f"BharatBazaro tracks Amazon India ASIN {asin} across {tracked_days} recorded day(s) against its average (₹{hist_avg:,}) and lowest recorded price (₹{hist_min:,}) to flag fake MRP markups."
    else:
        editorial_summary = (
            "We do not have enough confirmed prices for this product yet. "
            "Amazon Pay ICICI Prime card gives 5% unlimited cashback. Check today's price on Amazon before buying."
        )
        faq_avg_sentence = "We do not have enough confirmed prices for this product yet, so compare today's price on Amazon with other sellers. "
        faq_track_sentence = f"BharatBazaro records a price for ASIN {asin} only when it was read on the Amazon product page. There are not enough confirmed days yet to show a low or an average."

    faq_items = [
        (
            f"Is {short_title} a good deal on Amazon India?",
            faq_avg_sentence + PRICE_NOTE,
        ),
        (
            f"How do I get extra bank discount or coupon on {short_title}?",
            (
                "Pay with the Amazon Pay ICICI Credit Card for 5% unlimited cashback (Prime)."
                + (" During SBI/HDFC/Axis 10% bank sales, orders of ₹1,500+ can save up to ₹1,500." if bank_10_save > 0 else "")
                + (f" Also tick the ₹{coupon_disc:,} clip-on coupon checkbox on Amazon before adding to cart." if coupon_disc > 0 else " Always check the on-page clip-on coupon box on Amazon before adding to cart.")
            ),
        ),
        (
            f"How does BharatBazaro verify the price history for ASIN {asin}?",
            faq_track_sentence,
        ),
    ]

    product_ld: Dict[str, Any] = {
        "@type": "Product",
        "@id": f"{canonical}#product",
        "name": raw_title,
        "image": raw_img if (raw_img and "/images/P/" not in raw_img) else "https://bharatbazaro.com/og-banner.png",
        "description": meta_desc,
        "sku": asin,
        "brand": {
            "@type": "Brand",
            "name": raw_brand
        },
    }
    if price_fresh and not is_expired and eff_price > 0:
        product_ld["offers"] = {
            "@type": "Offer",
            "url": canonical,
            "priceCurrency": "INR",
            "price": str(eff_price),
            "availability": "https://schema.org/InStock",
            "priceValidUntil": price_valid_until,
        }
    if has_verified_rating and rating and review_count:
        product_ld["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": f"{rating:.1f}",
            "reviewCount": str(review_count)
        }

    faq_ld = {
        "@type": "FAQPage",
        "@id": f"{canonical}#faq",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": a
                }
            }
            for q, a in faq_items
        ]
    }

    schema_data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": "https://bharatbazaro.com/#website",
                "url": "https://bharatbazaro.com/",
                "name": "BharatBazaro",
                "description": "Live Amazon India Loot Deals, Price Drop Radar & Hidden Coupon Finder"
            },
            {
                "@type": "Organization",
                "@id": "https://bharatbazaro.com/#organization",
                "name": "BharatBazaro",
                "url": "https://bharatbazaro.com/",
                "logo": "https://bharatbazaro.com/icon-512.png"
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{canonical}#breadcrumb",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": "https://bharatbazaro.com/"
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": raw_category,
                        "item": category_hub_url
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": short_title,
                        "item": canonical
                    }
                ]
            },
            product_ld,
            faq_ld,
        ]
    }
    schema_json = json.dumps(schema_data, indent=2, ensure_ascii=False)
    robots_content = (
        "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
        if (is_indexable and not is_expired)
        else "noindex, follow"
    )
    faq_cards_html = "\n".join(
        f'''        <details style="background: rgba(15, 23, 42, 0.55); border: 1px solid var(--border-subtle); border-radius: 12px; padding: 14px 18px;"{" open" if idx == 0 else ""}>
          <summary style="font-weight: 700; color: var(--text-main); cursor: pointer; font-size: 0.96rem;">{html_lib.escape(q)}</summary>
          <p style="margin-top: 8px; color: var(--text-secondary); font-size: 0.9rem; line-height: 1.55;">{html_lib.escape(a)}</p>
        </details>'''
        for idx, (q, a) in enumerate(faq_items)
    )

    active_alternatives = [
        d for d in related_deals
        if not (d.get("is_expired") or d.get("status") == "expired")
        and str(d.get("asin") or d.get("canonical_id") or d.get("id")) != asin
        and not _ssg_is_placeholder_title(d.get("title") or "")
    ]
    try:
        from dealbot.profit_ranker import compute_expected_profit
        active_alternatives.sort(
            key=lambda d: compute_expected_profit(
                deal_price=float(d.get("effective_price") or d.get("list_price") or d.get("price") or 0),
                category=d.get("category"),
                title=d.get("title"),
                is_loot=bool(d.get("is_loot")),
            ),
            reverse=True,
        )
    except Exception as exc:
        logger.debug("Failed sorting alternatives by profit: %s", exc)

    alternatives_to_show = active_alternatives[:4] if is_expired else active_alternatives[:6]
    related_cards_html = "\n".join(render_deal_card_html(d, idx + 3) for idx, d in enumerate(alternatives_to_show))
    section_title = "🔥 Top Active Alternatives (Ranked by Expected Profit)" if is_expired else "🔥 Related Live Amazon Loot Deals"

    live_total_count = stats.get("total_live_deals") or stats.get("total_all_deals") or max(1, len(related_deals) + 1)

    if is_expired:
        primary_cta_html = '''<a href="#alternatives" class="btn btn-secondary btn-lg" style="display: flex; align-items: center; justify-content: center; gap: 10px; font-size: 1.15rem; font-weight: 800; padding: 16px 24px; text-decoration: none; text-align: center; border-radius: 12px; background: #475569; color: #fff;">
            <span>⚠️ Deal Expired — See Top Alternatives Below ↓</span>
          </a>'''
        claim_btn_html = '''<a href="#alternatives" class="btn btn-secondary btn-lg" style="display: inline-block; font-size: 1.15rem; font-weight: 800; padding: 16px 36px; text-decoration: none; border-radius: 12px; background: #475569; color: #fff;">
          <span>⚠️ Deal Expired — See Top Alternatives Below ↓</span>
        </a>'''
        mobile_sticky_bar_html = ""
    else:
        # Site is static (GitHub Pages): /go/ redirect routes 404 there, so link straight to Amazon.
        from dealbot.amazon_link_guard import build_amazon_search_url, is_valid_asin
        if is_valid_asin(asin) and deal.get("link_status") != "fallback_search" and deal.get("asin_verified") is not False:
            _dp_tag = _primary_tag(asin)
            go_url = html_lib.escape(f"https://www.amazon.in/dp/{asin}?tag={_dp_tag}&linkCode=ll1&ascsubtag=bb-deal-page")
            go_sticky_url = html_lib.escape(f"https://www.amazon.in/dp/{asin}?tag={_dp_tag}&linkCode=ll1&ascsubtag=bb-deal-sticky")
        else:
            go_url = html_lib.escape(build_amazon_search_url(deal.get("title"), subtag="bb-deal-page"))
            go_sticky_url = html_lib.escape(build_amazon_search_url(deal.get("title"), subtag="bb-deal-sticky"))
        primary_cta_html = f'''<a href="{go_url}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary btn-lg" style="display: flex; align-items: center; justify-content: center; gap: 10px; font-size: 1.2rem; font-weight: 800; padding: 18px 24px; text-decoration: none; text-align: center; border-radius: 12px; background: linear-gradient(135deg, #10b981, #059669); color: #fff; box-shadow: 0 4px 20px rgba(16, 185, 129, 0.4);">
            <span>View Deal on Amazon ↗</span>
          </a>'''
        claim_btn_html = f'''<a href="{go_url}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary btn-lg" style="display: inline-block; font-size: 1.15rem; font-weight: 800; padding: 16px 36px; text-decoration: none; border-radius: 12px; background: linear-gradient(135deg, #10b981, #059669); color: #fff;">
          <span>View Deal on Amazon ↗</span>
        </a>'''
        sticky_mrp_html = f'<span style="font-size: 0.8rem; text-decoration: line-through; color: var(--text-muted);">₹{mrp:,}</span>' if mrp > eff_price else ""
        sticky_disc_html = f'<span style="font-size: 0.72rem; font-weight: 700; color: #f87171;">{disc_pct}% OFF</span>' if (mrp > eff_price and disc_pct > 0) else ""
        mobile_sticky_bar_html = f'''
  <!-- Mobile Sticky Bottom Buy Bar -->
  <aside class="mobile-sticky-buy-bar" style="position: fixed; bottom: 0; left: 0; right: 0; z-index: 9999; background: rgba(15, 23, 42, 0.96); backdrop-filter: blur(12px); border-top: 1px solid rgba(255, 255, 255, 0.12); padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; gap: 12px; box-shadow: 0 -4px 20px rgba(0,0,0,0.5);">
    <div class="bb-fresh-only"{detail_price_hidden} style="display: flex; flex-direction: column;">
      <div style="display: flex; align-items: baseline; gap: 6px;">
        <span style="font-size: 1.25rem; font-weight: 800; color: #34d399; font-family: var(--font-mono);">₹{eff_price:,}</span>
        {sticky_mrp_html}
      </div>
      {sticky_disc_html}
      <span style="font-size: 0.66rem; color: var(--text-muted);">as of {price_asof_txt}</span>
    </div>
    <div style="display: flex; gap: 8px;">
      <a href="{track_telegram_url}" target="_blank" rel="noopener noreferrer" class="btn btn-outline btn-sm" style="padding: 8px 12px; font-size: 0.82rem; font-weight: 700; border-color: #38bdf8; color: #38bdf8; text-decoration: none; border-radius: 8px; white-space: nowrap;">
        <span>🔔 Set Price Alert</span>
      </a>
      <a href="{go_sticky_url}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary btn-sm" style="padding: 10px 18px; font-size: 0.95rem; font-weight: 800; border-radius: 8px; background: linear-gradient(135deg, #10b981, #059669); color: #fff; text-decoration: none; box-shadow: 0 2px 10px rgba(16, 185, 129, 0.4); white-space: nowrap;">
        <span>View Deal on Amazon ↗</span>
      </a>
    </div>
  </aside>'''

    rating_header_html = (
        f'<span style="color: #fbbf24; font-weight: 700; font-size: 0.9rem;">⭐ {rating:.1f} <span style="color: var(--text-muted); font-size: 0.8rem;">({review_count:,} reviews)</span></span>'
        if (has_verified_rating and rating and review_count)
        else ""
    )
    mrp_detail_html = f'<span class="original-mrp" style="font-size: 1.2rem; text-decoration: line-through; color: var(--text-muted);">₹{mrp:,}</span>' if mrp > eff_price else ""
    disc_detail_html = f'<span class="discount-badge" style="background: #ef4444; color: #fff; padding: 4px 10px; border-radius: 8px; font-weight: 800; font-size: 0.95rem;">{disc_pct}% OFF</span>' if (mrp > eff_price and disc_pct > 0) else ""
    savings_detail_html = (
        f'<div class="savings-line" style="margin-top: 8px; color: #38bdf8; font-weight: 700; font-size: 1rem;">You save ₹{savings_inr:,} off the MRP on Amazon</div>'
        if savings_inr > 0
        else ""
    )
    img_fallback = f"if(this.naturalWidth<=1||this.naturalHeight<=1){{this.onload=null;this.src='{svg_placeholder}';}}"


    from urllib.parse import quote as _url_quote
    wa_share_url = f"https://api.whatsapp.com/send?text={_url_quote(f'Amazon Deal: {raw_title}: {canonical}', safe='')}"
    hist_avg_display = f"₹{hist_avg:,}" if hist_avg > 0 else "Not enough data"
    hist_min_display = f"₹{hist_min:,}" if hist_min > 0 else "Not enough data"
    page_html = f'''<!DOCTYPE html>
<html lang="en-IN" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="{robots_content}">
  {analytics_tags()}
  <title>{html_lib.escape(page_title)}</title>
  <meta name="description" content="{html_lib.escape(meta_desc)}">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">

  <!-- OpenGraph / Social Sharing -->
  <meta property="og:type" content="product">
  <meta property="og:locale" content="en_IN">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{html_lib.escape(page_title)}">
  <meta property="og:description" content="{html_lib.escape(meta_desc)}">
  <meta property="og:image" content="{image_url}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(page_title)}">
  <meta name="twitter:description" content="{html_lib.escape(meta_desc)}">
  <meta name="twitter:image" content="{image_url}">

  <!-- Favicons & Icons -->
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
  <link rel="manifest" href="/manifest.json">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Amazon India Loot Deals RSS" href="https://bharatbazaro.com/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="https://bharatbazaro.com/llms.txt">
  <link rel="alternate" type="application/json" title="BharatBazaro Verified Agent Deals JSON" href="https://bharatbazaro.com/data/agent_deals.json">
  <meta name="theme-color" content="#0b1120">

  <!-- Schema.org Product Structured Data -->
  <script type="application/ld+json">
{schema_json}
  </script>

  <!-- Google Fonts & Stylesheet -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,640&family=Outfit:wght@360;460;560&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,640&family=Outfit:wght@360;460;560&display=swap" rel="stylesheet"></noscript>
  <link rel="stylesheet" href="/style.css">
  {speculation_rules_tag()}
<script src="/bb-fix.js"></script>{PRICE_GUARD_SNIPPET}</head>
<body{body_scope}>
  <!-- Header -->
  <header class="site-header">
    <div class="container header-inner">
      <div class="header-left">
        <a href="/" class="brand-link" title="BharatBazaro Home">
          <span class="brand-icon">⚡</span>
          <span class="brand-name">Bharat<span class="brand-accent">Bazaro</span></span>
        </a>
      </div>
      <div class="header-center">
        <span class="badge-status online">● AI Deal Radar Active</span>
      </div>
      <div class="header-right">
        <a href="https://t.me/Flash_Deals_Flipkart_Amazon" target="_blank" rel="noopener noreferrer" class="btn btn-telegram btn-sm">
          <span>📢 Join Telegram</span>
        </a>
        <a href="https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2" target="_blank" rel="noopener noreferrer" class="btn btn-whatsapp btn-sm" title="Join WhatsApp Deals">
          <span>💬 Join WhatsApp</span>
        </a>
        <a href="/" class="btn btn-outline btn-sm">
          <span>← Back to All {live_total_count} Live Deals</span>
        </a>
      </div>
    </div>
  </header>
  {render_ssr_disclosure_banner()}

  <!-- Breadcrumbs -->
  <nav class="container" style="padding: 16px 20px; font-size: 0.85rem; color: var(--text-secondary);" aria-label="Breadcrumb">
    <a href="/" style="color: var(--color-emerald-light); text-decoration: none;">Home</a> &gt;
    <a href="{category_hub_path}" style="color: var(--color-emerald-light); text-decoration: none;">{category}</a> &gt;
    <span style="color: var(--text-muted);">{asin}</span>
  </nav>

  <!-- Main Product Detail View -->
  <main class="container" style="padding-bottom: 60px;">
    {expired_banner_html}
    <div class="deal-detail-layout" style="display: grid; grid-template-columns: minmax(300px, 460px) 1fr; gap: 32px; background: var(--bg-card); border: 1px solid var(--border-card); border-radius: var(--radius-xl); padding: 32px; margin-bottom: 40px;">
      <!-- Left: Product Image & Badges -->
      <div class="product-media-col" style="text-align: center;">
        <div style="background: rgba(255, 255, 255, 0.03); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 24px; position: relative;">
          <div style="position: absolute; top: 12px; left: 12px; display: flex; flex-direction: column; gap: 6px; align-items: flex-start; z-index: 2;">
            {badges_html}
          </div>
          <img src="{image_url}" alt="{title}" data-asin="{asin}" width="380" height="380" style="max-width: 100%; max-height: 380px; width: auto; height: auto; object-fit: contain; border-radius: var(--radius-md);" onload="{img_fallback}" onerror="this.onerror=null;this.src=\'{svg_placeholder}\';">
        </div>
        <div style="margin-top: 16px; font-size: 0.82rem; color: var(--text-muted);">
          Amazon ASIN: <code style="color: var(--color-cyan); font-family: var(--font-mono);">{asin}</code> · Brand: <b>{brand}</b>
        </div>
      </div>

      <!-- Right: Product Information & CTAs -->
      <div class="product-info-col">
        <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 8px; flex-wrap: wrap;">
          <div style="display: flex; align-items: center; gap: 12px;">
            <span class="brand-chip">{brand}</span>
            {rating_header_html}
          </div>
        </div>

        <h1 style="font-size: 1.6rem; font-weight: 800; line-height: 1.35; margin-bottom: 16px; color: var(--text-main);">
          {html_lib.escape(h1_title)}
        </h1>
        {full_title_sub_html}

        <!-- Price Waterfall Card -->
        {detail_stale_html}
        <div class="price-waterfall-box bb-fresh-only"{detail_price_hidden} style="margin-bottom: 20px; padding: 20px; background: rgba(15, 23, 42, 0.7); border: 1px solid var(--border-card); border-radius: var(--radius-lg);">
          <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--text-muted); margin-bottom: 8px;">Amazon India Price · as of {price_asof_txt}</div>
          <div class="price-main-row" style="display: flex; align-items: baseline; gap: 14px; flex-wrap: wrap;">
            <span class="effective-price" style="font-size: 2.2rem; font-weight: 800; color: #34d399; font-family: var(--font-mono);">₹{eff_price:,}</span>
            {mrp_detail_html}
            {disc_detail_html}
          </div>
          {savings_detail_html}
          <div style="margin-top: 10px; font-size: 0.88rem; color: #a7f3d0; font-weight: 600;">
            💳 Effective <b>₹{icici_net:,} net</b> with Amazon Pay ICICI Card (5% unlimited cashback · extra ₹{icici_save:,} off)
          </div>
          <div style="margin-top: 8px; font-size: 0.76rem; color: var(--text-muted);">{PRICE_NOTE}</div>
        </div>

        {coupon_claim_html}

        <!-- BharatBazaro 90-Day Price Check Verdict -->
        <div class="confidence-meter-box" style="margin-bottom: 24px; padding: 16px; background: rgba(30, 41, 59, 0.5); border-radius: 12px; border: 1px solid var(--border-subtle);">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; gap: 8px; flex-wrap: wrap;">
            <span style="font-weight: 700; color: #34d399;">📊 {html_lib.escape(verdict_headline)}</span>
            <span style="font-weight: 800; color: #34d399; font-family: var(--font-mono);">Radar Score {real_deal_score}/100</span>
          </div>
          <div style="height: 10px; background: rgba(255,255,255,0.1); border-radius: 999px; overflow: hidden;">
            <div style="height: 100%; width: {min(100, max(20, real_deal_score))}%; background: linear-gradient(90deg, #10b981, #06b6d4); border-radius: 999px;"></div>
          </div>
          <div style="margin-top: 8px; font-size: 0.82rem; color: var(--text-secondary);">
            {html_lib.escape(editorial_summary)}
          </div>
          <div style="margin-top: 8px; font-size: 0.76rem; color: var(--text-muted);">
            Site run by <a href="/about.html" style="color: var(--text-secondary); text-decoration: underline;">Prasad</a> · Check final price, coupons &amp; seller rating on Amazon.
          </div>
        </div>

        <!-- Primary CTA Buttons -->
        <div style="display: flex; flex-direction: column; gap: 12px; margin-top: 24px;">
          {copy_coupon_btn_html}
          {primary_cta_html}
          <div style="display: flex; gap: 12px; justify-content: space-between; flex-wrap: wrap;">
            <a href="{track_telegram_url}" target="_blank" rel="noopener noreferrer" class="btn btn-outline" style="flex: 1; min-width: 160px; text-align: center; text-decoration: none; padding: 10px 16px; border-color: #38bdf8; color: #38bdf8; font-weight: 700;">
              <span>🔔 Set Price Alert</span>
            </a>
            <a href="{wa_share_url}" target="_blank" rel="noopener noreferrer" class="btn btn-outline" style="flex: 1; min-width: 140px; text-align: center; text-decoration: none; padding: 10px 16px;">
              <span>💬 Share WhatsApp</span>
            </a>
            {render_share_button_html(canonical, raw_title, css_class="btn btn-outline", label="🔗 Copy / Share")}
            <a href="/" class="btn btn-outline" style="flex: 1; min-width: 160px; text-align: center; text-decoration: none; padding: 10px 16px;">
              <span>← Back to All {live_total_count} Live Deals</span>
            </a>
          </div>
        </div>
      </div>
    </div>

    <!-- Tracked Price History Chart Section -->
    <section style="background: var(--bg-card); border: 1px solid var(--border-card); border-radius: var(--radius-xl); padding: 32px; margin-bottom: 40px;">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; flex-wrap: wrap; gap: 12px;">
        <div>
          <h2 style="font-size: 1.35rem; font-weight: 800; color: var(--text-main); margin-bottom: 4px;">
            📈 Amazon Price History (Last 90 Days)
          </h2>
          <p style="font-size: 0.88rem; color: var(--text-secondary);">
            The chart comes from Keepa, which records Amazon.in prices. "Our checks" shows only the prices we read on Amazon ourselves.
          </p>
        </div>
        <div style="display: flex; gap: 16px; font-family: var(--font-mono); font-size: 0.85rem;">
          <div class="bb-fresh-only"{detail_price_hidden} style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); padding: 8px 14px; border-radius: 8px;">
            <span style="color: var(--text-muted); display: block; font-size: 0.72rem;">PRICE AS OF {price_asof_txt}</span>
            <span style="color: #34d399; font-weight: 700;">₹{eff_price:,}</span>
          </div>
          <div{"" if hist_avg > 0 else " hidden"} style="background: rgba(6, 182, 212, 0.1); border: 1px solid rgba(6, 182, 212, 0.3); padding: 8px 14px; border-radius: 8px;">
            <span style="color: var(--text-muted); display: block; font-size: 0.72rem;">TRACKED AVG</span>
            <span style="color: #38bdf8; font-weight: 700;">{hist_avg_display}</span>
          </div>
          <div{"" if hist_min > 0 else " hidden"} style="background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); padding: 8px 14px; border-radius: 8px;">
            <span style="color: var(--text-muted); display: block; font-size: 0.72rem;">LOWEST RECORDED</span>
            <span style="color: #fbbf24; font-weight: 700;">{hist_min_display}</span>
          </div>
        </div>
      </div>

      <div
        data-bb-price-chart
        data-asin="{asin}"
        data-days="90"
        data-price="{eff_price if price_fresh else 0}"
        data-mrp="{mrp if price_fresh else 0}"
        data-historical-min="{hist_min}"
        data-historical-avg="{hist_avg}"
        data-historical-max="{hist_max}"
        data-coupon-discount="{coupon_disc}"
        data-title="{title}"
      ></div>
    </section>

    <!-- How to Claim Checklist -->
    <section style="background: var(--bg-card); border: 1px solid var(--border-card); border-radius: var(--radius-xl); padding: 32px; margin-bottom: 40px;">
      <h2 style="font-size: 1.35rem; font-weight: 800; color: var(--text-main); margin-bottom: 16px;">
        💡 How to Claim this Deal &amp; Avoid Price Spikes
      </h2>
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px;">
        <div style="background: rgba(15, 23, 42, 0.6); padding: 18px; border-radius: 12px; border: 1px solid var(--border-subtle);">
          <div style="font-size: 1.5rem; margin-bottom: 8px;">1️⃣</div>
          <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">View Deal on Amazon</div>
          <div style="font-size: 0.85rem; color: var(--text-secondary);">Click the green Amazon button to open the product directly on Amazon.in.</div>
        </div>
        <div style="background: rgba(15, 23, 42, 0.6); padding: 18px; border-radius: 12px; border: 1px solid var(--border-subtle);">
          <div style="font-size: 1.5rem; margin-bottom: 8px;">2️⃣</div>
          <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Tick Coupon Box</div>
          <div style="font-size: 0.85rem; color: var(--text-secondary);">If an on-page coupon is active, tick the checkbox before adding the item to cart.</div>
        </div>
        <div style="background: rgba(15, 23, 42, 0.6); padding: 18px; border-radius: 12px; border: 1px solid var(--border-subtle);">
          <div style="font-size: 1.5rem; margin-bottom: 8px;">3️⃣</div>
          <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Apply Card Offers</div>
          <div style="font-size: 0.85rem; color: var(--text-secondary);">Choose an eligible bank debit/credit card during checkout for instant discount.</div>
        </div>
        <div style="background: rgba(15, 23, 42, 0.6); padding: 18px; border-radius: 12px; border: 1px solid var(--border-subtle);">
          <div style="font-size: 1.5rem; margin-bottom: 8px;">4️⃣</div>
          <div style="font-weight: 700; color: var(--text-main); margin-bottom: 4px;">Order Immediately</div>
          <div style="font-size: 0.85rem; color: var(--text-secondary);">Prices and coupons on Amazon can change at any time.</div>
        </div>
      </div>

      <div style="margin-top: 24px; text-align: center;">
        {claim_btn_html}
      </div>
    </section>

    <!-- Buyer FAQ & Price Verification Summary (Matches FAQPage JSON-LD) -->
    <section style="background: var(--bg-card); border: 1px solid var(--border-card); border-radius: var(--radius-xl); padding: 28px; margin-bottom: 40px;">
      <h2 style="font-size: 1.3rem; font-weight: 800; color: var(--text-main); margin-bottom: 14px;">
        ❓ Frequently Asked Questions — {html_lib.escape(short_title)}
      </h2>
      <div style="display: flex; flex-direction: column; gap: 10px;">
{faq_cards_html}
      </div>
    </section>

    <!-- Related Deals Section -->
    <section id="alternatives">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2 style="font-size: 1.35rem; font-weight: 800; color: var(--text-main);">
          {section_title}
        </h2>
        <a href="/" style="color: var(--color-emerald-light); font-weight: 700; font-size: 0.9rem; text-decoration: none;">
          ← Back to All {live_total_count} Live Deals
        </a>
      </div>
      <div class="deals-grid" style="display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 20px;">
        {related_cards_html}
      </div>
    </section>
  </main>

  <!-- Footer -->
  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-top">
        <div class="footer-brand">
          <span class="brand-logo-small">⚡ Bharat<span class="brand-accent">Bazaro</span></span>
          <p class="footer-tagline">24/7 AI-Powered Deal Radar &amp; Amazon Price Error Discovery Engine.</p>
        </div>
        <div class="footer-links">
          <a href="https://t.me/Flash_Deals_Flipkart_Amazon" target="_blank" rel="noopener noreferrer" class="footer-link">📢 Telegram Channel</a>
          <a href="https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2" target="_blank" rel="noopener noreferrer" class="footer-link">💬 WhatsApp Deals</a>
          <a href="/deals.html" class="footer-link">🔥 Deals</a>
          <a href="/electronics.html" class="footer-link">⚡ Electronics</a>
          <a href="/home.html" class="footer-link">🏠 Home &amp; Kitchen</a>
          <a href="/fashion.html" class="footer-link">👗 Fashion</a>
          <a href="/grocery.html" class="footer-link">🛒 Grocery</a>
          <a href="/beauty.html" class="footer-link">💄 Beauty &amp; Grooming</a>
        </div>
        <div class="footer-links footer-stores" style="margin-top: 10px; display: flex; flex-wrap: wrap; gap: 12px;">
          <a href="/under-99.html" class="footer-link">⚡ ₹99 Store</a>
          <a href="/under-199.html" class="footer-link">🎯 Under ₹199</a>
          <a href="/under-299.html" class="footer-link">🏷️ Under ₹299 Deals</a>
          <a href="/under-499.html" class="footer-link">🔥 Under ₹499 Loots</a>
          <a href="/under-999.html" class="footer-link">🎧 Under ₹999 Deals</a>
          <a href="/deals.html" class="footer-link">🚨 Loot of the Day</a>
          <a href="/coupons.html" class="footer-link">🎟️ Hidden Coupons</a>
          <a href="/compare/index.html" class="footer-link">⚖️ Comparisons</a>
          <a href="/guides/index.html" class="footer-link">📚 Buying Guides</a>
          <a href="/tools/savings-calculators.html" class="footer-link">🧮 Calculators</a>
          <a href="/about.html" class="footer-link">About</a>
          <a href="/editorial-policy.html" class="footer-link">Editorial Policy</a>
          <a href="/affiliate-disclosure.html" class="footer-link">Disclosure</a>
          <a href="/privacy-policy.html" class="footer-link">Privacy Policy</a>
          <a href="/terms-of-service.html" class="footer-link">Terms of Service</a>
          <a href="/contact.html" class="footer-link">Contact</a>
          <a href="/feed.xml" class="footer-link" target="_blank" rel="alternate" type="application/rss+xml">📡 RSS 2.0 Feed</a>
        </div>
      </div>

      <div class="footer-disclosure">
        <p><i>#ad Affiliate Disclosure: As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. BharatBazaro.com is a participant in the Amazon Associates Programme, an affiliate advertising program designed to provide a means for sites to earn advertising fees by advertising and linking to Amazon.in. Prices, coupons, and product availability are subject to change by Amazon at any moment.</i></p>
      </div>

      <div class="footer-bottom">
        <p>&copy; 2026 BharatBazaro.com · Autonomous Deal Intelligence by DealDash AI · Powered by GitHub Actions 24/7</p>
      </div>
    </div>
  </footer>

  <!-- ⚡ BazarAI Floating Launcher & Chat Window -->
  <div id="bazaroAiWidget" class="bazaro-ai-widget">
    <!-- Welcome Tooltip Callout -->
    <div id="bazaroAiTooltip" class="bazaro-ai-tooltip hidden">
      <div class="tooltip-content">
        <span>👋 Looking for hidden coupons, price history, or the best deal under your budget? Ask me!</span>
        <button id="bazaroAiTooltipClose" class="tooltip-close" aria-label="Close tooltip">&times;</button>
      </div>
    </div>

    <!-- Floating Launcher Button -->
    <button id="bazaroAiLauncher" class="bazaro-ai-launcher" aria-label="Ask BazarAI Discounts Finder">
      <div class="launcher-avatar-wrap">
        <span class="launcher-icon">⚡</span>
        <span class="launcher-status-dot"></span>
      </div>
      <span class="launcher-label">⚡ Ask BazarAI • Discounts Finder</span>
      <span id="bazaroAiUnreadBadge" class="launcher-badge">1</span>
    </button>

    <!-- Chat Drawer -->
    <div id="bazaroAiDrawer" class="bazaro-ai-drawer hidden" role="dialog" aria-labelledby="bazaroAiTitle">
      <div class="drawer-header">
        <div class="drawer-header-left">
          <div class="drawer-avatar">⚡</div>
          <div class="drawer-titles">
            <h3 id="bazaroAiTitle" class="drawer-title">⚡ BazarAI — AI Discounts &amp; Coupon Finder</h3>
            <span class="drawer-subtitle">🟢 Online 24/7 • Finds Lowest Prices, Hidden Coupons &amp; Keepa Charts</span>
          </div>
        </div>
        <div class="drawer-controls">
          <button id="bazaroAiClearBtn" class="drawer-ctrl-btn" title="Clear Chat History">🗑️</button>
          <button id="bazaroAiExpandBtn" class="drawer-ctrl-btn desktop-only" title="Expand / Shrink Window">⛶</button>
          <button id="bazaroAiCloseBtn" class="drawer-ctrl-btn" title="Close Chat">&times;</button>
        </div>
      </div>

      <!-- Quick Action Chips Tray -->
      <div class="drawer-chips-tray" id="bazaroAiChips">
        <button class="ai-chip" data-prompt="🚨 Top Loot Deals">🚨 Top Loot Deals</button>
        <button class="ai-chip" data-prompt="🪙 Under ₹299 Store">🪙 Under ₹299 Store</button>
        <button class="ai-chip" data-prompt="🎟️ Hidden Coupons">🎟️ Hidden Coupons</button>
        <button class="ai-chip" data-prompt="🎧 Audio &amp; Tech Drops">🎧 Audio &amp; Tech Drops</button>
        <button class="ai-chip" data-prompt="🏠 Home &amp; Kitchen Loots">🏠 Home &amp; Kitchen Loots</button>
        <button class="ai-chip" data-prompt="📅 Amazon Sale Calendar">📅 Amazon Sale Calendar</button>
        <button class="ai-chip" data-prompt="📈 Check Amazon Link">📈 Check Amazon Link</button>
      </div>

      <!-- Message Stream Container -->
      <div class="drawer-messages" id="bazaroAiMessages"></div>

      <!-- Typing Indicator -->
      <div id="bazaroAiTyping" class="drawer-typing hidden">
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-dot"></span>
        <span class="typing-text">BazarAI is analyzing live deals...</span>
      </div>

      <!-- Input Bar -->
      <form id="bazaroAiForm" class="drawer-input-bar">
        <input type="text" id="bazaroAiInput" class="drawer-input" placeholder="Ask for any product, budget (e.g. earbuds under 999), sale info, or paste Amazon link..." autocomplete="off">
        <button type="submit" id="bazaroAiSendBtn" class="drawer-send-btn" aria-label="Send message">➤</button>
      </form>
    </div>
  </div>

  {mobile_sticky_bar_html}

  <script src="/decision_models/decision.js" defer></script>
  <script src="/price_chart_widget.js" defer></script>
  <script src="/bazaro_ai.js" defer></script>
  <script src="/conversion_engine.js" defer></script>
  {cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>

</body>
</html>'''
    return page_html if price_fresh else _strip_hidden_fresh_blocks(page_html)


def generate_rss_feed(deals: List[Dict[str, Any]], root_dir: Path) -> Path:
    """
    Generate a valid RSS 2.0 XML feed at /feed.xml with Yahoo Media tags for syndication
    across Pinterest, X/Twitter, Telegram, IFTTT, and Google Discover.
    """
    feed_path = root_dir / "feed.xml"
    now_rfc822 = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")

    items_xml = []
    ranked_feed = sorted(deals, key=visitor_rank, reverse=True)
    for d in ranked_feed[:40]:
        asin = d.get("asin") or ""
        if not asin:
            continue
        title = _ssg_clean_title(d.get("title") or f"Amazon Deal ({asin})")
        eff_price = int(round(float(d.get("effective_price") or d.get("list_price") or 0)))
        mrp = int(round(float(d.get("mrp") or 0)))
        disc = int(round(float(d.get("effective_discount_pct") or d.get("discount_pct") or 0)))
        _rss_tag = _primary_tag(asin)
        aff_url = f"https://www.amazon.in/dp/{asin}?tag={_rss_tag}&linkCode=ll1&ascsubtag=bb-rss"
        raw_img_rss = str(d.get("image_url") or "").strip()
        media_tag = (
            f'\n      <media:content url="{html_lib.escape(raw_img_rss)}" medium="image" type="image/jpeg" />'
            if (raw_img_rss.startswith(("http://", "https://")) and "/images/P/" not in raw_img_rss)
            else ""
        )
        deal_url = f"https://bharatbazaro.com/deal/{asin}.html"

        post_epoch = d.get("posted_at_epoch") or d.get("updated_at_epoch")
        if not post_epoch or not isinstance(post_epoch, (int, float)):
            try:
                raw_up = d.get("updated_at")
                if raw_up and isinstance(raw_up, (int, float)):
                    post_epoch = float(raw_up)
                elif raw_up and isinstance(raw_up, str):
                    post_epoch = datetime.fromisoformat(raw_up.replace("Z", "+00:00")).timestamp()
                else:
                    post_epoch = time.time()
            except Exception:
                post_epoch = time.time()
        item_pub_date = datetime.fromtimestamp(post_epoch, tz=timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")

        coupon_note = f" (Includes {d['coupon_text']})" if d.get("coupon_text") else ""
        rss_fresh = price_is_fresh(d)
        item_title = f"{title}{coupon_note}"

        coupon_p = f"<p>🎟️ <strong>Coupon Trick:</strong> {html_lib.escape(str(d.get('coupon_text')))}</p>" if d.get('coupon_text') else ""
        description_content = (
            f"<p><strong>{html_lib.escape(title)}</strong></p>"
            + (
                f"<p>⚡ <strong>Price:</strong> ₹{eff_price:,} (MRP: ₹{mrp:,}, {disc}% OFF) as of {price_asof_label(price_epoch(d))}. {PRICE_NOTE}</p>"
                if rss_fresh else "<p>⚡ Check the current price on Amazon.</p>"
            )
            +
            f"{coupon_p}"
            f"<p><a href='{aff_url}' target='_blank' rel='sponsored nofollow noopener'>🛒 <strong>Grab Deal on Amazon.in</strong></a> | "
            f"<a href='{deal_url}'>📈 <strong>View Price History on BharatBazaro</strong></a></p>"
        )

        item_xml = f'''    <item>
      <title>{html_lib.escape(item_title)}</title>
      <link>{deal_url}</link>
      <guid isPermaLink="true">{deal_url}</guid>
      <pubDate>{item_pub_date}</pubDate>
      <description><![CDATA[{description_content}]]></description>{media_tag}
    </item>'''
        items_xml.append(item_xml)

    items_block = "\n".join(items_xml)
    rss_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>BharatBazaro — Live Amazon India Loot Deals, Price Drops &amp; Hidden Coupons</title>
    <link>https://bharatbazaro.com/</link>
    <description>Autonomous 24/7 radar tracking screaming price drops, 80% off loot errors, and stackable coupons on Amazon India.</description>
    <language>en-in</language>
    <lastBuildDate>{now_rfc822}</lastBuildDate>
    <atom:link href="https://bharatbazaro.com/feed.xml" rel="self" type="application/rss+xml" />
    <image>
      <url>https://bharatbazaro.com/icon-512.png</url>
      <title>BharatBazaro</title>
      <link>https://bharatbazaro.com/</link>
    </image>
{items_block}
  </channel>
</rss>
'''
    feed_path.write_text(rss_content, encoding="utf-8")
    logger.info(f"Generated RSS 2.0 media feed with {len(items_xml)} items at {feed_path}")
    return feed_path


def _sitemap_loc_exists(root_dir: Path, loc: str) -> bool:
    """Verify every sitemap <loc> resolves to an existing static HTML file on disk."""
    prefix = "https://bharatbazaro.com/"
    if not loc.startswith(prefix):
        return False
    rel = loc[len(prefix):]
    if rel == "":
        return (root_dir / "index.html").exists()
    return (root_dir / rel).is_file()


def _sitemap_file_lastmod(root_dir: Path, loc: str, fallback: str) -> str:
    """Return genuine per-file UTC YYYY-MM-DD mtime for a sitemap URL."""
    prefix = "https://bharatbazaro.com/"
    if not loc.startswith(prefix):
        return fallback
    rel = loc[len(prefix):]
    target = (root_dir / "index.html") if rel == "" else (root_dir / rel)
    try:
        return datetime.fromtimestamp(target.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
    except OSError:
        return fallback


def _html_is_noindex(path: Path) -> bool:
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:4096]
        return bool(re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', head, re.I))
    except OSError:
        return True


def update_sitemap_xml(
    root_dir: Path,
    deal_asins: Optional[List[str]] = None,
    extra_urls: Optional[List[str]] = None,
    max_deal_urls: int = 60,
):
    """
    Build a high-signal sitemap.xml where:
    - Every <loc> matches an exact indexable static .html file on disk and self-canonical URL
    - Zero duplicate collection URLs, zero noindex pages, zero dummy ASINs
    - Genuine per-file <lastmod> timestamps (from file mtime)
    """
    sitemap_path = root_dir / "sitemap.xml"
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    candidate_urls = [
        # 1. Home
        ("https://bharatbazaro.com/", today, "hourly", "1.0"),
        # 2. Category Pages
        ("https://bharatbazaro.com/deals.html", today, "hourly", "0.9"),
        ("https://bharatbazaro.com/electronics.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/home.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/fashion.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/grocery.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/beauty.html", today, "daily", "0.9"),
        # 3. High-Intent Price Stores & Coupon Hub (exact canonical .html, non-duplicate)
        ("https://bharatbazaro.com/under-99.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/under-199.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/under-299.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/under-499.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/under-999.html", today, "daily", "0.9"),
        ("https://bharatbazaro.com/coupons.html", today, "hourly", "0.9"),
        ("https://bharatbazaro.com/credit-cards.html", today, "weekly", "0.85"),
        # 4. E-E-A-T Trust & Legal Pages
        ("https://bharatbazaro.com/about.html", today, "monthly", "0.6"),
        ("https://bharatbazaro.com/editorial-policy.html", today, "monthly", "0.6"),
        ("https://bharatbazaro.com/affiliate-disclosure.html", today, "monthly", "0.6"),
        ("https://bharatbazaro.com/contact.html", today, "monthly", "0.6"),
        ("https://bharatbazaro.com/privacy-policy.html", today, "monthly", "0.5"),
        ("https://bharatbazaro.com/terms-of-service.html", today, "monthly", "0.5"),
    ]

    # Auto-discover all indexable guides, tools, comparison hubs, festival sales, and brand hubs
    for sub_dir, freq, prio in (
        ("guides", "weekly", "0.8"),
        ("tools", "monthly", "0.85"),
        ("compare", "weekly", "0.85"),
        ("sales", "daily", "0.95"),
        ("brand", "daily", "0.8"),
    ):
        dpath = root_dir / sub_dir
        if dpath.is_dir():
            for f in sorted(dpath.glob("*.html")):
                if not _html_is_noindex(f):
                    candidate_urls.append((f"https://bharatbazaro.com/{sub_dir}/{f.name}", today, freq, prio))

    for extra in extra_urls or []:
        if extra:
            prio = "0.95" if "/sales/" in extra else "0.85"
            candidate_urls.append((extra, today, "daily", prio))

    # 5. All Indexable Programmatic Deal Pages (ordered, zero dummy ASINs, zero noindex)
    ordered_asins: List[str] = []
    seen_asins = set()

    def _add_asin(raw_asin: Any):
        clean = str(raw_asin or "").replace("amz-", "").replace("amazon:", "").strip().upper()
        if not _is_valid_amazon_asin(clean) or clean in seen_asins:
            return
        deal_file = root_dir / "deal" / f"{clean}.html"
        if not deal_file.is_file() or _html_is_noindex(deal_file):
            return
        seen_asins.add(clean)
        ordered_asins.append(clean)

    for asin in (deal_asins or []):
        _add_asin(asin)
        if len(ordered_asins) >= max_deal_urls:
            break

    if len(ordered_asins) < max_deal_urls:
        json_path = root_dir / "data" / "live_deals.json"
        if json_path.exists():
            try:
                live_deals = json.loads(json_path.read_text(encoding="utf-8"))
                for d in select_sitemap_top_deals(live_deals, limit=max_deal_urls):
                    _add_asin(d.get("asin") or d.get("id") or d.get("canonical_id"))
                    if len(ordered_asins) >= max_deal_urls:
                        break
            except Exception:
                pass

    deal_dir = root_dir / "deal"
    if len(ordered_asins) < max_deal_urls and deal_dir.is_dir():
        for f in sorted(deal_dir.glob("*.html")):
            _add_asin(f.stem)
            if len(ordered_asins) >= max_deal_urls:
                break

    for asin in ordered_asins[:max_deal_urls]:
        candidate_urls.append((f"https://bharatbazaro.com/deal/{asin}.html", today, "daily", "0.8"))

    # Deduplicate and strictly verify each <loc> exists on disk and is indexable
    urls = []
    seen_locs = set()
    for loc, _fallback_lm, freq, prio in candidate_urls:
        if loc in seen_locs:
            continue
        if not _sitemap_loc_exists(root_dir, loc):
            logger.warning(f"Skipping non-existent sitemap URL: {loc}")
            continue
        rel = loc[len("https://bharatbazaro.com/"):]
        target_p = (root_dir / "index.html") if rel == "" else (root_dir / rel)
        if _html_is_noindex(target_p):
            continue
        seen_locs.add(loc)
        urls.append((loc, _sitemap_file_lastmod(root_dir, loc, today), freq, prio))

    url_blocks = []
    for loc, lastmod, freq, prio in urls:
        url_blocks.append(f'''  <url>
    <loc>{loc}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>''')

    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(url_blocks)}
</urlset>
'''
    sitemap_path.write_text(xml, encoding="utf-8")
    logger.info(f"Updated {sitemap_path} with {len(urls)} verified, crawl-optimized URLs.")


def _strip_hidden_fresh_blocks(html_text: str) -> str:
    """Remove <div class="... bb-fresh-only" hidden ...>...</div> blocks entirely
    (used when a price is stale at render time, so no old price stays in the source)."""
    marker = re.compile(r'<div class="[^"]*\bbb-fresh-only\b[^"]*" hidden[^>]*>')
    while True:
        m = marker.search(html_text)
        if not m:
            return html_text
        depth, pos = 1, m.end()
        tag_re = re.compile(r'<div\b|</div>')
        while depth and pos < len(html_text):
            t = tag_re.search(html_text, pos)
            if not t:
                return html_text
            depth += 1 if t.group(0).startswith('<div') else -1
            pos = t.end()
        html_text = html_text[:m.start()] + html_text[pos:]


def _orphan_deal_from_page(html_text: str, asin: str) -> Optional[Dict[str, Any]]:
    """Rebuild a minimal deal dict from an old /deal/ page's JSON-LD (no price time)."""
    product = None
    category = ""
    for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html_text, re.S):
        try:
            data = json.loads(blk)
        except Exception:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for n in nodes:
            if not isinstance(n, dict):
                continue
            if n.get("@type") == "Product":
                product = n
            elif n.get("@type") == "BreadcrumbList":
                items = n.get("itemListElement") or []
                if len(items) >= 3 and isinstance(items[1], dict):
                    category = str(items[1].get("name") or "")
    if not product:
        return None
    offers = product.get("offers") if isinstance(product.get("offers"), dict) else {}
    try:
        price = float(offers.get("price") or 0)
    except (TypeError, ValueError):
        price = 0.0
    if price <= 0:
        # Already re-rendered page: the last recorded price lives in data-bb-ref-price.
        m_ref = re.search(r'data-bb-ref-price="(\d+(?:\.\d+)?)"', html_text)
        price = float(m_ref.group(1)) if m_ref else 0.0
    if price <= 0:
        return None
    brand = product.get("brand")
    brand_name = brand.get("name") if isinstance(brand, dict) else str(brand or "")
    image = product.get("image")
    if isinstance(image, list):
        image = image[0] if image else ""
    return {
        "asin": asin,
        "title": str(product.get("name") or f"Amazon Deal {asin}"),
        "brand": brand_name,
        "category": category or "Amazon India",
        "image_url": str(image or ""),
        # Never shown: there is no time at which this price was read on Amazon.
        "effective_price": price,
        "mrp": 0,
        "mrp_verified": False,
        "rating_verified": False,
        "affiliate_url": f"https://www.amazon.in/dp/{asin}?tag={_primary_tag(asin)}&linkCode=ll1&ascsubtag=bb-seo",
    }


def rerender_orphan_deal_pages(
    deal_dir: Path,
    generated_asins: set,
    live_deals: List[Dict[str, Any]],
    stats: Dict[str, Any],
) -> int:
    """Re-render /deal/*.html pages that are not in the live feed (no file deletions)."""
    related = sorted(live_deals, key=visitor_rank, reverse=True)[:12]
    count = 0
    for page in sorted(deal_dir.glob("*.html")):
        asin = page.stem.upper()
        if asin in generated_asins:
            continue
        try:
            old_html = page.read_text(encoding="utf-8")
        except Exception:
            continue
        if (
            'data-bb-orphan="2"' in old_html
            and 'bb-fresh-only" hidden' not in old_html
            and '"reviewRating"' not in old_html
            and '<html lang="en-IN"' in old_html
            and 'bb-ssr-disclosure' in old_html
            and 'noindex' in old_html[:2500].lower()
        ):
            continue  # already re-rendered as noindex orphan with clean schema & disclosure
        deal = _orphan_deal_from_page(old_html, asin)
        if not deal:
            if 'noindex' not in old_html[:2500].lower():
                patched = re.sub(
                    r'<meta[^>]+name=["\']robots["\'][^>]*>',
                    '<meta name="robots" content="noindex, follow">',
                    old_html,
                    count=1,
                    flags=re.I,
                )
                if patched == old_html and "</head>" in patched:
                    patched = patched.replace("</head>", '  <meta name="robots" content="noindex, follow">\n</head>', 1)
                page.write_text(patched, encoding="utf-8")
                count += 1
            continue
        new_html = render_product_page_html(deal, related, stats, is_indexable=False)
        ref_price = int(round(float(deal.get("effective_price") or 0)))
        new_html = new_html.replace("<body>", f'<body data-bb-orphan="2" data-bb-ref-price="{ref_price}">', 1)
        page.write_text(new_html, encoding="utf-8")
        count += 1
    return count


def pre_render_all_pages(
    deals: List[Dict[str, Any]],
    stats: Dict[str, Any],
    root_dir: Optional[Path] = None,
    campaigns: Optional[List[Dict[str, Any]]] = None,
):
    """
    Pre-render static deal cards and rich schema across:
    1. Brand hubs and today's Discover digest (active brands only in sitemap)
    2. index.html, category pages, price stores & curated collections (with full internal link hub)
    3. Programmatic individual product pages in /deal/{asin}.html
    4. Evergreen buying guides, RSS 2.0 feed, and crawl-budget-optimized sitemap.xml
    """
    if root_dir is None:
        root_dir = Path(__file__).resolve().parent.parent

    base_index_path = root_dir / "index.html"
    if not base_index_path.exists():
        logger.warning(f"Base index.html not found at {base_index_path}")
        return

    base_html = base_index_path.read_text(encoding="utf-8")
    resolved_campaigns = campaigns if campaigns is not None else load_cuelinks_campaigns(root_dir)

    # 1. Generate festival sale hubs, brand hubs & today's daily digest first so index.html links all of them
    extra_urls: List[str] = []
    active_brands: List[Dict[str, Any]] = []
    try:
        from dealbot.festival_pages import generate_festival_hub_pages
        extra_urls.extend(generate_festival_hub_pages(deals, root_dir))
    except Exception as e:
        logger.error(f"Failed to generate festival hub pages: {e}", exc_info=True)

    try:
        from dealbot.seo_pages import generate_brand_and_daily_pages, get_active_brands
        extra_urls.extend(generate_brand_and_daily_pages(deals, root_dir))
        active_brands = get_active_brands(deals)
    except Exception as e:
        logger.error(f"Failed to generate brand/daily pages: {e}", exc_info=True)

    # 1b. Generate High-Commission Comparison Hubs & E-E-A-T Trust Pages
    try:
        from dealbot.comparison_pages import generate_comparison_pages
        extra_urls.extend(generate_comparison_pages(deals, root_dir))
    except Exception as e:
        logger.error(f"Failed to generate comparison pages: {e}", exc_info=True)

    try:
        from dealbot.trust_pages import generate_trust_pages
        extra_urls.extend(generate_trust_pages(root_dir))
    except Exception as e:
        logger.error(f"Failed to generate E-E-A-T trust pages: {e}", exc_info=True)

    # 1c. Generate standalone Credit Cards Hub (/credit-cards.html)
    try:
        from dealbot.partner_promos import generate_credit_cards_page
        extra_urls.append(generate_credit_cards_page(root_dir))
    except Exception as e:
        logger.error(f"Failed to generate credit-cards.html: {e}", exc_info=True)

    # 2. Pre-render core landing pages (Home + Categories + Price Stores + Collections)
    for page_cfg in PAGE_CONFIGS:
        try:
            page_deals = filter_deals_for_page(page_cfg, deals)
            page_html = generate_page_html(
                base_html,
                page_cfg,
                page_deals,
                deals,
                stats,
                campaigns=resolved_campaigns,
                active_brands=active_brands,
            )
            dest_file = root_dir / page_cfg["filename"]
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            dest_file.write_text(page_html, encoding="utf-8")
            logger.info(f"Pre-rendered {len(page_deals)} deals into {dest_file} ({page_cfg['title'][:35]}...)")
        except Exception as e:
            logger.error(f"Failed to pre-render {page_cfg['filename']}: {e}", exc_info=True)

    # 3. Pre-render individual product pages (/deal/{asin}.html)
    # Compute Top 60 high-converting ASINs first so non-top-60/expired pages get noindex, follow
    # (prevents Google Search Console "Discovered - currently not indexed" crawl-budget dilution)
    top_sitemap_asins = [
        str(d.get("asin") or "").strip().upper()
        for d in select_sitemap_top_deals(deals, limit=60)
    ]
    top_sitemap_asin_set = set(top_sitemap_asins)

    deal_dir = root_dir / "deal"
    deal_dir.mkdir(parents=True, exist_ok=True)
    generated_asins = []

    for d in deals:
        asin = str(d.get("asin") or "").strip().upper()
        if not _is_valid_amazon_asin(asin):
            continue
        try:
            related = [x for x in deals if str(x.get("asin") or "").strip().upper() != asin]
            related = sorted(related, key=visitor_rank, reverse=True)[:12]
            prod_html = render_product_page_html(
                d,
                related,
                stats,
                is_indexable=(asin in top_sitemap_asin_set),
            )
            prod_dest = deal_dir / f"{asin}.html"
            prod_dest.write_text(prod_html, encoding="utf-8")
            generated_asins.append(asin)
        except Exception as e:
            logger.error(f"Failed to pre-render product page for {asin}: {e}", exc_info=True)

    # Deal pages whose ASIN left the live feed are never re-rendered by the loop
    # above, so they kept an old scraped price forever. Re-render them from
    # their own JSON-LD without a fetch time -> "Check price on Amazon" only.
    try:
        refreshed = rerender_orphan_deal_pages(deal_dir, set(generated_asins), deals, stats)
        logger.info(f"Re-rendered {refreshed} orphan deal pages without stale prices")
    except Exception as e:
        logger.error(f"Failed to re-render orphan deal pages: {e}", exc_info=True)

    logger.info(
        f"Generated {len(generated_asins)} programmatic product pages in {deal_dir} "
        f"({len(top_sitemap_asin_set)} indexable, {max(0, len(generated_asins) - len(top_sitemap_asin_set))} noindex)"
    )

    # 3b. Generate 5 Evergreen SEO Buying Guides
    try:
        from dealbot.guides_engine import generate_all_guides
        generate_all_guides(deals, root_dir)
    except Exception as e:
        logger.error(f"Failed to generate buying guides: {e}", exc_info=True)

    # 3c. Generate hub indexes, interactive savings calculators & 2027 evergreen guides
    try:
        from dealbot.seo_hubs_2027 import generate_seo_hubs_2027
        extra_urls.extend(generate_seo_hubs_2027(root_dir))
    except ImportError:
        pass
    except Exception as e:
        logger.error(f"Failed to generate SEO hubs 2027: {e}", exc_info=True)

    # 4. Generate RSS 2.0 Feed (feed.xml)
    try:
        generate_rss_feed(deals, root_dir)
    except Exception as e:
        logger.error(f"Failed to generate feed.xml: {e}", exc_info=True)

    # 5. Update crawl-optimized sitemap.xml using Top 60 conversion-ranked deals
    try:
        update_sitemap_xml(root_dir, top_sitemap_asins, extra_urls)
    except Exception as e:
        logger.error(f"Failed to update sitemap.xml: {e}", exc_info=True)

    # 6. Run SEO Promotion (IndexNow, llms.txt, robots.txt, promo pack)
    try:
        from scripts.seo_promoter import run_seo_promotion
        run_seo_promotion(root_dir, deals)
    except Exception as e:
        logger.error(f"Failed to run SEO promotion: {e}", exc_info=True)

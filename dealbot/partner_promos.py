"""Modular Credit Cards & Sponsored Partner Spotlight renderer for BharatBazaro.

Renders:
1. Inline expandable Credit Cards panel right inside `.card-discount-section`
   (alongside Amazon Pay ICICI 5% toggle): Amazon Pay ICICI, HDFC, SBI, Axis,
   Bank of Baroda (BOBCARD), and Scapia.
2. Native Sponsored Partner Spotlight (`#bbFeaturedAdsStrip`):
   BigRock (Domains & Hosting), boAt (Audio & Wearables),
   World of Warships (Free-to-Play PC Game), Pepperfry (Furniture & Home),
   and Firstcry (Baby & Kids).
3. Standalone `/credit-cards.html` landing page with full comparison table,
   BigRock creator promo card, disclosures, and single `cuelinks_loader.js` snippet.

All external affiliate links carry `cid=343988`, `rel="sponsored nofollow noopener"`,
`target="_blank"`, and `data-bb-cuelinks="1"` with clear `#ad` disclosure.
"""
from __future__ import annotations

import html as html_lib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

BIGROCK_LINK = "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fwww.bigrock.in"
BOAT_LINK = "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fwww.boat-lifestyle.com%2F"
WARSHIPS_LINK = (
    "https://linksredirect.com/?cid=343988&source=linkkit&url="
    "https%3A%2F%2Fpromo.worldofwarships.asia%2Fglows-34505%2Fasia-en%2F"
)
PEPPERFRY_LINK = "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_store_pepperfry_4406&url=https%3A%2F%2Fwww.pepperfry.com%2F"
FIRSTCRY_LINK = "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_store_firstcry_4407&url=https%3A%2F%2Fwww.firstcry.com%2F"

DEFAULT_CREDIT_CARDS: List[Dict[str, Any]] = [
    {
        "id": "amazon-pay-icici",
        "name": "Amazon Pay ICICI Card",
        "issuer": "ICICI Bank",
        "badge": "5% Flat Cashback",
        "tag": "Amazon Shopping",
        "accent": "#10b981",
        "icon": "💳",
        "highlight": "5% unlimited cashback on Amazon.in for Prime members (3% non-Prime). Toggle above to preview net prices on every deal.",
        "action_label": "Apply 5% Preview",
        "type": "site_toggle",
        "tracking_url": "",
    },
    {
        "id": "hdfc-credit-cards",
        "name": "HDFC Bank Credit Cards",
        "issuer": "HDFC Bank",
        "badge": "Sale Instant Discounts",
        "tag": "Shopping & Rewards",
        "accent": "#38bdf8",
        "icon": "🏦",
        "highlight": "Popular for 10% instant bank discounts during Amazon & festive sales, SmartBuy vouchers, and dining/travel rewards.",
        "action_label": "Apply HDFC Card",
        "type": "affiliate",
        "tracking_url": "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fapplyonline.hdfc.bank.in%2Fcards%2Fcredit-cards.html%23nbb",
    },
    {
        "id": "sbi-card",
        "name": "SBI Card",
        "issuer": "State Bank of India",
        "badge": "Cashback & Festival Sales",
        "tag": "Online Spends",
        "accent": "#60a5fa",
        "icon": "🔷",
        "highlight": "Widely accepted for Amazon Great Indian Festival 10% instant discounts plus everyday online cashback card options.",
        "action_label": "Apply SBI Card",
        "type": "affiliate",
        "tracking_url": "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fwww.sbicard.com%2Fcorecards%2F",
    },
    {
        "id": "axis-bank-card",
        "name": "Axis Bank Credit Card",
        "issuer": "Axis Bank",
        "badge": "Instant Offers & Rewards",
        "tag": "Everyday & EMI",
        "accent": "#f43f5e",
        "icon": "❤️",
        "highlight": "Strong partner bank offers on electronics, no-cost EMI deals, dining discounts, and digital onboarding.",
        "action_label": "Apply Axis Card",
        "type": "affiliate",
        "tracking_url": "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fweb.axis.bank.in%2FDigitalChannel%2FWebForm%2F",
    },
    {
        "id": "bob-credit-card",
        "name": "Bank of Baroda Card",
        "issuer": "BOBCARD",
        "badge": "Lifetime Free Options",
        "tag": "Value & Cashback",
        "accent": "#fb923c",
        "icon": "🟠",
        "highlight": "Quick digital application for BOBCARD credit cards with festive instant discounts and reward points on essentials.",
        "action_label": "Apply BoB Card",
        "type": "affiliate",
        "tracking_url": "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fmycard.bobcard.tech%2F",
    },
    {
        "id": "scapia-credit-card",
        "name": "Scapia Credit Card",
        "issuer": "Federal Bank × Scapia",
        "badge": "Zero Forex Markup",
        "tag": "Travel & International",
        "accent": "#a78bfa",
        "icon": "✈️",
        "highlight": "Zero forex markup on international spends, Scapia coins on everyday purchases, and travel reward perks.",
        "action_label": "Apply Scapia Card",
        "type": "affiliate",
        "tracking_url": "https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fapply.scapia.cards%2Flanding_page",
    },
]

FEATURED_PARTNER_PROMOS: List[Dict[str, str]] = [
    {
        "id": "bigrock",
        "name": "BigRock",
        "kicker": "Domains & Web Hosting",
        "icon": "🌐",
        "tagline": "Launch a blog, store, or side project with .com & .in domains, SSL, and reliable web hosting.",
        "cta": "Explore BigRock →",
        "accent": "#38bdf8",
        "url": BIGROCK_LINK,
    },
    {
        "id": "boat",
        "name": "boAt Official Store",
        "kicker": "Audio & Smartwatches",
        "icon": "🎧",
        "tagline": "Shop Airdopes, wireless headphones, smartwatches, and soundbars straight from boAt Lifestyle.",
        "cta": "Shop boAt →",
        "accent": "#f43f5e",
        "url": BOAT_LINK,
    },
    {
        "id": "world-of-warships",
        "name": "World of Warships",
        "kicker": "Free-to-Play PC Game",
        "icon": "⚓",
        "tagline": "Command historic naval fleets in tactical 12v12 battles. Free to download & play on PC.",
        "cta": "Play Free Now →",
        "accent": "#fbbf24",
        "url": WARSHIPS_LINK,
    },
    {
        "id": "pepperfry",
        "name": "Pepperfry",
        "kicker": "Furniture & Home Decor",
        "icon": "🛋️",
        "tagline": "Upgrade your home with sofas, ergonomic chairs, study desks, lighting, and decor across India.",
        "cta": "Browse Pepperfry →",
        "accent": "#fb923c",
        "url": PEPPERFRY_LINK,
    },
    {
        "id": "firstcry",
        "name": "Firstcry",
        "kicker": "Baby & Kids Essentials",
        "icon": "🧸",
        "tagline": "Everyday deals on diapers, baby gear, kids clothing, toys, and maternity essentials.",
        "cta": "Shop Firstcry →",
        "accent": "#34d399",
        "url": FIRSTCRY_LINK,
    },
]


def load_credit_cards(root_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    base = root_dir or Path(__file__).resolve().parent.parent
    cfg = base / "data" / "credit_cards.json"
    if cfg.exists():
        try:
            raw = json.loads(cfg.read_text(encoding="utf-8"))
            if isinstance(raw, list) and raw:
                return [c for c in raw if isinstance(c, dict)]
        except Exception:
            pass
    return list(DEFAULT_CREDIT_CARDS)


def render_credit_card_items_html(cards: List[Dict[str, Any]], context: str = "drawer") -> str:
    """Render responsive credit card tiles used inside both the inline drawer and /credit-cards.html."""
    items: List[str] = []
    for c in cards:
        cid = html_lib.escape(str(c.get("id") or "card"))
        name = html_lib.escape(str(c.get("name") or "Credit Card"))
        issuer = html_lib.escape(str(c.get("issuer") or ""))
        badge = html_lib.escape(str(c.get("badge") or "Card Offer"))
        tag = html_lib.escape(str(c.get("tag") or "Credit Card"))
        icon = html_lib.escape(str(c.get("icon") or "💳"))
        highlight = html_lib.escape(str(c.get("highlight") or ""))
        action_label = html_lib.escape(str(c.get("action_label") or "Apply Now"))
        accent = html_lib.escape(str(c.get("accent") or "#10b981"))
        card_type = str(c.get("type") or "affiliate")
        url = str(c.get("tracking_url") or "").strip()

        if card_type == "site_toggle" or not url:
            if context == "page":
                action_html = (
                    f'<a href="/#btnPriceModeCard" class="bb-cc-cta" style="--cc-accent:{accent};">'
                    'Preview 5% on Deals →</a>'
                )
            else:
                action_html = (
                    f'<button type="button" class="bb-cc-cta bb-cc-toggle-icici" '
                    f'data-action="activate-icici" style="--cc-accent:{accent};">'
                    f'{action_label}</button>'
                )
        else:
            action_html = (
                f'<a href="{html_lib.escape(url)}" target="_blank" '
                f'rel="sponsored nofollow noopener" data-bb-cuelinks="1" '
                f'class="bb-cc-cta" style="--cc-accent:{accent};">'
                f'{action_label} ↗</a>'
            )

        items.append(
            f'<article class="bb-cc-card" data-card-id="{cid}" style="--cc-accent:{accent};">'
            f'  <div class="bb-cc-card-top">'
            f'    <span class="bb-cc-icon" aria-hidden="true">{icon}</span>'
            f'    <div class="bb-cc-meta">'
            f'      <div class="bb-cc-issuer">{issuer}</div>'
            f'      <h3 class="bb-cc-name">{name}</h3>'
            f'    </div>'
            f'  </div>'
            f'  <div class="bb-cc-badges">'
            f'    <span class="bb-cc-badge">{badge}</span>'
            f'    <span class="bb-cc-tag">{tag}</span>'
            f'  </div>'
            f'  <p class="bb-cc-desc">{highlight}</p>'
            f'  <div class="bb-cc-footer">{action_html}</div>'
            f'</article>'
        )
    return "\n".join(items)


def render_credit_cards_drawer_controls_html() -> str:
    """Render compact toggle & hub link right beside the Amazon Pay ICICI button."""
    return (
        '<button type="button" class="card-mode-btn bb-cc-drawer-btn" '
        'id="btnToggleCreditCards" aria-expanded="false" aria-controls="bbCreditCardsPanel">'
        '<span>🏦 Credit Cards (6)</span>'
        '<span class="cc-toggle-caret" aria-hidden="true">▾</span>'
        '</button>\n'
        '            <a href="/credit-cards.html" class="card-mode-btn bb-cc-page-link">'
        'Compare Cards →</a>'
    )


def render_credit_cards_panel_html(root_dir: Optional[Path] = None) -> str:
    """Render the expandable Credit Cards panel placed inside `.card-discount-section`."""
    cards = load_credit_cards(root_dir)
    cards_html = render_credit_card_items_html(cards, context="drawer")
    return (
        '<div id="bbCreditCardsPanel" class="bb-cc-panel" hidden>\n'
        '          <div class="bb-cc-panel-head">\n'
        '            <div>\n'
        '              <h2 class="bb-cc-panel-title">💳 Popular Credit Cards for Shopping &amp; Travel</h2>\n'
        '              <p class="bb-cc-panel-sub">Stack instant bank discounts &amp; cashback with verified BharatBazaro deals.</p>\n'
        '            </div>\n'
        '            <a href="/credit-cards.html" class="bb-cc-all-link">Full Comparison →</a>\n'
        '          </div>\n'
        f'          <div class="bb-cc-grid">\n{cards_html}\n          </div>\n'
        '          <p class="bb-cc-disclosure">#ad Affiliate disclosure: Some bank card links above are affiliate partner links. '
        'We may earn a referral commission at no extra cost to you. Approval, fees, and cashback terms are set by each bank.</p>\n'
        '        </div>'
    )


def render_featured_partner_ads_html() -> str:
    """Render native Sponsored Partner Spotlight cards (BigRock, boAt, World of Warships, Pepperfry, Firstcry)."""
    cards: List[str] = []
    for p in FEATURED_PARTNER_PROMOS:
        cards.append(
            f'<a href="{html_lib.escape(p["url"])}" target="_blank" '
            f'rel="sponsored nofollow noopener" data-bb-cuelinks="1" '
            f'class="bb-ad-card" data-promo-id="{html_lib.escape(p["id"])}" '
            f'style="--ad-accent:{html_lib.escape(p["accent"])};">'
            f'  <div class="bb-ad-card-head">'
            f'    <span class="bb-ad-icon" aria-hidden="true">{html_lib.escape(p["icon"])}</span>'
            f'    <span class="bb-ad-label">#ad · {html_lib.escape(p["kicker"])}</span>'
            f'  </div>'
            f'  <h3 class="bb-ad-title">{html_lib.escape(p["name"])}</h3>'
            f'  <p class="bb-ad-desc">{html_lib.escape(p["tagline"])}</p>'
            f'  <span class="bb-ad-cta">{html_lib.escape(p["cta"])}</span>'
            f'</a>'
        )

    verified_offer_links = [
        (
            "Tata CLiQ Offers",
            "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_offer_tatacliq_4401&url=https%3A%2F%2Fwww.tatacliq.com%2Foffers",
        ),
        (
            "boAt Earbuds",
            "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_offer_boat_tws_4405&url=https%3A%2F%2Fwww.boat-lifestyle.com%2Fcollections%2Ftrue-wireless-earbuds",
        ),
        (
            "Firstcry Offers",
            "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_offer_firstcry_4407&url=https%3A%2F%2Fwww.firstcry.com%2Foffers",
        ),
        (
            "OPPO India Store",
            "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_offer_oppo_4402&url=https%3A%2F%2Fwww.oppo.com%2Fin%2Fstore%2F",
        ),
    ]
    quick_chips = "".join(
        f'<a href="{html_lib.escape(u)}" target="_blank" '
        f'rel="sponsored nofollow noopener" data-bb-cuelinks="1" '
        f'style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border-radius:8px;'
        f'background:rgba(30,41,59,0.8);border:1px solid rgba(148,163,184,0.24);'
        f'color:#e2e8f0;font-size:0.82rem;font-weight:600;text-decoration:none;">'
        f'{html_lib.escape(lbl)} ↗</a>'
        for lbl, u in verified_offer_links
    )

    return (
        '<section class="bb-featured-ads" id="bbFeaturedAdsStrip" aria-label="Featured Partner Offers">\n'
        '  <div class="bb-featured-ads-head">\n'
        '    <h2 class="bb-featured-ads-title">✨ Featured Partner Offers &amp; Sponsored Picks</h2>\n'
        '    <span class="bb-featured-ads-note">#ad Partner links · No extra cost to you</span>\n'
        '  </div>\n'
        f'  <div class="bb-featured-ads-grid">\n{"".join(cards)}\n  </div>\n'
        f'  <div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:12px;">'
        f'<span style="font-size:0.78rem;color:#94a3b8;font-weight:600;">More live partner offers:</span>'
        f'{quick_chips}</div>\n'
        '</section>'
    )


def generate_credit_cards_page(root_dir: Path) -> str:
    """Generate standalone /credit-cards.html with all 6 credit cards, BigRock & gaming partner spotlight."""
    from dealbot.ssg_engine import analytics_tags, cuelinks_tags

    cards = load_credit_cards(root_dir)
    cards_html = render_credit_card_items_html(cards, context="page")
    today_human = datetime.now(timezone.utc).strftime("%d %B %Y")
    canonical = "https://bharatbazaro.com/credit-cards.html"
    schema_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "WebPage",
                    "name": "Best Shopping Credit Cards India 2027 | BharatBazaro",
                    "url": canonical,
                    "description": "Compare top Indian credit cards for shopping cashback, 10% festive bank offers & zero-forex travel: ICICI, HDFC, SBI, Axis, BoB & Scapia.",
                    "inLanguage": "en-IN",
                    "publisher": {"@type": "Organization", "name": "BharatBazaro", "url": "https://bharatbazaro.com/"},
                },
                {
                    "@type": "BreadcrumbList",
                    "itemListElement": [
                        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://bharatbazaro.com/"},
                        {"@type": "ListItem", "position": 2, "name": "Credit Cards", "item": canonical},
                    ],
                },
                {
                    "@type": "ItemList",
                    "name": "Top Shopping Credit Cards in India (2027)",
                    "itemListElement": [
                        {"@type": "ListItem", "position": idx + 1, "name": str(c.get("name") or c.get("title") or c.get("id"))}
                        for idx, c in enumerate(cards)
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )

    page_html = f"""<!DOCTYPE html>
<html lang="en-IN" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  {analytics_tags()}
  <title>Best Shopping Credit Cards India 2027 | BharatBazaro</title>
  <meta name="description" content="Compare top Indian credit cards for shopping cashback, 10% festive bank offers &amp; zero-forex travel: ICICI, HDFC, SBI, Axis, BoB &amp; Scapia.">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="https://bharatbazaro.com/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="https://bharatbazaro.com/llms.txt">
  <link rel="alternate" type="application/json" title="2027 Indian Festival Sale Calendar JSON" href="https://bharatbazaro.com/data/festival_calendar_2027.json">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_IN">
  <meta property="og:site_name" content="BharatBazaro">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="Best Shopping Credit Cards India 2027 | BharatBazaro">
  <meta property="og:description" content="Compare ICICI, HDFC, SBI, Axis, BoB &amp; Scapia cards for cashback, festive instant discounts &amp; zero-forex travel in India.">
  <meta property="og:image" content="https://bharatbazaro.com/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Best Shopping Credit Cards India 2027 | BharatBazaro">
  <meta name="twitter:description" content="Compare ICICI, HDFC, SBI, Axis, BoB &amp; Scapia cards for cashback, festive instant discounts &amp; zero-forex travel in India.">
  <meta name="twitter:image" content="https://bharatbazaro.com/og-banner.png">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet"></noscript>
  <link rel="stylesheet" href="/style.css">
  <script type="application/ld+json">{schema_ld}</script>
  {__import__('dealbot.ssg_engine', fromlist=['speculation_rules_tag']).speculation_rules_tag()}
</head>
<body class="bb-cards-page">
  <header class="navbar">
    <div class="container nav-inner">
      <a href="/" class="brand-logo" aria-label="BharatBazaro Home">
        <span class="logo-icon">⚡</span>
        <span class="logo-text">Bharat<span class="brand-accent">Bazaro</span></span>
      </a>
      <nav class="bb-cards-nav" aria-label="Primary Navigation">
        <a href="/" class="footer-link">Live Deals</a>
        <a href="/coupons.html" class="footer-link">Coupons</a>
        <a href="/credit-cards.html" class="footer-link" aria-current="page">Credit Cards</a>
        <a href="/electronics.html" class="footer-link">Electronics</a>
      </nav>
    </div>
  </header>
  <div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;text-align:center;font-size:0.78rem;color:#cbd5e1;">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  <main class="container bb-cards-main">
    <section class="bb-cards-hero">
      <div class="bb-cards-eyebrow">Smart Shopping · Updated {today_human}</div>
      <h1 class="bb-cards-h1">Compare &amp; Apply Top Credit Cards in India</h1>
      <p class="bb-cards-lead">Pick the right card to unlock extra 5% Amazon cashback, 10% instant festival discounts, and zero forex markup on travel — all linked directly to official bank application portals.</p>
    </section>

    <section aria-label="Credit Cards Directory">
      <div class="bb-cc-grid bb-cc-grid-page">
{cards_html}
      </div>
      <p class="bb-cc-disclosure">#ad Affiliate disclosure: Some bank card application links above are affiliate partner links. BharatBazaro may earn a referral fee at no additional cost to you. Always review annual fees, eligibility, and terms on the official bank website before applying.</p>
    </section>

    <section class="bb-cards-table-wrap" aria-label="Quick Credit Card Comparison">
      <h2 class="bb-cc-panel-title" style="margin-bottom:12px;">Quick Comparison: Which Card Fits You?</h2>
      <div class="bb-table-scroll">
        <table class="bb-cards-table">
          <thead>
            <tr>
              <th>Card</th>
              <th>Best For</th>
              <th>Key Highlight</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>Amazon Pay ICICI</strong></td><td>Regular Amazon shoppers</td><td>5% unlimited cashback (Prime) / 3% (non-Prime)</td></tr>
            <tr><td><strong>HDFC Bank Credit Cards</strong></td><td>Sale discounts &amp; SmartBuy</td><td>Frequent 10% instant sale offers &amp; reward multipliers</td></tr>
            <tr><td><strong>SBI Card</strong></td><td>Festive sales &amp; online spends</td><td>Amazon Great Indian Festival partner offers &amp; cashback cards</td></tr>
            <tr><td><strong>Axis Bank Credit Card</strong></td><td>Electronics EMI &amp; dining</td><td>Instant partner discounts &amp; no-cost EMI deals</td></tr>
            <tr><td><strong>Bank of Baroda Card</strong></td><td>Budget &amp; lifetime-free options</td><td>Digital onboarding &amp; festive discounts on essentials</td></tr>
            <tr><td><strong>Scapia Credit Card</strong></td><td>Travel &amp; international spends</td><td>Zero forex markup &amp; Scapia travel coins</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {render_featured_partner_ads_html()}
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-links footer-stores" style="display:flex;flex-wrap:wrap;gap:12px;justify-content:center;">
        <a href="/" class="footer-link">Home</a>
        <a href="/deals.html" class="footer-link">Deals</a>
        <a href="/coupons.html" class="footer-link">Coupons</a>
        <a href="/credit-cards.html" class="footer-link">Credit Cards</a>
        <a href="/compare/index.html" class="footer-link">Comparisons</a>
        <a href="/guides/index.html" class="footer-link">Buying Guides</a>
        <a href="/tools/savings-calculators.html" class="footer-link">Calculators</a>
        <a href="/affiliate-disclosure.html" class="footer-link">Affiliate Disclosure</a>
        <a href="/privacy-policy.html" class="footer-link">Privacy Policy</a>
        <a href="/terms-of-service.html" class="footer-link">Terms of Service</a>
      </div>
      <div class="footer-disclosure">
        <p><i>#ad Affiliate Disclosure: As an Amazon Associate I earn from qualifying purchases. BharatBazaro.com also participates in partner affiliate networks (including Cuelinks) and may earn a commission on qualifying card approvals or purchases at no extra cost to you.</i></p>
      </div>
      <div class="footer-bottom">
        <p>&copy; 2026 BharatBazaro.com · All rights reserved.</p>
      </div>
    </div>
  </footer>
  <script defer src="/affiliate_autopilot.js"></script>
  {cuelinks_tags()}
</body>
</html>
"""
    dest = root_dir / "credit-cards.html"
    dest.write_text(page_html, encoding="utf-8")
    return canonical

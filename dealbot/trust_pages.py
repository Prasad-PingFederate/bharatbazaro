"""
BharatBazaro — E-E-A-T Trust & Transparency Pages Generator.
Generates Google Search Quality Rater compliant trust pages:
  - /about.html (Organization + Editorial Lead + Mission)
  - /editorial-policy.html (4-Step Price Verification & Ranking Methodology)
  - /affiliate-disclosure.html (Amazon Associates & ASCI Disclosure)
  - /contact.html (Direct Support, Price-Error Reporting & Corrections)
"""

from __future__ import annotations

import html as html_lib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional


def _cuelinks_tags() -> str:
    # Lazy import: ssg_engine is heavy and may import this module.
    from dealbot.ssg_engine import cuelinks_tags
    return cuelinks_tags()


TELEGRAM_URL = "https://t.me/Flash_Deals_Flipkart_Amazon"
WHATSAPP_URL = "https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2"
X_URL = "https://x.com/PrasadDammai"
REDDIT_URL = "https://www.reddit.com/r/Indiashopping/"
SUPPORT_EMAIL = "prasadpc2512@gmail.com"


def _get_analytics_tags() -> str:
    try:
        from dealbot.ssg_engine import analytics_tags
        return analytics_tags()
    except Exception:
        return ""


def _render_trust_shell(
    *,
    filename: str,
    title: str,
    description: str,
    eyebrow: str,
    h1: str,
    lead: str,
    body_html: str,
    schema_type: str,
    extra_schema: Optional[Dict] = None,
) -> str:
    canonical = f"https://bharatbazaro.com/{filename}"
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_human = datetime.now(timezone.utc).strftime("%d %B %Y")

    page_ld = {
        "@type": schema_type,
        "@id": f"{canonical}#webpage",
        "url": canonical,
        "name": title,
        "description": description,
        "dateModified": today_iso,
        "inLanguage": "en-IN",
        "isPartOf": {"@id": "https://bharatbazaro.com/#website"},
    }
    if extra_schema:
        page_ld.update(extra_schema)

    schema_graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": "https://bharatbazaro.com/#organization",
                "name": "BharatBazaro",
                "url": "https://bharatbazaro.com/",
                "logo": "https://bharatbazaro.com/icon-512.png",
                "email": SUPPORT_EMAIL,
                "areaServed": "IN",
                "sameAs": [TELEGRAM_URL, X_URL, REDDIT_URL],
                "founder": {
                    "@type": "Person",
                    "name": "Prasad D.",
                    "jobTitle": "Founder & Lead Deal Editor",
                    "worksFor": {"@id": "https://bharatbazaro.com/#organization"},
                },
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://bharatbazaro.com/"},
                    {"@type": "ListItem", "position": 2, "name": h1, "item": canonical},
                ],
            },
            page_ld,
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="en-IN" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  {_get_analytics_tags()}
  <title>{html_lib.escape(title)}</title>
  <meta name="description" content="{html_lib.escape(description)}">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="https://bharatbazaro.com/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="https://bharatbazaro.com/llms.txt">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_IN">
  <meta property="og:site_name" content="BharatBazaro">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{html_lib.escape(title)}">
  <meta property="og:description" content="{html_lib.escape(description)}">
  <meta property="og:image" content="https://bharatbazaro.com/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(title)}">
  <meta name="twitter:description" content="{html_lib.escape(description)}">
  <meta name="twitter:image" content="https://bharatbazaro.com/og-banner.png">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Outfit:wght@400;500;600;700&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet"></noscript>
  <link rel="stylesheet" href="/style.css">
  <script type="application/ld+json">{json.dumps(schema_graph, ensure_ascii=False)}</script>
  {__import__('dealbot.ssg_engine', fromlist=['speculation_rules_tag']).speculation_rules_tag()}
  <style>
    .trust-wrap {{ max-width: 860px; margin: 36px auto 64px; padding: 0 20px; }}
    .trust-breadcrumb {{ font-size: 0.85rem; color: var(--text-muted); margin-bottom: 18px; display: flex; gap: 8px; flex-wrap: wrap; }}
    .trust-breadcrumb a {{ color: var(--text-secondary); text-decoration: none; }}
    .trust-hero {{ background: rgba(15, 23, 42, 0.78); border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 18px; padding: 30px; margin-bottom: 24px; }}
    .trust-eyebrow {{ display: inline-block; font-size: 0.76rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #fbbf24; margin-bottom: 10px; }}
    .trust-hero h1 {{ font-family: 'Fraunces', Georgia, serif; font-size: clamp(1.7rem, 3.2vw, 2.35rem); line-height: 1.2; color: #f8fafc; margin: 0 0 12px; }}
    .trust-hero p {{ font-size: 1.02rem; line-height: 1.65; color: #cbd5e1; margin: 0; }}
    .trust-meta {{ margin-top: 14px; font-size: 0.82rem; color: #94a3b8; }}
    .trust-card {{ background: rgba(15, 23, 42, 0.65); border: 1px solid rgba(148, 163, 184, 0.18); border-radius: 16px; padding: 26px; margin-bottom: 18px; }}
    .trust-card h2 {{ font-size: 1.22rem; font-weight: 700; color: #f8fafc; margin: 0 0 12px; }}
    .trust-card p, .trust-card li {{ color: #cbd5e1; line-height: 1.7; font-size: 0.96rem; }}
    .trust-card ul, .trust-card ol {{ padding-left: 20px; margin: 10px 0 0; display: grid; gap: 8px; }}
    .trust-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 14px; margin-top: 14px; }}
    .trust-mini {{ background: rgba(30, 41, 59, 0.65); border: 1px solid rgba(148, 163, 184, 0.16); border-radius: 12px; padding: 16px; }}
    .trust-mini h3 {{ font-size: 0.98rem; color: #fbbf24; margin: 0 0 6px; }}
    .trust-mini p {{ font-size: 0.88rem; margin: 0; color: #cbd5e1; }}
    .trust-nav-links {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 24px; }}
    .trust-nav-links a {{ padding: 9px 14px; border-radius: 10px; background: rgba(30, 41, 59, 0.8); border: 1px solid rgba(148, 163, 184, 0.25); color: #e2e8f0; text-decoration: none; font-size: 0.88rem; font-weight: 600; }}
    .trust-nav-links a:hover {{ border-color: #fbbf24; color: #fbbf24; }}
  </style>
</head>
<body>
  <header class="site-header">
    <div class="header-inner container">
      <a href="/" class="brand-logo" aria-label="BharatBazaro Home">
        <span class="brand-icon">⚡</span>
        <div class="brand-text">
          <span class="brand-name">Bharat<span class="brand-accent">Bazaro</span></span>
          <span class="brand-badge">VERIFIED DEALS</span>
        </div>
      </a>
      <div class="header-actions">
        <a href="/sales/index.html" class="btn" style="background:rgba(30,41,59,0.9);color:#fbbf24;border:1px solid rgba(245,158,11,0.4);padding:8px 14px;border-radius:10px;text-decoration:none;font-weight:700;font-size:0.86rem;">🎉 2027 Calendar</a>
        <a href="/deals.html" class="btn" style="background:rgba(30,41,59,0.9);color:#f8fafc;border:1px solid rgba(148,163,184,0.28);padding:8px 14px;border-radius:10px;text-decoration:none;font-weight:700;font-size:0.86rem;">🔥 Live Deals</a>
        <a href="/under-499.html" class="btn" style="background:linear-gradient(135deg,#f59e0b,#ea580c);color:#fff;padding:8px 14px;border-radius:10px;text-decoration:none;font-weight:700;font-size:0.86rem;">🔥 Top Deals</a>
      </div>
    </div>
  </header>
  <div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;text-align:center;font-size:0.78rem;color:#cbd5e1;">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  <main class="trust-wrap">
    <nav class="trust-breadcrumb" aria-label="Breadcrumb">
      <a href="/">Home</a> <span>›</span> <span>{html_lib.escape(h1)}</span>
    </nav>

    <section class="trust-hero">
      <span class="trust-eyebrow">{html_lib.escape(eyebrow)}</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p>{html_lib.escape(lead)}</p>
      <div class="trust-meta">Last reviewed &amp; updated: {today_human} · BharatBazaro Editorial Desk, India</div>
    </section>

    {body_html}

    <nav class="trust-nav-links" aria-label="Trust and Transparency Pages">
      <a href="/compare/index.html">Buyer Comparisons</a>
      <a href="/guides/index.html">Buying Guides</a>
      <a href="/tools/savings-calculators.html">Savings Calculators</a>
      <a href="/about.html">About BharatBazaro</a>
      <a href="/editorial-policy.html">Editorial &amp; Verification Policy</a>
      <a href="/affiliate-disclosure.html">Affiliate Disclosure</a>
      <a href="/contact.html">Contact Us</a>
      <a href="/privacy-policy.html">Privacy Policy</a>
      <a href="/terms-of-service.html">Terms of Service</a>
    </nav>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-disclosure">
        <p><i>#ad Affiliate Disclosure: As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Prices and availability on Amazon.in can change at any time.</i></p>
      </div>
      <div class="footer-bottom">
        <p>&copy; 2026 BharatBazaro India · Independent Amazon Price Verification &amp; Buyer Comparison Guides</p>
      </div>
    </div>
  </footer>
  {_cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>
</body>
</html>
"""


def generate_trust_pages(root_dir: Path) -> List[str]:
    """Generate the 4 E-E-A-T trust pages at site root and return their canonical URLs."""
    pages = [
        (
            "about.html",
            "About BharatBazaro — India Price Tracker & Guides",
            "Meet BharatBazaro.com: see how we filter synthetic MRPs, track historical prices in India, and publish independent buying guides.",
            "About Us · Transparency & Mission",
            "About BharatBazaro India",
            "BharatBazaro is an independent Indian deal verification platform and buying guide publication built to help everyday shoppers avoid fake MRP markups and find genuinely good Amazon India deals.",
            "AboutPage",
            """
    <section class="trust-card">
      <h2>Why We Built BharatBazaro</h2>
      <p>Online festive and daily sales in India are noisy. Many product listings inflate their "MRP" right before a sale so an ordinary price looks like a 70% discount. BharatBazaro was founded by <strong>Prasad D.</strong> in India to cut through inflated discounts using transparent 90-day price tracking, category-level product comparisons, and direct official Amazon India links.</p>
    </section>

    <section class="trust-card">
      <h2>What Makes Our Recommendations Different</h2>
      <div class="trust-grid">
        <div class="trust-mini">
          <h3>Real Price Checks</h3>
          <p>Every featured product is verified against live Amazon.in pricing, historical lows, and real seller listings—never synthetic placeholder prices.</p>
        </div>
        <div class="trust-mini">
          <h3>Indian Household Context</h3>
          <p>Our buyer comparison guides focus on Indian requirements: BEE star energy ratings, 230V compatibility, high-rise geyser pressure ratings, service centers, and UPI/bank card stacking.</p>
        </div>
        <div class="trust-mini">
          <h3>Zero Paid Placements</h3>
          <p>Brands cannot pay to appear in our "Best Overall" or "Best Budget" picks. Every product earns its spot strictly on price-to-value and verified specifications.</p>
        </div>
      </div>
    </section>

    <section class="trust-card">
      <h2>Editorial Leadership &amp; Community</h2>
      <p><strong>Founder &amp; Lead Deal Editor:</strong> Prasad D. (India)<br>
      <strong>Focus Categories:</strong> Home &amp; Kitchen Appliances, Winter Essentials, Audio &amp; Electronics, Everyday Footwear, Grooming, and Festive Gifting.</p>
      <p style="margin-top:10px;">Follow real-time alerts and price-check threads on <a href="{tg}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;">Telegram</a>, <a href="{wa}" target="_blank" rel="noopener noreferrer" style="color:#34d399;">WhatsApp</a>, <a href="{x_url}" target="_blank" rel="noopener noreferrer" style="color:#e2e8f0;">X (@PrasadDammai)</a>, and <a href="{rd_url}" target="_blank" rel="noopener noreferrer" style="color:#fb923c;">Reddit (r/Indiashopping)</a>.</p>
    </section>
            """.format(tg=TELEGRAM_URL, wa=WHATSAPP_URL, x_url=X_URL, rd_url=REDDIT_URL),
        ),
        (
            "editorial-policy.html",
            "Editorial & Price Verification Policy | BharatBazaro India",
            "Read BharatBazaro's 4-step editorial and price verification methodology for online deals, synthetic-MRP filtering, comparison tables, and seasonal buyer guides.",
            "Editorial Standards · How We Verify",
            "Editorial & Price Verification Policy",
            "Our editorial independence is the foundation of BharatBazaro. Here is exactly how we research, compare, and verify every product and discount published on our site.",
            "WebPage",
            """
    <section class="trust-card">
      <h2>Our 5-Step Deal &amp; Comparison Verification Process</h2>
      <ol>
        <li><strong>Live Merchant Verification:</strong> We check active product listings for stock availability, actual checkout price, verified MRP, and clip-on coupon availability.</li>
        <li><strong>Automated Anti-Synthetic-MRP Filter:</strong> Whenever an upstream feed supplies a mathematically back-calculated MRP (such as <code>price / (1 - discount)</code> producing non-retail endings or flat 1.5x placeholders), our renderer suppresses the strikethrough MRP and fake percentage badge rather than displaying an unverified discount.</li>
        <li><strong>Historical Price Context:</strong> We compare the current listing price against logged historical records so shoppers can tell whether a deal is a genuine drop or a routine price.</li>
        <li><strong>Side-by-Side Specification Comparison:</strong> In our <a href="/compare/best-water-heaters-geysers-india-2026.html" style="color:#38bdf8;">Buyer Comparison Guides</a>, we evaluate competing products across wattage, capacity, warranty terms, build materials, and long-term running costs—clearly calling out both pros and limitations.</li>
        <li><strong>Ongoing Refresh &amp; Corrections:</strong> Prices move hourly. Expired or stale product pages are automatically flagged <code>noindex</code> without deleting bookmarked URLs, and only live deals remain in active rankings.</li>
      </ol>
    </section>

    <section class="trust-card">
      <h2>Strict Separation of Editorial Decisions &amp; Revenue</h2>
      <p>BharatBazaro is reader-supported through standard Amazon India affiliate links. Our editorial choices are never influenced by paid sponsorships, free review units, or brand requests. When a cheaper model offers better value than an expensive alternative, we say so plainly.</p>
    </section>

    <section class="trust-card">
      <h2>Report an Inaccurate Price or Expired Deal</h2>
      <p>Spotted a price change or out-of-stock item? Email <a href="mailto:{email}" style="color:#38bdf8;">{email}</a> with the page URL and we will update or correct it promptly.</p>
    </section>
            """.format(email=SUPPORT_EMAIL),
        ),
        (
            "affiliate-disclosure.html",
            "Affiliate Disclosure | BharatBazaro India",
            "Full Amazon Associates and ASCI-compliant affiliate disclosure for BharatBazaro.com explaining how affiliate links work at zero extra cost to buyers.",
            "Transparency · Reader Disclosure",
            "Affiliate Disclosure",
            "BharatBazaro.com is 100% free for shoppers to use. To keep our price tracking and buying guides running without paywalls, we participate in the Amazon India Associates Programme and affiliate partner networks including Cuelinks.",
            "WebPage",
            """
    <section class="trust-card">
      <h2>Amazon Associates Disclosure</h2>
      <p><strong>As an Amazon Associate I earn from qualifying purchases.</strong> When you tap a product link on BharatBazaro.com and complete a purchase on Amazon.in, we may receive a small referral commission from Amazon.</p>
      <ul>
        <li><strong>Zero Extra Cost to You:</strong> Your product price on Amazon.in is identical whether you visit via BharatBazaro or go directly to Amazon.</li>
        <li><strong>Official Checkout Security:</strong> We never process payments or ask for card/UPI details. Every link takes you straight to the official merchant website or shopping app.</li>
        <li><strong>Rel=&quot;sponsored&quot; Standards:</strong> All outbound commercial affiliate links are clearly marked (<code>rel="sponsored nofollow noopener"</code>) and tagged in accordance with Google Search and ASCI transparency guidelines.</li>
      </ul>
    </section>

    <section class="trust-card">
      <h2>Cuelinks &amp; Partner Affiliate Networks</h2>
      <p>For non-Amazon Indian retailers (such as verified partner stores listed in our store directory), BharatBazaro also participates in affiliate partner programs including <strong>Cuelinks</strong>. Qualifying purchases made through those tracked links may earn us a commission at no extra cost to you. Direct Amazon.in links are always routed exclusively through our Amazon Associates tag and are never rewritten by third-party networks.</p>
    </section>

    <section class="trust-card">
      <h2>Pricing &amp; Availability Disclaimer</h2>
      <p>Product prices, coupon eligibility, bank card instant discounts, and delivery dates are controlled exclusively by Amazon India and third-party marketplace sellers. Always confirm the final checkout price inside your Amazon cart before paying.</p>
    </section>
            """,
        ),
        (
            "contact.html",
            "Contact BharatBazaro — Deal Tips, Corrections & Support",
            "Contact the BharatBazaro editorial team in India to report expired deals, request product comparisons, or share feedback.",
            "Contact & Support · India",
            "Contact BharatBazaro",
            "Have a question about a buying guide, want us to compare two products before you spend your money, or spotted a price error? Reach our editorial desk directly.",
            "ContactPage",
            """
    <section class="trust-card">
      <h2>Direct Editorial &amp; Support Channels</h2>
      <div class="trust-grid">
        <div class="trust-mini">
          <h3>📧 Email Support</h3>
          <p>For price corrections, comparison requests, or business inquiries:<br>
          <a href="mailto:{email}" style="color:#38bdf8;font-weight:700;">{email}</a></p>
        </div>
        <div class="trust-mini">
          <h3>📲 Telegram Deal Community</h3>
          <p>Get instant price-drop alerts and loot updates:<br>
          <a href="{tg}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;font-weight:700;">Join BharatBazaro Telegram →</a></p>
        </div>
        <div class="trust-mini">
          <h3>💬 WhatsApp Deals Group</h3>
          <p>Daily curated Amazon India drops on WhatsApp:<br>
          <a href="{wa}" target="_blank" rel="noopener noreferrer" style="color:#34d399;font-weight:700;">Join WhatsApp Group →</a></p>
        </div>
      </div>
    </section>

    <section class="trust-card">
      <h2>Response Time &amp; Order Support Note</h2>
      <p>We typically respond to editorial emails and correction requests within <strong>24–48 business hours (IST)</strong>. Please note that BharatBazaro does not ship products or process refunds—for order tracking, returns, or warranty claims, please contact <strong>Amazon.in Customer Service</strong> directly through your Amazon account.</p>
    </section>

    <section class="trust-card">
      <h2>What to Include When Reporting a Deal or Price Change</h2>
      <ul>
        <li><strong>Page URL or ASIN:</strong> Share the BharatBazaro link (for example, a <code>/deal/</code> or <code>/compare/</code> URL) so we can verify the exact listing immediately.</li>
        <li><strong>Observed Price &amp; Store:</strong> Tell us the live checkout price, any clip-on coupon shown on Amazon.in or a partner store, and whether the item went out of stock.</li>
        <li><strong>Comparison Requests:</strong> Let us know your budget in ₹, household size or use case, and the two models you are deciding between—popular reader requests are added to our buyer comparison hubs.</li>
      </ul>
    </section>
            """.format(email=SUPPORT_EMAIL, tg=TELEGRAM_URL, wa=WHATSAPP_URL),
        ),
    ]

    generated_urls: List[str] = []
    for filename, title, desc, eyebrow, h1, lead, schema_type, body in pages:
        dest = root_dir / filename
        html_out = _render_trust_shell(
            filename=filename,
            title=title,
            description=desc,
            eyebrow=eyebrow,
            h1=h1,
            lead=lead,
            body_html=body,
            schema_type=schema_type,
        )
        dest.write_text(html_out, encoding="utf-8")
        generated_urls.append(f"https://bharatbazaro.com/{filename}")

    return generated_urls

"""
BharatBazaro — SEO Hubs, Interactive Shopping Calculators & Evergreen Guides (2027).

Generates 7 indexable, zero-dependency, mobile-first static pages:
  1. /compare/index.html — Searchable & filterable hub indexing all /compare/*.html guides
  2. /guides/index.html — Searchable & filterable hub indexing all /guides/*.html guides
  3. /tools/index.html — Free Indian shopping calculators & verification tools hub
  4. /tools/savings-calculators.html — 4-in-1 live calculator suite:
       - Fake-MRP / Real-Discount Checker (#fake-mrp)
       - BLDC vs Normal Ceiling Fan Electricity Bill Calculator (#bldc-fan)
       - Amazon Pay ICICI / SBI / HDFC Bank Offer Net-Price Calculator (#bank-offer)
       - EMI Total Cost vs No-Cost EMI GST Checker (#emi-checker)
  5. /guides/how-to-spot-fake-mrp-inflated-discounts-india.html
  6. /guides/no-cost-emi-vs-full-payment-gst-interest-guide-india.html
  7. /guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html

Strict compliance:
  - Zero fake prices, MRPs, ratings, reviews, or urgency counters
  - Amazon India links 100% direct with tag=dammaiprasad-21 (never via Cuelinks)
  - Keyless Cuelinks loader via cuelinks_tags() (cid=343988)
  - Above-the-fold #ad disclosure on every page
  - lang="en-IN", hreflang en-IN + x-default, canonical, og:image:width/height (1200x630),
    complete twitter:* tags, RSS alternate, non-blocking Google Fonts, defer scripts,
    Speculation Rules (excluding /go/*, /a/*, /out, /api/*, /admin*, /db*),
    decoded <title> <= 65 chars, decoded <meta name="description"> <= 160 chars.
"""

from __future__ import annotations

import html as html_lib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SITE = "https://bharatbazaro.com"
EDITORIAL_UPDATED_ISO = "2026-12-29"
EDITORIAL_UPDATED_HUMAN = "29 December 2026"
TELEGRAM_URL = "https://t.me/Flash_Deals_Flipkart_Amazon"
WHATSAPP_URL = "https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2"
RSS_URL = f"{SITE}/feed.xml"
OG_IMAGE = f"{SITE}/og-banner.png"
OG_WIDTH = "1200"
OG_HEIGHT = "630"


def _partner_tag() -> str:
    return (
        os.getenv("AMAZON_TAG")
        or os.getenv("AMAZON_AFFILIATE_TAG")
        or os.getenv("AMAZON_PARTNER_TAG")
        or "dammaiprasad-21"
    ).strip() or "dammaiprasad-21"


def _analytics_tags() -> str:
    try:
        from dealbot.ssg_engine import analytics_tags

        return analytics_tags()
    except Exception:
        return ""


def _cuelinks_tags() -> str:
    from dealbot.ssg_engine import cuelinks_tags

    return cuelinks_tags()


def _speculation_rules_tag() -> str:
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
                        {"not": {"href_matches": "/promote.html"}},
                        {"not": {"selector_matches": "[target=_blank], [rel~=nofollow]"}},
                    ]
                },
                "eagerness": "moderate",
            }
        ]
    }
    return f'<script type="speculationrules">{json.dumps(rules, separators=(",", ":"))}</script>'


def _assert_meta_limits(title: str, description: str, rel_path: str) -> None:
    if len(title) > 65:
        raise ValueError(f"{rel_path}: title too long ({len(title)} > 65): {title!r}")
    if len(description) > 160:
        raise ValueError(f"{rel_path}: meta description too long ({len(description)} > 160): {description!r}")


def _org_schema() -> Dict[str, Any]:
    return {
        "@type": "Organization",
        "@id": f"{SITE}/#organization",
        "name": "BharatBazaro",
        "url": f"{SITE}/",
        "logo": {"@type": "ImageObject", "url": f"{SITE}/icon-512.png"},
        "areaServed": "IN",
    }


def _breadcrumb_schema(items: List[Tuple[str, str]]) -> Dict[str, Any]:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": idx + 1, "name": name, "item": url}
            for idx, (name, url) in enumerate(items)
        ],
    }


def _faq_schema(faqs: List[Tuple[str, str]]) -> Dict[str, Any]:
    return {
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


def _render_faqs(faqs: List[Tuple[str, str]]) -> str:
    blocks = []
    for i, (q, a) in enumerate(faqs):
        open_attr = " open" if i == 0 else ""
        blocks.append(
            f'<details class="hub-faq"{open_attr}>'
            f"<summary>{html_lib.escape(q)}</summary>"
            f"<p>{html_lib.escape(a)}</p>"
            "</details>"
        )
    return "\n".join(blocks)


def _render_page_shell(
    *,
    rel_path: str,
    title: str,
    description: str,
    keywords: str,
    og_type: str,
    active_nav: str,
    breadcrumbs: List[Tuple[str, str]],
    body_html: str,
    schema_nodes: List[Dict[str, Any]],
    extra_css: str = "",
    extra_js: str = "",
) -> str:
    _assert_meta_limits(title, description, rel_path)
    canonical = f"{SITE}/{rel_path.lstrip('/')}"
    esc_title = html_lib.escape(title)
    esc_desc = html_lib.escape(description)
    esc_kw = html_lib.escape(keywords)

    nav_items = [
        ("deals", "/deals.html", "Live Deals"),
        ("compare", "/compare/index.html", "Comparisons"),
        ("guides", "/guides/index.html", "Guides"),
        ("tools", "/tools/savings-calculators.html", "Calculators"),
        ("sales", "/sales/index.html", "2027 Sales"),
        ("cards", "/credit-cards.html", "Credit Cards"),
    ]
    nav_html = "\n        ".join(
        f'<a href="{href}" class="hub-nav-link{" is-active" if key == active_nav else ""}"'
        f'{" aria-current=\"page\"" if key == active_nav else ""}>{label}</a>'
        for key, href, label in nav_items
    )

    crumb_parts = []
    for idx, (label, url) in enumerate(breadcrumbs):
        if idx > 0:
            crumb_parts.append('<span aria-hidden="true">›</span>')
        if idx == len(breadcrumbs) - 1:
            crumb_parts.append(f'<span aria-current="page">{html_lib.escape(label)}</span>')
        else:
            href = url.replace(SITE, "") or "/"
            crumb_parts.append(f'<a href="{html_lib.escape(href)}">{html_lib.escape(label)}</a>')
    crumb_html = "\n      ".join(crumb_parts)

    schema_graph = {
        "@context": "https://schema.org",
        "@graph": [_org_schema(), _breadcrumb_schema(breadcrumbs), *schema_nodes],
    }

    share_script = """
<script>
(function () {
  var btn = document.getElementById('hubShareBtn');
  if (!btn) return;
  btn.addEventListener('click', function () {
    var url = window.location.href;
    var label = btn.getAttribute('data-share-title') || document.title;
    if (navigator.share) {
      navigator.share({ title: label, url: url }).catch(function () {});
      return;
    }
    var done = function () {
      var prev = btn.textContent;
      btn.textContent = 'Copied Link';
      setTimeout(function () { btn.textContent = prev; }, 2200);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(done).catch(function () {});
    } else {
      var inp = document.createElement('input');
      inp.value = url;
      document.body.appendChild(inp);
      inp.select();
      try { document.execCommand('copy'); done(); } catch (e) {}
      document.body.removeChild(inp);
    }
  });
})();
</script>"""

    return f"""<!DOCTYPE html>
<html lang="en-IN" data-theme="dark">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  {_analytics_tags()}
  <title>{esc_title}</title>
  <meta name="description" content="{esc_desc}">
  <meta name="keywords" content="{esc_kw}">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{RSS_URL}">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt">
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="en_IN">
  <meta property="og:site_name" content="BharatBazaro">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{esc_title}">
  <meta property="og:description" content="{esc_desc}">
  <meta property="og:image" content="{OG_IMAGE}">
  <meta property="og:image:width" content="{OG_WIDTH}">
  <meta property="og:image:height" content="{OG_HEIGHT}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc_title}">
  <meta name="twitter:description" content="{esc_desc}">
  <meta name="twitter:image" content="{OG_IMAGE}">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="manifest" href="/manifest.json">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Outfit:wght@400;500;600;700&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Outfit:wght@400;500;600;700&display=swap" rel="stylesheet"></noscript>
  <link rel="stylesheet" href="/style.css">
  <script type="application/ld+json">{json.dumps(schema_graph, ensure_ascii=False)}</script>
  {_speculation_rules_tag()}
  <style>
    .hub-wrap {{ max-width: 1120px; margin: 26px auto 68px; padding: 0 18px; }}
    .hub-article-wrap {{ max-width: 940px; margin: 26px auto 68px; padding: 0 18px; }}
    .hub-nav-row {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
    .hub-nav-link {{ padding: 7px 11px; border-radius: 9px; font-size: 0.84rem; font-weight: 600; color: #cbd5e1; text-decoration: none; border: 1px solid transparent; transition: border-color 150ms, color 150ms, background 150ms; }}
    .hub-nav-link:hover, .hub-nav-link.is-active {{ color: #fbbf24; border-color: rgba(245,158,11,0.42); background: rgba(245,158,11,0.1); }}
    .hub-crumb {{ display: flex; flex-wrap: wrap; gap: 8px; font-size: 0.84rem; color: #94a3b8; margin-bottom: 14px; }}
    .hub-crumb a {{ color: #cbd5e1; text-decoration: none; }}
    .hub-crumb a:hover {{ color: #fbbf24; }}
    .hub-hero {{ background: linear-gradient(145deg, rgba(15,23,42,0.92), rgba(24,36,56,0.82)); border: 1px solid rgba(148,163,184,0.22); border-radius: 20px; padding: 28px; margin-bottom: 22px; }}
    .hub-eyebrow {{ display: inline-block; font-size: 0.74rem; font-weight: 800; letter-spacing: 0.07em; text-transform: uppercase; color: #fbbf24; margin-bottom: 9px; }}
    .hub-hero h1 {{ font-family: 'Fraunces', Georgia, serif; font-size: clamp(1.65rem, 3.2vw, 2.38rem); line-height: 1.18; color: #f8fafc; margin: 0 0 12px; }}
    .hub-lead {{ font-size: 1rem; line-height: 1.66; color: #cbd5e1; margin: 0; max-width: 78ch; }}
    .hub-meta-bar {{ margin-top: 16px; padding-top: 14px; border-top: 1px solid rgba(148,163,184,0.16); display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; justify-content: space-between; font-size: 0.82rem; color: #94a3b8; }}
    .hub-meta-bar a {{ color: #38bdf8; text-decoration: none; font-weight: 600; }}
    .hub-share-btn {{ cursor: pointer; background: rgba(30,41,59,0.9); color: #f8fafc; border: 1px solid rgba(148,163,184,0.3); padding: 6px 12px; border-radius: 8px; font-size: 0.8rem; font-weight: 600; }}
    .hub-share-btn:hover {{ border-color: #fbbf24; color: #fbbf24; }}
    .hub-stat-strip {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 20px; }}
    .hub-stat {{ background: rgba(15,23,42,0.72); border: 1px solid rgba(148,163,184,0.18); border-radius: 14px; padding: 14px 16px; }}
    .hub-stat-val {{ font-size: 1.38rem; font-weight: 800; color: #34d399; line-height: 1.2; }}
    .hub-stat-lbl {{ font-size: 0.8rem; color: #94a3b8; margin-top: 4px; }}
    .hub-controls {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 18px; }}
    .hub-search {{ flex: 1 1 240px; padding: 10px 14px; border-radius: 10px; border: 1px solid rgba(148,163,184,0.28); background: #0e1628; color: #f8fafc; font-size: 0.92rem; }}
    .hub-search:focus {{ outline: 2px solid rgba(251,191,36,0.45); border-color: #fbbf24; }}
    .hub-pills {{ display: flex; flex-wrap: wrap; gap: 7px; }}
    .hub-pill {{ cursor: pointer; padding: 7px 12px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; color: #cbd5e1; background: rgba(30,41,59,0.78); border: 1px solid rgba(148,163,184,0.22); }}
    .hub-pill.is-active, .hub-pill:hover {{ color: #090d16; background: #fbbf24; border-color: #fbbf24; }}
    .hub-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 15px; }}
    .hub-card {{ background: rgba(15,23,42,0.78); border: 1px solid rgba(148,163,184,0.2); border-radius: 16px; padding: 20px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; transition: border-color 160ms, transform 160ms; }}
    .hub-card:hover {{ border-color: rgba(251,191,36,0.5); transform: translateY(-2px); }}
    .hub-card-tag {{ display: inline-block; font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: #38bdf8; margin-bottom: 6px; }}
    .hub-card h2, .hub-card h3 {{ font-size: 1.04rem; line-height: 1.36; color: #f8fafc; margin: 0 0 8px; }}
    .hub-card h2 a, .hub-card h3 a {{ color: inherit; text-decoration: none; }}
    .hub-card p {{ font-size: 0.88rem; line-height: 1.58; color: #cbd5e1; margin: 0; }}
    .hub-card-cta {{ display: inline-flex; align-items: center; gap: 6px; font-size: 0.85rem; font-weight: 700; color: #fbbf24; text-decoration: none; }}
    .hub-toc {{ position: sticky; top: 10px; z-index: 12; display: flex; flex-wrap: wrap; gap: 8px; background: rgba(11,17,32,0.94); backdrop-filter: blur(10px); border: 1px solid rgba(148,163,184,0.22); border-radius: 12px; padding: 10px 12px; margin-bottom: 22px; }}
    .hub-toc a {{ font-size: 0.81rem; font-weight: 600; color: #e2e8f0; text-decoration: none; padding: 5px 10px; border-radius: 8px; background: rgba(30,41,59,0.75); border: 1px solid rgba(148,163,184,0.16); }}
    .hub-toc a:hover {{ color: #fbbf24; border-color: rgba(251,191,36,0.45); }}
    .hub-section {{ background: rgba(15,23,42,0.68); border: 1px solid rgba(148,163,184,0.18); border-radius: 16px; padding: 24px; margin-bottom: 20px; scroll-margin-top: 76px; }}
    .hub-section h2 {{ font-family: 'Fraunces', Georgia, serif; font-size: 1.38rem; color: #f8fafc; margin: 0 0 12px; line-height: 1.28; }}
    .hub-section h3 {{ font-size: 1.03rem; color: #fbbf24; margin: 18px 0 8px; }}
    .hub-section p, .hub-section li {{ color: #cbd5e1; line-height: 1.72; font-size: 0.95rem; }}
    .hub-section ul, .hub-section ol {{ padding-left: 20px; margin: 8px 0 0; display: grid; gap: 8px; }}
    .hub-callout {{ background: rgba(16,185,129,0.1); border-left: 4px solid #34d399; border-radius: 8px; padding: 14px 16px; margin: 14px 0; font-size: 0.91rem; color: #e2e8f0; line-height: 1.6; }}
    .hub-warn {{ background: rgba(245,158,11,0.11); border-left: 4px solid #fbbf24; border-radius: 8px; padding: 14px 16px; margin: 14px 0; font-size: 0.9rem; color: #fde68a; line-height: 1.6; }}
    .hub-table-wrap {{ overflow-x: auto; border-radius: 12px; border: 1px solid rgba(148,163,184,0.2); margin: 14px 0; }}
    .hub-table {{ width: 100%; border-collapse: collapse; font-size: 0.87rem; }}
    .hub-table th {{ text-align: left; padding: 11px 13px; background: rgba(30,41,59,0.92); color: #fbbf24; font-size: 0.77rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .hub-table td {{ padding: 10px 13px; border-top: 1px solid rgba(148,163,184,0.14); color: #e2e8f0; vertical-align: top; }}
    .hub-faq {{ background: rgba(15,23,42,0.7); border: 1px solid rgba(148,163,184,0.18); border-radius: 12px; padding: 13px 16px; margin-bottom: 10px; }}
    .hub-faq summary {{ cursor: pointer; font-weight: 700; color: #f8fafc; font-size: 0.95rem; list-style: none; }}
    .hub-faq summary::-webkit-details-marker {{ display: none; }}
    .hub-faq summary::before {{ content: "+ "; color: #fbbf24; font-weight: 800; }}
    .hub-faq[open] summary::before {{ content: "− "; }}
    .hub-faq p {{ margin: 10px 0 0; font-size: 0.9rem; color: #cbd5e1; line-height: 1.65; }}
    .hub-cross-strip {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }}
    .hub-chip-link {{ padding: 9px 14px; border-radius: 10px; background: rgba(30,41,59,0.84); border: 1px solid rgba(148,163,184,0.24); color: #e2e8f0; font-size: 0.85rem; font-weight: 600; text-decoration: none; }}
    .hub-chip-link:hover {{ border-color: #fbbf24; color: #fbbf24; }}
    .hub-cta-box {{ background: linear-gradient(135deg, rgba(16,185,129,0.13), rgba(245,158,11,0.11)); border: 1px solid rgba(16,185,129,0.34); border-radius: 16px; padding: 20px; margin: 22px 0; }}
    .hub-cta-box h3 {{ margin: 0 0 8px; color: #f8fafc; font-size: 1.05rem; }}
    .hub-cta-box p {{ margin: 0 0 13px; color: #cbd5e1; font-size: 0.89rem; }}
    .hub-cta-row {{ display: flex; flex-wrap: wrap; gap: 10px; }}
    .hub-btn-primary {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 15px; border-radius: 10px; background: #10b981; color: #052e16; font-weight: 800; font-size: 0.84rem; text-decoration: none; }}
    .hub-btn-secondary {{ display: inline-flex; align-items: center; gap: 6px; padding: 9px 14px; border-radius: 10px; background: rgba(15,23,42,0.8); color: #f8fafc; border: 1px solid rgba(148,163,184,0.34); font-weight: 700; font-size: 0.84rem; text-decoration: none; }}
    .hub-empty {{ color: #94a3b8; font-size: 0.92rem; padding: 18px; text-align: center; border: 1px dashed rgba(148,163,184,0.3); border-radius: 12px; }}
    @media (max-width: 680px) {{
      .hub-hero {{ padding: 20px; }}
      .hub-section {{ padding: 18px; }}
      .hub-toc {{ position: static; }}
    }}
    {extra_css}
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
      <nav class="hub-nav-row" aria-label="Primary Navigation">
        {nav_html}
      </nav>
    </div>
  </header>
  <div class="bb-ssr-disclosure" style="background:rgba(15,23,42,0.92);border-bottom:1px solid rgba(148,163,184,0.18);padding:6px 16px;text-align:center;font-size:0.78rem;color:#cbd5e1;">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  {body_html}

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-links" style="display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin-bottom:12px;">
        <a href="/" class="footer-link">Home</a>
        <a href="/deals.html" class="footer-link">Live Deals</a>
        <a href="/compare/index.html" class="footer-link">Comparisons</a>
        <a href="/guides/index.html" class="footer-link">Buying Guides</a>
        <a href="/tools/index.html" class="footer-link">Tools &amp; Calculators</a>
        <a href="/sales/index.html" class="footer-link">2027 Sale Calendar</a>
        <a href="/credit-cards.html" class="footer-link">Credit Cards</a>
        <a href="/about.html" class="footer-link">About</a>
        <a href="/editorial-policy.html" class="footer-link">Editorial Policy</a>
        <a href="/affiliate-disclosure.html" class="footer-link">Disclosure</a>
        <a href="/privacy-policy.html" class="footer-link">Privacy</a>
        <a href="/terms-of-service.html" class="footer-link">Terms</a>
        <a href="/contact.html" class="footer-link">Contact</a>
        <a href="{TELEGRAM_URL}" target="_blank" rel="noopener noreferrer" class="footer-link">Telegram</a>
      </div>
      <div class="footer-disclosure">
        <p><i>#ad Affiliate Disclosure: As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you. Calculator outputs are mathematical estimates based solely on your inputs and publicly explained rules — verify final checkout amounts on Amazon.in or your bank portal before paying.</i></p>
      </div>
      <div class="footer-bottom">
        <p>&copy; 2026 BharatBazaro India · Independent Price Verification, Buying Guides &amp; Shopping Calculators</p>
      </div>
    </div>
  </footer>
  {share_script}
  {extra_js}
  {_cuelinks_tags()}
  <script src="/affiliate_autopilot.js" defer></script>
</body>
</html>
"""


def _extract_meta(path: Path) -> Dict[str, str]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    h1_m = re.search(r"<h1[^>]*>(.*?)</h1>", txt, re.S | re.I)
    title_m = re.search(r"<title>(.*?)</title>", txt, re.S | re.I)
    desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', txt, re.I)
    raw_h1 = re.sub(r"<[^>]+>", "", h1_m.group(1)) if h1_m else (title_m.group(1) if title_m else path.stem)
    h1 = html_lib.unescape(re.sub(r"\s+", " ", raw_h1)).strip()
    desc = html_lib.unescape(desc_m.group(1)).strip() if desc_m else ""
    return {"slug": path.stem, "filename": path.name, "h1": h1, "desc": desc}


def _classify_compare(slug: str) -> str:
    s = slug.lower()
    if any(k in s for k in ("geyser", "water-heater", "winter", "bldc", "ro-water", "sofa", "kettle", "mixer", "dry-iron", "lunch-box", "smart-home")):
        return "Home & Appliances"
    if any(k in s for k in ("earbud", "smartwatch", "watch")):
        return "Audio & Tech"
    if any(k in s for k in ("shoe", "backpack", "luggage")):
        return "Fashion & Travel"
    if any(k in s for k in ("plum", "skincare", "massage", "fitness")):
        return "Beauty & Wellness"
    if any(k in s for k in ("gift", "santa", "christmas")):
        return "Gifting"
    return "Other"


def _classify_guide(slug: str) -> str:
    s = slug.lower()
    if any(k in s for k in ("fake-mrp", "coupon", "price-error")):
        return "Verification & Hacks"
    if any(k in s for k in ("emi", "icici", "sbi", "hdfc", "stacking")):
        return "Cards & EMI"
    if any(k in s for k in ("earbud", "mobile", "smartphone")):
        return "Tech & Audio"
    if any(k in s for k in ("kitchen", "appliance")):
        return "Home & Kitchen"
    if any(k in s for k in ("under-99", "299", "499")):
        return "Budget Stores"
    return "Buying Guide"


def _amazon_direct_cta_box(subtag: str) -> str:
    tag = _partner_tag()
    return f"""
    <section class="hub-cta-box" aria-label="Check live Amazon India deals">
      <h3>Verify Live Prices &amp; Clip-Box Coupons on Amazon India</h3>
      <p>Use direct Amazon.in deal listings alongside our 90-day tracking pages and calculators before checking out.</p>
      <div class="hub-cta-row">
        <a href="https://www.amazon.in/gp/goldbox?tag={html_lib.escape(tag)}&amp;linkCode=ll1&amp;ascsubtag={html_lib.escape(subtag)}-goldbox" target="_blank" rel="sponsored nofollow noopener noreferrer" class="hub-btn-primary">Amazon Today's Deals ↗</a>
        <a href="https://www.amazon.in/gp/coupons?tag={html_lib.escape(tag)}&amp;linkCode=ll1&amp;ascsubtag={html_lib.escape(subtag)}-coupons" target="_blank" rel="sponsored nofollow noopener noreferrer" class="hub-btn-secondary">Amazon Coupons Page ↗</a>
        <a href="/deals.html" class="hub-btn-secondary">Browse BharatBazaro Live Feed</a>
      </div>
    </section>"""


def _filter_script(grid_id: str, search_id: str, count_id: str) -> str:
    return f"""
<script>
(function () {{
  var grid = document.getElementById('{grid_id}');
  var input = document.getElementById('{search_id}');
  var counter = document.getElementById('{count_id}');
  var pills = Array.prototype.slice.call(document.querySelectorAll('.hub-pill[data-cat]'));
  if (!grid) return;
  var cards = Array.prototype.slice.call(grid.querySelectorAll('[data-cat]'));
  var empty = document.getElementById('hubEmptyMsg');
  var activeCat = 'ALL';
  function apply() {{
    var q = (input ? input.value : '').trim().toLowerCase();
    var shown = 0;
    cards.forEach(function (card) {{
      var catOk = activeCat === 'ALL' || card.getAttribute('data-cat') === activeCat;
      var textOk = !q || card.textContent.toLowerCase().indexOf(q) !== -1;
      var show = catOk && textOk;
      card.hidden = !show;
      if (show) shown += 1;
    }});
    if (counter) counter.textContent = String(shown);
    if (empty) empty.hidden = shown > 0;
  }}
  pills.forEach(function (pill) {{
    pill.addEventListener('click', function () {{
      activeCat = pill.getAttribute('data-cat') || 'ALL';
      pills.forEach(function (p) {{ p.classList.toggle('is-active', p === pill); }});
      apply();
    }});
  }});
  if (input) input.addEventListener('input', apply);
}})();
</script>"""


def _emi_amort_stats(principal: float, tenure: int, annual_rate_pct: float, proc_fee: float, gst_pct: float = 18.0) -> Dict[str, float]:
    """Compute exact Indian credit-card reducing-balance No-Cost EMI & Standard EMI numbers."""
    r = (annual_rate_pct / 100.0) / 12.0
    n = tenure
    if r == 0:
        factor = 1.0
    else:
        pow_v = (1.0 + r) ** n
        factor = (n * r * pow_v) / (pow_v - 1.0)

    def _run(loan: float) -> Tuple[float, float, float]:
        if r == 0:
            return loan / n, 0.0, 0.0
        pow_v = (1.0 + r) ** n
        emi = loan * r * pow_v / (pow_v - 1.0)
        bal = loan
        tot_int = 0.0
        tot_gst = 0.0
        for m in range(1, n + 1):
            intr = bal * r
            prin = bal if m == n else (emi - intr)
            tot_int += intr
            tot_gst += intr * (gst_pct / 100.0)
            bal = max(0.0, bal - prin)
        return emi, tot_int, tot_gst

    nc_loan = principal / factor
    nc_emi, nc_int, nc_gst = _run(nc_loan)
    std_emi, std_int, std_gst = _run(principal)
    fee_gst = proc_fee * (gst_pct / 100.0)
    nc_extra = nc_gst + proc_fee + fee_gst
    std_extra = std_int + std_gst + proc_fee + fee_gst
    return {
        "nc_loan": nc_loan,
        "nc_subvention": principal - nc_loan,
        "nc_emi": nc_emi,
        "nc_int": nc_int,
        "nc_gst": nc_gst,
        "std_emi": std_emi,
        "std_int": std_int,
        "std_gst": std_gst,
        "proc_fee": proc_fee,
        "fee_gst": fee_gst,
        "nc_extra": nc_extra,
        "nc_total": principal + nc_extra,
        "std_extra": std_extra,
        "std_total": principal + std_extra,
    }


def _build_guide_fake_mrp(root_dir: Path) -> str:
    rel_path = "guides/how-to-spot-fake-mrp-inflated-discounts-india.html"
    canonical = f"{SITE}/{rel_path}"
    title = "How to Spot Fake MRP & Discounts in India | BharatBazaro"
    description = "Learn how inflated MRP discounts work on Amazon India, 5 red flags before festive sales, and the 4-step check to verify real drops."
    keywords = "fake mrp amazon india, how to check real discount india, inflated mrp online shopping, price history verification india, legal metrology mrp rules"
    h1 = "How to Spot Fake MRP & Inflated Discounts in India (2027 Guide)"
    faqs = [
        (
            "Why do online stores in India show 70%–85% off even on ordinary prices?",
            "Under the Legal Metrology (Packaged Commodities) Rules, 2011, MRP is the maximum permissible retail price — not the usual selling price. Online sellers often set a high printed MRP on fast-moving SKUs and sell every day at 40%–60% below MRP, so a 70% banner may only be 10% below the item's normal 90-day street price.",
        ),
        (
            "What counts as a genuine discount worth buying immediately?",
            "Compare the checkout price (after clip-box coupons) against the 90-day median selling price rather than MRP. A drop of 15%–25%+ below the verified 90-day median from an authorised seller is usually genuine; anything within 5% of the typical price can wait.",
        ),
        (
            "Are Amazon India 'Typical Price' strikethroughs always lower than MRP?",
            "Sometimes Amazon displays a 'Typical price' or 'List price' alongside or instead of MRP, but third-party repricing swings and colour/size variants can still distort the headline percentage. Cross-check the exact variant ASIN and unit price before ordering.",
        ),
        (
            "Can a seller legally charge more than the printed MRP in India?",
            "No. For packaged goods sold in India, charging above the printed MRP violates the Legal Metrology Rules. If an online invoice exceeds the physical box MRP, save screenshots and raise a support dispute or National Consumer Helpline complaint (1915).",
        ),
    ]
    body_html = f"""
  <main class="hub-article-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <a href="/guides/index.html">Buying Guides</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Spot Fake MRP</span>
    </nav>

    <section class="hub-hero">
      <span class="hub-eyebrow">Price Verification Guide · India Evergreen</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">A bright red “72% OFF” badge means nothing if the listing's strikethrough MRP sits twice as high as its real selling price. Here is how Indian online discounting actually works, the five red flags to spot in 30 seconds, and the exact math we use at BharatBazaro before highlighting a drop.</p>
      <div class="hub-meta-bar">
        <span>By <strong>BharatBazaro Editorial Desk</strong> · Updated {EDITORIAL_UPDATED_HUMAN} · <a href="/editorial-policy.html">Verification Methodology</a></span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Guide</button>
      </div>
    </section>

    <nav class="hub-toc" aria-label="Jump to section">
      <a href="#why-mrp-misleads">Why MRP Misleads</a>
      <a href="#five-red-flags">5 Red Flags</a>
      <a href="#four-step-check">4-Step Check</a>
      <a href="#worked-math">Illustrative Math</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="why-mrp-misleads" class="hub-section">
      <h2>Why Strikethrough MRP Misleads Indian Shoppers</h2>
      <p>In India, the Legal Metrology (Packaged Commodities) Rules, 2011 require pre-packaged goods to carry a Maximum Retail Price (MRP) inclusive of all taxes. That rule prevents overcharging above the printed cap — it does <strong>not</strong> stop brands or importers from printing a cushioned MRP on appliances, audio accessories, cookware, or footwear designed to be sold permanently at a discount.</p>
      <div class="hub-callout">
        <strong>Core rule of thumb:</strong> Never measure savings from MRP. Measure savings from the product's <strong>90-day typical selling price</strong> (after standard coupons) and compare unit cost against competing authorised models.
      </div>
      <p>During peak sale windows like Republic Day, Prime Day, Freedom Sale, and Diwali, shoppers scroll fast. Seeing two products side by side — one marked “68% OFF” and another marked “22% OFF” — biases buyers toward the higher percentage even when the second item is actually priced lower per feature, wattage, or warranty year.</p>
    </section>

    <section id="five-red-flags" class="hub-section">
      <h2>5 Red Flags of Synthetic or Inflated Discounts</h2>
      <ol>
        <li><strong>Pre-sale price ramp-up (30 days before big events):</strong> A product sells around a steady price for weeks, creeps up sharply 10–20 days before a major sale, and then drops back to its ordinary level wearing a “Festival Blockbuster” tag.</li>
        <li><strong>Extreme MRP-to-street ratio (above 2.2× on everyday goods):</strong> When a printed MRP is more than double or triple the usual selling price across ordinary weeks, the percentage badge mostly reflects padding rather than a rare deal. Check with our <a href="/tools/savings-calculators.html#fake-mrp" style="color:#38bdf8;">Fake-MRP Checker</a>.</li>
        <li><strong>Colour or size SKU switching:</strong> On fashion, footwear, and smartphone accessories, Amazon.in prices each size/colour variant separately. A headline banner often quotes the deepest discount on an odd size (for example UK 11 or XL) while your actual size costs far more.</li>
        <li><strong>Coupon-padded listing prices:</strong> Occasionally a listing raises its base price by ₹200 and adds a green “Apply ₹200 coupon” checkbox to mimic a bigger stacked drop. Always evaluate the <em>post-coupon</em> price against historical lows.</li>
        <li><strong>Relisted “new” model numbers with near-identical specs:</strong> Some electronics and kitchen lines introduce minor suffix changes right before festive events, wiping out prior price history on the new ASIN while carrying a fresh MRP.</li>
      </ol>
    </section>

    <section id="four-step-check" class="hub-section">
      <h2>The 4-Step Real-Discount Verification Protocol</h2>
      <div class="hub-table-wrap">
        <table class="hub-table">
          <thead>
            <tr><th>Step</th><th>What to Inspect</th><th>Pass Criteria</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>1. Baseline Price</strong></td><td>Compare checkout price against 90-day median selling price (not MRP or 1-day flash spike).</td><td>At least 10%–20%+ below the typical 90-day price for urgent buys.</td></tr>
            <tr><td><strong>2. Unit-Value Math</strong></td><td>Check price per litre (geysers/flasks), per gram/ml (grocery &amp; skincare), or per watt/warranty year (appliances).</td><td>Lower effective cost per unit than competing tier-1 models.</td></tr>
            <tr><td><strong>3. Seller &amp; GST Invoice</strong></td><td>Confirm an authorised seller (brand store or reputed retail partner) and check return/replacement window.</td><td>Valid Indian brand warranty + downloadable GST invoice.</td></tr>
            <tr><td><strong>4. Final Payment Stack</strong></td><td>Check clip-box coupon + eligible card offer / Amazon Pay ICICI cashback on the final OTP screen.</td><td>Verify net rupee outflow using our <a href="/tools/savings-calculators.html#bank-offer" style="color:#38bdf8;">Bank Offer Calculator</a>.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="worked-math" class="hub-section">
      <h2>Illustrative Example: “70% OFF” vs True 90-Day Discount</h2>
      <div class="hub-warn"><strong>Illustrative Math Only:</strong> The rows below use hypothetical rounded rupee figures solely to demonstrate the discount formula — they are not live product prices or ASIN quotes.</div>
      <div class="hub-table-wrap">
        <table class="hub-table">
          <thead>
            <tr><th>Scenario (Illustrative)</th><th>Listed MRP</th><th>90-Day Typical</th><th>Checkout Price</th><th>Claimed % vs MRP</th><th>Real % vs Typical</th><th>Verdict</th></tr>
          </thead>
          <tbody>
            <tr><td>Inflated everyday listing</td><td>₹4,000</td><td>₹1,399</td><td>₹1,349</td><td>66% OFF</td><td><strong>3.6% OFF</strong></td><td>No rush — near usual price</td></tr>
            <tr><td>Moderate festive dip</td><td>₹3,000</td><td>₹1,800</td><td>₹1,499</td><td>50% OFF</td><td><strong>16.7% OFF</strong></td><td>Solid buy if needed now</td></tr>
            <tr><td>Genuine clearance drop</td><td>₹2,500</td><td>₹1,600</td><td>₹1,149</td><td>54% OFF</td><td><strong>28.2% OFF</strong></td><td>True deep drop vs history</td></tr>
          </tbody>
        </table>
      </div>
      <p>Notice how the <strong>lowest headline badge (54% OFF)</strong> delivers almost <strong>8× more real savings</strong> than the 66% OFF headline. Plug any product's numbers directly into the <a href="/tools/savings-calculators.html#fake-mrp" style="color:#fbbf24;font-weight:700;">Interactive Fake-MRP &amp; Real-Discount Checker →</a></p>
    </section>

    {_amazon_direct_cta_box("bb-guide-fakemrp")}

    <section id="faq" class="hub-section">
      <h2>Frequently Asked Questions</h2>
      {_render_faqs(faqs)}
    </section>

    <nav class="hub-cross-strip" aria-label="Related BharatBazaro Resources">
      <a href="/tools/savings-calculators.html#fake-mrp" class="hub-chip-link">Open Fake-MRP Calculator</a>
      <a href="/guides/no-cost-emi-vs-full-payment-gst-interest-guide-india.html" class="hub-chip-link">No-Cost EMI GST Guide</a>
      <a href="/guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html" class="hub-chip-link">Bank Offer Stacking Guide</a>
      <a href="/compare/index.html" class="hub-chip-link">All Product Comparisons</a>
      <a href="/editorial-policy.html" class="hub-chip-link">Editorial Policy</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "Article",
            "@id": f"{canonical}#article",
            "headline": h1,
            "description": description,
            "datePublished": EDITORIAL_UPDATED_ISO,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "image": OG_IMAGE,
            "mainEntityOfPage": canonical,
            "author": {"@type": "Organization", "name": "BharatBazaro Editorial Desk", "url": f"{SITE}/about.html"},
            "publisher": {"@id": f"{SITE}/#organization"},
        },
        _faq_schema(faqs),
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="article",
        active_nav="guides",
        breadcrumbs=[("Home", f"{SITE}/"), ("Guides", f"{SITE}/guides/index.html"), ("Spot Fake MRP", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
    )


def _build_guide_nocost_emi(root_dir: Path) -> str:
    rel_path = "guides/no-cost-emi-vs-full-payment-gst-interest-guide-india.html"
    canonical = f"{SITE}/{rel_path}"
    title = "No-Cost EMI Hidden Costs: GST & Math (2027) | BharatBazaro"
    description = "Is No-Cost EMI really free in India? See exact 18% GST on monthly interest, bank processing fees, lost discounts & worked ₹30,000 math."
    keywords = "no cost emi gst calculation india, is no cost emi really free, credit card emi processing fee gst india, no cost emi vs upfront payment amazon"
    h1 = "No-Cost EMI Hidden Costs in India: GST, Interest & Exact Math (2027)"

    s6 = _emi_amort_stats(30000.0, 6, 15.0, 199.0, 18.0)
    s12 = _emi_amort_stats(30000.0, 12, 15.0, 199.0, 18.0)
    s24 = _emi_amort_stats(60000.0, 24, 16.0, 299.0, 18.0)

    faqs = [
        (
            "Why does my credit card statement show interest on a 'No-Cost EMI' purchase?",
            "RBI guidelines do not allow Indian banks to lend at zero interest. Instead, the merchant gives an upfront discount equal to the total interest charged over the tenure. Your bank still debits reducing-balance interest each month (typically 14%–16% p.a.), and charges 18% GST on that interest component.",
        ),
        (
            "How much extra do I actually pay on a ₹30,000 6-month No-Cost EMI?",
            f"At an illustrative 15% p.a. bank rate with a ₹199 processing fee and 18% GST, you pay roughly ₹{s6['nc_gst']:.2f} in GST on monthly interest plus ₹{s6['proc_fee'] + s6['fee_gst']:.2f} for the processing fee and its GST — ₹{s6['nc_extra']:.2f} total hidden cost over paying in full.",
        ),
        (
            "Does No-Cost EMI reduce my available credit card limit?",
            "Yes. The entire discounted principal stays blocked against your credit card limit at purchase and frees up only as you pay each monthly instalment. High utilisation can temporarily nudge credit-score utilisation ratios upward.",
        ),
        (
            "When does No-Cost EMI actually beat paying full upfront?",
            "No-Cost EMI can make sense when an EMI-only bank instant discount is larger than the combined 18% interest-GST + processing fee, or when you deliberately earn higher post-tax yield keeping cash liquid (for short 3–6 month tenures). Always check the exact final outflow first.",
        ),
    ]

    body_html = f"""
  <main class="hub-article-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <a href="/guides/index.html">Buying Guides</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">No-Cost EMI GST Guide</span>
    </nav>

    <section class="hub-hero">
      <span class="hub-eyebrow">Payments &amp; Credit Cards · India Math Guide</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Indian checkout screens promote “No-Cost EMI” as paying zero extra — yet your monthly credit card statement still includes interest, 18% GST, and a processing fee. Below is the exact subvention math banks actually bill, worked out rupee by rupee.</p>
      <div class="hub-meta-bar">
        <span>By <strong>BharatBazaro Editorial Desk</strong> · Updated {EDITORIAL_UPDATED_HUMAN} · <a href="/credit-cards.html">Compare Cards</a></span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Guide</button>
      </div>
    </section>

    <nav class="hub-toc" aria-label="Jump to section">
      <a href="#how-it-works">How Subvention Works</a>
      <a href="#four-hidden-costs">4 Hidden Costs</a>
      <a href="#exact-math">Exact Worked Tables</a>
      <a href="#when-worth-it">When It Makes Sense</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="how-it-works" class="hub-section">
      <h2>How “No-Cost EMI” Actually Works on Indian Credit Cards</h2>
      <p>The Reserve Bank of India (RBI) does not permit zero-interest retail lending on credit cards. Every “No-Cost EMI” uses <strong>interest subvention</strong>: at checkout, the merchant knocks an upfront discount <code>D</code> off your cart price so the reduced loan principal plus total reducing-balance bank interest over the chosen tenure equals the original sticker price.</p>
      <div class="hub-callout">
        <strong>Crucial catch:</strong> Because the bank still charges real monthly interest on the loan balance, Indian GST law applies <strong>18% GST on every month's interest line item</strong> — and the merchant's upfront discount never reimburses that GST or the bank's processing fee.
      </div>
    </section>

    <section id="four-hidden-costs" class="hub-section">
      <h2>4 Costs Most Shoppers Miss Before Tapping “Convert to EMI”</h2>
      <ol>
        <li><strong>18% GST on reducing-balance interest:</strong> Longer tenures generate more total interest, which directly raises the GST you pay even on a “No-Cost” plan.</li>
        <li><strong>One-time processing fee + 18% GST:</strong> Major Indian credit card issuers typically bill a flat processing fee (commonly ₹199–₹299 depending on card/bank) plus 18% GST on your first statement. Check your card's current Schedule of Charges before converting.</li>
        <li><strong>Forfeited non-EMI instant discount or cashback:</strong> During festive sales, verify whether converting to EMI disqualifies a higher flat full-payment offer or co-branded card cashback (such as Amazon Pay ICICI).</li>
        <li><strong>Pre-closure / foreclosure penalty:</strong> Want to pay off the EMI early? Most banks levy roughly 2%–3% + 18% GST on the remaining principal — wiping out any perceived flexibility.</li>
      </ol>
    </section>

    <section id="exact-math" class="hub-section">
      <h2>Exact Worked Examples (Computed via Reducing-Balance PMT)</h2>
      <div class="hub-warn"><strong>Illustrative Assumptions Only:</strong> Actual bank interest rates (typically 14%–16% p.a.) and processing fees vary by issuer and offer terms. Always confirm numbers on your bank's final OTP screen.</div>
      <div class="hub-table-wrap">
        <table class="hub-table">
          <thead>
            <tr>
              <th>Illustrative Case</th>
              <th>Upfront Subvention</th>
              <th>Monthly Bank EMI</th>
              <th>GST on Interest (18%)</th>
              <th>Fee + 18% GST</th>
              <th>Extra vs Full Payment</th>
              <th>True All-In Total</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>₹30,000 · 6 mo · 15% · ₹199 fee</strong></td>
              <td>₹{s6['nc_subvention']:,.2f}</td>
              <td>₹{s6['nc_emi']:,.2f}</td>
              <td>₹{s6['nc_gst']:,.2f}</td>
              <td>₹{s6['proc_fee'] + s6['fee_gst']:,.2f}</td>
              <td><strong>₹{s6['nc_extra']:,.2f}</strong></td>
              <td>₹{s6['nc_total']:,.2f}</td>
            </tr>
            <tr>
              <td><strong>₹30,000 · 12 mo · 15% · ₹199 fee</strong></td>
              <td>₹{s12['nc_subvention']:,.2f}</td>
              <td>₹{s12['nc_emi']:,.2f}</td>
              <td>₹{s12['nc_gst']:,.2f}</td>
              <td>₹{s12['proc_fee'] + s12['fee_gst']:,.2f}</td>
              <td><strong>₹{s12['nc_extra']:,.2f}</strong></td>
              <td>₹{s12['nc_total']:,.2f}</td>
            </tr>
            <tr>
              <td><strong>₹60,000 · 24 mo · 16% · ₹299 fee</strong></td>
              <td>₹{s24['nc_subvention']:,.2f}</td>
              <td>₹{s24['nc_emi']:,.2f}</td>
              <td>₹{s24['nc_gst']:,.2f}</td>
              <td>₹{s24['proc_fee'] + s24['fee_gst']:,.2f}</td>
              <td><strong>₹{s24['nc_extra']:,.2f}</strong></td>
              <td>₹{s24['nc_total']:,.2f}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>By contrast, on a <strong>Standard Paid EMI</strong> (no merchant subvention) for ₹30,000 over 12 months at 15% p.a. with a ₹199 fee, the total extra cost rises to <strong>₹{s12['std_extra']:,.2f}</strong> (₹{s12['std_int']:,.2f} interest + ₹{s12['std_gst']:,.2f} GST + ₹{s12['proc_fee'] + s12['fee_gst']:,.2f} fee &amp; GST). Test your own exact cart, tenure, and bank rate inside the <a href="/tools/savings-calculators.html#emi-checker" style="color:#fbbf24;font-weight:700;">Interactive EMI &amp; No-Cost EMI GST Checker →</a></p>
    </section>

    <section id="when-worth-it" class="hub-section">
      <h2>Decision Rule: Pay Full vs No-Cost EMI</h2>
      <ul>
        <li><strong>Choose Full Payment</strong> when you have cash ready and the full-payment discount/cashback equals or beats the EMI offer — you save 100% of GST on interest, processing fee, and credit-limit lockup.</li>
        <li><strong>Consider Short No-Cost EMI (3–6 mo)</strong> only if an EMI-only bank discount exceeds the hidden GST + fee cost by a comfortable margin (check the “Lost Full-Payment Discount” box in our calculator).</li>
        <li><strong>Avoid 12–24 mo Standard Paid EMIs</strong> on depreciating consumer gadgets unless it is a genuine emergency — interest + 18% GST quietly adds 10%–21%+ onto the item price.</li>
      </ul>
    </section>

    {_amazon_direct_cta_box("bb-guide-emi")}

    <section id="faq" class="hub-section">
      <h2>Frequently Asked Questions</h2>
      {_render_faqs(faqs)}
    </section>

    <nav class="hub-cross-strip" aria-label="Related BharatBazaro Resources">
      <a href="/tools/savings-calculators.html#emi-checker" class="hub-chip-link">Open EMI GST Checker</a>
      <a href="/tools/savings-calculators.html#bank-offer" class="hub-chip-link">Bank Offer Calculator</a>
      <a href="/guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html" class="hub-chip-link">ICICI vs SBI vs HDFC Guide</a>
      <a href="/credit-cards.html" class="hub-chip-link">Compare Credit Cards</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "Article",
            "@id": f"{canonical}#article",
            "headline": h1,
            "description": description,
            "datePublished": EDITORIAL_UPDATED_ISO,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "image": OG_IMAGE,
            "mainEntityOfPage": canonical,
            "author": {"@type": "Organization", "name": "BharatBazaro Editorial Desk", "url": f"{SITE}/about.html"},
            "publisher": {"@id": f"{SITE}/#organization"},
        },
        _faq_schema(faqs),
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="article",
        active_nav="guides",
        breadcrumbs=[("Home", f"{SITE}/"), ("Guides", f"{SITE}/guides/index.html"), ("No-Cost EMI GST Guide", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
    )


def _build_guide_bank_stacking(root_dir: Path) -> str:
    rel_path = "guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html"
    canonical = f"{SITE}/{rel_path}"
    title = "Amazon Pay ICICI vs SBI vs HDFC Offers (2027) | BharatBazaro"
    description = "Master the 4-layer Amazon India offer stack. Compare unlimited 5% ICICI cashback vs capped 10% SBI/HDFC instant discounts across cart sizes."
    keywords = "amazon pay icici vs sbi card india, hdfc 10 percent instant discount cap amazon, how to stack bank offers amazon india, republic day sale card guide 2027"
    h1 = "Amazon India Bank Offer Stacking Guide: ICICI, SBI & HDFC (2027)"

    faqs = [
        (
            "Can I stack Amazon Pay ICICI 5% cashback with the 10% festive instant bank discount?",
            "Almost never on the same transaction. During major Amazon India sales, the 10% instant discount banner typically requires a core partner card (such as SBI, HDFC, ICICI core, or Axis depending on the sale) and explicitly excludes the co-branded Amazon Pay ICICI card.",
        ),
        (
            "At what order value does Amazon Pay ICICI 5% unlimited cashback beat a ₹1,500-capped 10% discount?",
            "Divide the cap by the cashback rate: ₹1,500 ÷ 0.05 = ₹30,000. On carts under ₹30,000 (above the minimum cart value), the ₹1,500-capped 10% instant discount saves more. Above ₹30,000, Prime's uncapped 5% Amazon Pay ICICI cashback pulls ahead.",
        ),
        (
            "What order should I apply Amazon coupons, exchange bonus, and bank offers?",
            "Apply the on-page clip-box coupon and exchange bonus first. Bank minimum-cart eligibility (for example ₹5,000) is checked on the net payable product value after coupons — not the pre-coupon MRP or listing price.",
        ),
        (
            "Does splitting a ₹40,000 cart into two separate ₹20,000 orders double a card's instant discount cap?",
            "Usually no. Most Amazon India sale terms enforce the maximum instant discount cap per card account (or per household) across the entire offer period, though separate eligible cards from different family members can sometimes qualify separately — always read the promo T&Cs.",
        ),
    ]

    body_html = f"""
  <main class="hub-article-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <a href="/guides/index.html">Buying Guides</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Bank Offer Stacking</span>
    </nav>

    <section class="hub-hero">
      <span class="hub-eyebrow">Festive Sale Playbook · India 2027</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Pick the wrong card at checkout and you quietly leave ₹500 to ₹2,000 on the table. Here is the exact 4-layer stacking order and the simple break-even formula comparing Amazon Pay ICICI's uncapped 5% Prime cashback against capped 10% SBI/HDFC instant discounts.</p>
      <div class="hub-meta-bar">
        <span>By <strong>BharatBazaro Editorial Desk</strong> · Updated {EDITORIAL_UPDATED_HUMAN} · <a href="/sales/amazon-great-republic-day-sale-2027.html">Republic Day 2027 Sale</a></span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Guide</button>
      </div>
    </section>

    <nav class="hub-toc" aria-label="Jump to section">
      <a href="#four-layers">4-Layer Stack</a>
      <a href="#breakeven-matrix">Cart-Size Matrix</a>
      <a href="#common-traps">Checkout Traps</a>
      <a href="#sale-checklist">Sale Checklist</a>
      <a href="#faq">FAQ</a>
    </nav>

    <section id="four-layers" class="hub-section">
      <h2>The 4-Layer Amazon India Stacking Order</h2>
      <ol>
        <li><strong>Layer 1 — Real Base Price Drop:</strong> Verify the live price is genuinely below the 90-day typical price (not a padded MRP).</li>
        <li><strong>Layer 2 — On-Page Green Clip-Box Coupon:</strong> Tick the checkbox directly below the price before clicking Add to Cart. Flat ₹100–₹1,000 coupons stack with cards and Subscribe &amp; Save.</li>
        <li><strong>Layer 3 — Exchange Bonus or Subscribe &amp; Save (5%–10%):</strong> For repeat consumables or appliances/smartphones, apply eligible exchange or S&amp;S discounts next.</li>
        <li><strong>Layer 4 — Choose ONE Card Benefit:</strong> Either the partner-bank <strong>10% instant discount</strong> (deducted upfront, subject to min-cart &amp; rupee cap) <em>OR</em> <strong>Amazon Pay ICICI</strong> unlimited cashback (5% Prime / 3% non-Prime, credited after statement generation).</li>
      </ol>
      <div class="hub-callout">
        <strong>Break-Even Formula:</strong> <code>Break-Even Cart = Instant Discount Cap ÷ Amazon Pay Cashback Rate</code>.<br>
        Example: for a ₹1,500 cap vs 5% Prime cashback, break-even is <strong>₹1,500 ÷ 0.05 = ₹30,000</strong>. For a ₹1,250 cap vs 5% Prime cashback, break-even is <strong>₹25,000</strong>.
      </div>
    </section>

    <section id="breakeven-matrix" class="hub-section">
      <h2>Illustrative Decision Matrix by Cart Value</h2>
      <div class="hub-warn"><strong>Illustrative Rule Scenario:</strong> Assumes a standard 10% instant discount, ₹5,000 min cart, and ₹1,500 cap (typical Indian sale structure). Actual campaign caps and partner banks vary per sale event.</div>
      <div class="hub-table-wrap">
        <table class="hub-table">
          <thead>
            <tr>
              <th>Net Cart (After Coupon)</th>
              <th>Partner Card 10% (Cap ₹1,500)</th>
              <th>Amazon Pay ICICI (5% Prime)</th>
              <th>Amazon Pay ICICI (3% Non-Prime)</th>
              <th>Winner</th>
            </tr>
          </thead>
          <tbody>
            <tr><td><strong>₹3,000</strong></td><td>₹0 (below ₹5k min)</td><td><strong>₹150 cashback</strong></td><td>₹90 cashback</td><td>Amazon Pay ICICI</td></tr>
            <tr><td><strong>₹12,000</strong></td><td><strong>₹1,200 instant off</strong></td><td>₹600 cashback</td><td>₹360 cashback</td><td>Partner 10% Instant Card</td></tr>
            <tr><td><strong>₹30,000</strong></td><td>₹1,500 instant off</td><td>₹1,500 cashback</td><td>₹900 cashback</td><td>Tie (instant cash wins)</td></tr>
            <tr><td><strong>₹45,000</strong></td><td>₹1,500 instant off</td><td><strong>₹2,250 cashback</strong></td><td>₹1,350 cashback</td><td>Amazon Pay ICICI (Prime)</td></tr>
            <tr><td><strong>₹65,000</strong></td><td>₹1,500 instant off</td><td><strong>₹3,250 cashback</strong></td><td>₹1,950 cashback</td><td>Amazon Pay ICICI (Prime)</td></tr>
          </tbody>
        </table>
      </div>
      <p>Have a coupon, exchange bonus, or different bank cap? Run your exact checkout numbers in the <a href="/tools/savings-calculators.html#bank-offer" style="color:#fbbf24;font-weight:700;">Interactive Bank Offer Net-Price Calculator →</a></p>
    </section>

    <section id="common-traps" class="hub-section">
      <h2>4 Checkout Traps That Silently Disqualify Bank Discounts</h2>
      <ul>
        <li><strong>Co-branded card exclusions:</strong> Amazon Pay ICICI is excluded from most Amazon 10% instant discount banners (and similar rules apply to other co-branded cards across sales). Always check the “Bank Offer” badge line-by-line.</li>
        <li><strong>Post-coupon minimum-cart dip:</strong> If a ₹5,200 item has a ₹300 clip-box coupon, the net value drops to ₹4,900 — falling ₹100 below a ₹5,000 card minimum! Adding a useful ₹150 household staple can unlock a ₹505 instant discount (net savings of ₹355).</li>
        <li><strong>Amazon Pay Balance mixed payments:</strong> Paying part of the order with Amazon Pay Balance can reduce the card-charged amount below the minimum threshold.</li>
        <li><strong>EMI vs Non-EMI cap confusion:</strong> Many sales advertise “up to ₹2,000 off” — read the fine print, as ₹1,250–₹1,500 may apply to full payment while the extra ₹500–₹750 requires EMI (which adds 18% GST on interest + processing fee!).</li>
      </ul>
    </section>

    <section id="sale-checklist" class="hub-section">
      <h2>Quick Pre-Sale Readiness Checklist (2027)</h2>
      <ul>
        <li>Verify international/online transaction limits on your SBI, HDFC, ICICI, or Axis card app 24 hours before sale midnight.</li>
        <li>Save the exact ASIN link on BharatBazaro and check the <a href="/sales/index.html" style="color:#38bdf8;">2027 India Festival Sale Calendar</a> so you know which card partner typically leads each event.</li>
        <li>Compare eligible card highlights on our <a href="/credit-cards.html" style="color:#38bdf8;">Credit Cards Directory</a> before applying for a new card.</li>
      </ul>
    </section>

    {_amazon_direct_cta_box("bb-guide-bankstack")}

    <section id="faq" class="hub-section">
      <h2>Frequently Asked Questions</h2>
      {_render_faqs(faqs)}
    </section>

    <nav class="hub-cross-strip" aria-label="Related BharatBazaro Resources">
      <a href="/tools/savings-calculators.html#bank-offer" class="hub-chip-link">Bank Offer Calculator</a>
      <a href="/tools/savings-calculators.html#emi-checker" class="hub-chip-link">EMI GST Checker</a>
      <a href="/credit-cards.html" class="hub-chip-link">Credit Cards Comparison</a>
      <a href="/coupons.html" class="hub-chip-link">Hidden Coupons Finder</a>
      <a href="/sales/index.html" class="hub-chip-link">2027 Sale Calendar</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "Article",
            "@id": f"{canonical}#article",
            "headline": h1,
            "description": description,
            "datePublished": EDITORIAL_UPDATED_ISO,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "image": OG_IMAGE,
            "mainEntityOfPage": canonical,
            "author": {"@type": "Organization", "name": "BharatBazaro Editorial Desk", "url": f"{SITE}/about.html"},
            "publisher": {"@id": f"{SITE}/#organization"},
        },
        _faq_schema(faqs),
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="article",
        active_nav="guides",
        breadcrumbs=[("Home", f"{SITE}/"), ("Guides", f"{SITE}/guides/index.html"), ("Bank Offer Stacking", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
    )


def _build_savings_calculators(root_dir: Path) -> str:
    rel_path = "tools/savings-calculators.html"
    canonical = f"{SITE}/{rel_path}"
    title = "India Shopping Calculators: MRP, BLDC, EMI | BharatBazaro"
    description = "Free Indian shopping calculators: check fake MRP discounts, BLDC fan electricity savings, ICICI/SBI/HDFC net price & No-Cost EMI 18% GST cost."
    keywords = "fake mrp calculator india, bldc fan electricity bill calculator india, no cost emi gst calculator india, amazon pay icici vs sbi discount calculator"
    h1 = "Free Indian Shopping Savings Calculators (2027 Suite)"

    extra_css = """
    .calc-card { background: rgba(15,23,42,0.78); border: 1px solid rgba(148,163,184,0.22); border-radius: 18px; padding: 24px; margin-bottom: 24px; scroll-margin-top: 76px; }
    .calc-head { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 14px; }
    .calc-head h2 { font-family: 'Fraunces', Georgia, serif; font-size: 1.38rem; color: #f8fafc; margin: 0; }
    .calc-kicker { font-size: 0.72rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em; color: #fbbf24; display: block; margin-bottom: 4px; }
    .calc-sub { font-size: 0.9rem; color: #cbd5e1; margin: 0 0 18px; line-height: 1.6; }
    .calc-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 12px; margin-bottom: 18px; }
    .calc-field { display: flex; flex-direction: column; gap: 5px; }
    .calc-field label { font-size: 0.79rem; font-weight: 600; color: #cbd5e1; }
    .calc-field input, .calc-field select { padding: 10px 11px; border-radius: 10px; border: 1px solid rgba(148,163,184,0.3); background: #0e1628; color: #f8fafc; font-size: 0.95rem; font-weight: 600; }
    .calc-field input:focus, .calc-field select:focus { outline: 2px solid rgba(52,211,153,0.45); border-color: #34d399; }
    .calc-results { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin-bottom: 14px; }
    .calc-kpi { background: rgba(30,41,59,0.72); border: 1px solid rgba(148,163,184,0.18); border-radius: 12px; padding: 13px 14px; }
    .calc-kpi-lbl { font-size: 0.75rem; color: #94a3b8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; }
    .calc-kpi-val { font-size: 1.28rem; font-weight: 800; color: #f8fafc; margin-top: 4px; }
    .calc-kpi-val.is-green { color: #34d399; }
    .calc-kpi-val.is-amber { color: #fbbf24; }
    .calc-kpi-val.is-red { color: #fca5a5; }
    .calc-verdict { padding: 12px 15px; border-radius: 11px; font-size: 0.9rem; font-weight: 600; line-height: 1.55; margin-bottom: 12px; border: 1px solid rgba(148,163,184,0.22); background: rgba(30,41,59,0.55); color: #e2e8f0; }
    .calc-verdict.v-good { background: rgba(16,185,129,0.14); border-color: rgba(52,211,153,0.48); color: #d1fae5; }
    .calc-verdict.v-warn { background: rgba(245,158,11,0.14); border-color: rgba(251,191,36,0.48); color: #fef3c7; }
    .calc-verdict.v-bad { background: rgba(239,68,68,0.14); border-color: rgba(248,113,113,0.48); color: #fee2e2; }
    .calc-bar-group { display: grid; gap: 8px; margin-top: 10px; }
    .calc-bar-row { display: grid; grid-template-columns: 145px 1fr 90px; gap: 10px; align-items: center; font-size: 0.82rem; color: #cbd5e1; }
    .calc-bar-track { height: 10px; background: rgba(30,41,59,0.9); border-radius: 999px; overflow: hidden; }
    .calc-bar-fill { height: 100%; border-radius: 999px; transition: width 180ms ease; }
    .calc-copy-btn { cursor: pointer; background: rgba(30,41,59,0.9); color: #e2e8f0; border: 1px solid rgba(148,163,184,0.3); padding: 6px 11px; border-radius: 8px; font-size: 0.78rem; font-weight: 700; }
    .calc-copy-btn:hover { border-color: #34d399; color: #34d399; }
    .calc-details { margin-top: 12px; }
    .calc-details summary { cursor: pointer; color: #38bdf8; font-size: 0.85rem; font-weight: 700; }
    .calc-note { font-size: 0.78rem; color: #94a3b8; margin-top: 8px; line-height: 1.5; }
    @media (max-width: 600px) { .calc-bar-row { grid-template-columns: 1fr; gap: 4px; } }
    """

    faqs = [
        (
            "Do these calculators save or send my inputs anywhere?",
            "No. All four calculators run 100% locally in your browser using vanilla JavaScript with zero external API calls, zero login, and zero storage of your numbers.",
        ),
        (
            "Why does the No-Cost EMI calculator show extra cost when merchants say '0% interest'?",
            "Indian banks still charge reducing-balance interest and recover it via an upfront merchant discount. Under GST rules, 18% GST applies to the monthly interest component and to any one-time bank processing fee — those taxes and fees are paid by the buyer.",
        ),
        (
            "How accurate is the BLDC ceiling fan electricity saving estimate?",
            "It multiplies exact wattage difference ((Normal W − BLDC W) × Fans × Hours/Day × Days/Year ÷ 1,000) by your state's marginal electricity slab rate (₹/kWh). Edit the tariff and wattage fields to match your exact BEE label and electricity bill.",
        ),
        (
            "Why does Amazon Pay ICICI 5% cashback sometimes beat a 10% festive discount?",
            "Most festive 10% instant bank discounts cap savings around ₹1,250–₹1,500 per order/card, whereas Amazon Pay ICICI gives uncapped 5% cashback for Prime members. Divide the discount cap by 0.05 (e.g., ₹1,500 ÷ 0.05 = ₹30,000) to find the exact crossover point.",
        ),
    ]

    body_html = f"""
  <main class="hub-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <a href="/tools/index.html">Tools</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Savings Calculators</span>
    </nav>

    <section class="hub-hero">
      <span class="hub-eyebrow">100% Free · Browser-Only · Zero Login</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Four practical calculators built for Indian online shoppers: expose fake MRP padding, measure BLDC ceiling-fan power bill savings, pick the winning ICICI/SBI/HDFC card offer, and uncover exact 18% GST hidden costs on “No-Cost” EMIs. Default inputs are illustrative placeholders — replace them with your own numbers.</p>
      <div class="hub-meta-bar">
        <span>Updated {EDITORIAL_UPDATED_HUMAN} · Runs privately in your browser · <a href="/guides/index.html">Read Methodology Guides</a></span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Tools</button>
      </div>
    </section>

    <nav class="hub-toc" aria-label="Jump to calculator">
      <a href="#fake-mrp">1. Fake-MRP Checker</a>
      <a href="#bldc-fan">2. BLDC Fan Bill Savings</a>
      <a href="#bank-offer">3. ICICI / SBI / HDFC Offer</a>
      <a href="#emi-checker">4. No-Cost EMI GST Checker</a>
      <a href="#faq">FAQ</a>
    </nav>

    <!-- 1. FAKE-MRP CHECKER -->
    <section id="fake-mrp" class="calc-card" aria-labelledby="mrpHeading">
      <div class="calc-head">
        <div>
          <span class="calc-kicker">Calculator 1 of 4 · Price Verification</span>
          <h2 id="mrpHeading">Fake-MRP &amp; Real-Discount Checker</h2>
        </div>
        <button type="button" class="calc-copy-btn" data-copy-target="mrp">Copy Summary</button>
      </div>
      <p class="calc-sub">Compare the headline “% off MRP” badge against the real discount versus the product's 90-day typical selling price. <a href="/guides/how-to-spot-fake-mrp-inflated-discounts-india.html" style="color:#38bdf8;">Read full guide →</a></p>
      <div class="calc-grid">
        <div class="calc-field"><label for="mrpListed">Listed MRP (₹)</label><input id="mrpListed" type="number" min="0" step="1" inputmode="decimal" value="2999"></div>
        <div class="calc-field"><label for="mrpTypical">90-Day Typical Price (₹)</label><input id="mrpTypical" type="number" min="0" step="1" inputmode="decimal" value="1499"></div>
        <div class="calc-field"><label for="mrpSale">Current Sale Price (₹)</label><input id="mrpSale" type="number" min="0" step="1" inputmode="decimal" value="1399"></div>
        <div class="calc-field"><label for="mrpCoupon">Clip-Box Coupon (₹)</label><input id="mrpCoupon" type="number" min="0" step="1" inputmode="decimal" value="100"></div>
      </div>
      <div id="mrpVerdict" class="calc-verdict">Enter values above to inspect the real discount.</div>
      <div class="calc-results">
        <div class="calc-kpi"><div class="calc-kpi-lbl">Effective Checkout</div><div id="mrpEffective" class="calc-kpi-val is-green">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Claimed Off vs MRP</div><div id="mrpClaimedPct" class="calc-kpi-val">0%</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Real Off vs 90-Day</div><div id="mrpRealPct" class="calc-kpi-val is-amber">0%</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">MRP / Typical Ratio</div><div id="mrpRatio" class="calc-kpi-val">1.0×</div></div>
      </div>
      <div class="calc-bar-group" aria-label="Price comparison bars">
        <div class="calc-bar-row"><span>Effective Checkout</span><div class="calc-bar-track"><div id="mrpBarEff" class="calc-bar-fill" style="background:#34d399;width:0%"></div></div><span id="mrpBarEffLbl">₹0</span></div>
        <div class="calc-bar-row"><span>90-Day Typical</span><div class="calc-bar-track"><div id="mrpBarTyp" class="calc-bar-fill" style="background:#38bdf8;width:0%"></div></div><span id="mrpBarTypLbl">₹0</span></div>
        <div class="calc-bar-row"><span>Listed MRP</span><div class="calc-bar-track"><div id="mrpBarMax" class="calc-bar-fill" style="background:#f59e0b;width:0%"></div></div><span id="mrpBarMaxLbl">₹0</span></div>
      </div>
      <p class="calc-note">Illustrative default inputs shown. Replace with your product's actual MRP, historical median price, and checkout coupon.</p>
    </section>

    <!-- 2. BLDC FAN CALCULATOR -->
    <section id="bldc-fan" class="calc-card" aria-labelledby="bldcHeading">
      <div class="calc-head">
        <div>
          <span class="calc-kicker">Calculator 2 of 4 · Home Energy Savings</span>
          <h2 id="bldcHeading">BLDC vs Normal Ceiling Fan Electricity Bill Calculator</h2>
        </div>
        <button type="button" class="calc-copy-btn" data-copy-target="bldc">Copy Summary</button>
      </div>
      <p class="calc-sub">Estimate real annual rupee savings, payback months, and 5-year net gain across your home's ceiling fans. <a href="/compare/best-bldc-ceiling-fans-led-lighting-india-2027.html" style="color:#38bdf8;">Compare BLDC fans →</a></p>
      <div class="calc-grid">
        <div class="calc-field"><label for="fanCount">Number of Fans</label><input id="fanCount" type="number" min="1" max="50" step="1" inputmode="numeric" value="3"></div>
        <div class="calc-field"><label for="fanHours">Hours / Day</label><input id="fanHours" type="number" min="1" max="24" step="0.5" inputmode="decimal" value="12"></div>
        <div class="calc-field"><label for="fanDays">Days / Year</label><input id="fanDays" type="number" min="1" max="365" step="1" inputmode="numeric" value="300"></div>
        <div class="calc-field"><label for="fanTariff">Electricity Rate (₹/kWh)</label><input id="fanTariff" type="number" min="0" step="0.25" inputmode="decimal" value="7.5"></div>
        <div class="calc-field"><label for="fanNormW">Normal Fan (Watts)</label><input id="fanNormW" type="number" min="10" step="1" inputmode="numeric" value="75"></div>
        <div class="calc-field"><label for="fanBldcW">BLDC Fan (Watts)</label><input id="fanBldcW" type="number" min="5" step="1" inputmode="numeric" value="28"></div>
        <div class="calc-field"><label for="fanNormP">Normal Fan Price (₹)</label><input id="fanNormP" type="number" min="0" step="50" inputmode="decimal" value="1500"></div>
        <div class="calc-field"><label for="fanBldcP">BLDC Fan Price (₹)</label><input id="fanBldcP" type="number" min="0" step="50" inputmode="decimal" value="2900"></div>
      </div>
      <div id="bldcVerdict" class="calc-verdict v-good">Calculating savings…</div>
      <div class="calc-results">
        <div class="calc-kpi"><div class="calc-kpi-lbl">Annual Bill Saving</div><div id="bldcAnnualSave" class="calc-kpi-val is-green">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Units Saved / Year</div><div id="bldcUnitsSave" class="calc-kpi-val">0 kWh</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Payback Period</div><div id="bldcPayback" class="calc-kpi-val is-amber">0 mo</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">5-Year Net Saving</div><div id="bldc5Yr" class="calc-kpi-val is-green">₹0</div></div>
      </div>
      <div class="calc-bar-group">
        <div class="calc-bar-row"><span>Normal Fan Bill / Yr</span><div class="calc-bar-track"><div id="bldcBarNorm" class="calc-bar-fill" style="background:#f59e0b;width:100%"></div></div><span id="bldcBarNormLbl">₹0</span></div>
        <div class="calc-bar-row"><span>BLDC Fan Bill / Yr</span><div class="calc-bar-track"><div id="bldcBarNew" class="calc-bar-fill" style="background:#34d399;width:37%"></div></div><span id="bldcBarNewLbl">₹0</span></div>
      </div>
      <p class="calc-note">CO₂ estimate uses ~0.71 kg CO₂/kWh approximate Indian grid baseline (<span id="bldcCo2">0</span> kg/yr avoided). Fan wattage assumes steady top-speed rating — real speed settings can lower consumption further.</p>
    </section>

    <!-- 3. BANK OFFER CALCULATOR -->
    <section id="bank-offer" class="calc-card" aria-labelledby="bankHeading">
      <div class="calc-head">
        <div>
          <span class="calc-kicker">Calculator 3 of 4 · Checkout Optimization</span>
          <h2 id="bankHeading">Amazon Pay ICICI vs SBI / HDFC Bank Offer Net-Price Calculator</h2>
        </div>
        <button type="button" class="calc-copy-btn" data-copy-target="bank">Copy Summary</button>
      </div>
      <p class="calc-sub">Find the exact winning card after coupons, exchange bonus, minimum-cart rules, and capped instant discounts. <a href="/guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html" style="color:#38bdf8;">Read stacking guide →</a></p>
      <div class="calc-grid">
        <div class="calc-field"><label for="bkPrice">Product Price (₹)</label><input id="bkPrice" type="number" min="0" step="100" inputmode="decimal" value="14999"></div>
        <div class="calc-field"><label for="bkCoupon">Clip-Box Coupon (₹)</label><input id="bkCoupon" type="number" min="0" step="50" inputmode="decimal" value="500"></div>
        <div class="calc-field"><label for="bkExchange">Exchange Bonus (₹)</label><input id="bkExchange" type="number" min="0" step="100" inputmode="decimal" value="0"></div>
        <div class="calc-field"><label for="bkPct">Partner Instant Off (%)</label><input id="bkPct" type="number" min="0" max="50" step="0.5" inputmode="decimal" value="10"></div>
        <div class="calc-field"><label for="bkCap">Instant Discount Cap (₹)</label><input id="bkCap" type="number" min="0" step="50" inputmode="decimal" value="1500"></div>
        <div class="calc-field"><label for="bkMinCart">Min Cart Value (₹)</label><input id="bkMinCart" type="number" min="0" step="100" inputmode="decimal" value="5000"></div>
        <div class="calc-field">
          <label for="bkPrime">Amazon Pay ICICI Tier</label>
          <select id="bkPrime">
            <option value="0.05" selected>Prime Member (5% Cashback)</option>
            <option value="0.03">Non-Prime (3% Cashback)</option>
          </select>
        </div>
      </div>
      <div id="bkVerdict" class="calc-verdict v-good">Calculating best card…</div>
      <div class="calc-results">
        <div class="calc-kpi"><div class="calc-kpi-lbl">Partner Card Net</div><div id="bkPartnerNet" class="calc-kpi-val is-green">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Amazon Pay ICICI Net</div><div id="bkApayNet" class="calc-kpi-val">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">No-Card / UPI Net</div><div id="bkBaseNet" class="calc-kpi-val">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">ICICI Crossover Cart</div><div id="bkBreakEven" class="calc-kpi-val is-amber">₹0</div></div>
      </div>
      <p class="calc-note">Co-branded Amazon Pay ICICI is typically excluded from 10% instant bank discount promos — never double-count both. Cashback posts after billing cycle; confirm promo T&amp;Cs on the final OTP screen. Compare cards on <a href="/credit-cards.html" style="color:#38bdf8;">Credit Cards Directory</a>.</p>
    </section>

    <!-- 4. EMI / NO-COST EMI GST CHECKER -->
    <section id="emi-checker" class="calc-card" aria-labelledby="emiHeading">
      <div class="calc-head">
        <div>
          <span class="calc-kicker">Calculator 4 of 4 · True Credit Card Cost</span>
          <h2 id="emiHeading">EMI Total Cost vs No-Cost EMI GST Checker</h2>
        </div>
        <button type="button" class="calc-copy-btn" data-copy-target="emi">Copy Summary</button>
      </div>
      <p class="calc-sub">See exact reducing-balance monthly EMI, upfront merchant interest subvention, 18% GST on monthly interest, and bank processing fee. <a href="/guides/no-cost-emi-vs-full-payment-gst-interest-guide-india.html" style="color:#38bdf8;">Read EMI GST math →</a></p>
      <div class="calc-grid">
        <div class="calc-field"><label for="emiPrincipal">Cart Value (₹)</label><input id="emiPrincipal" type="number" min="0" step="500" inputmode="decimal" value="30000"></div>
        <div class="calc-field">
          <label for="emiTenure">Tenure (Months)</label>
          <select id="emiTenure">
            <option value="3">3 Months</option>
            <option value="6" selected>6 Months</option>
            <option value="9">9 Months</option>
            <option value="12">12 Months</option>
            <option value="18">18 Months</option>
            <option value="24">24 Months</option>
          </select>
        </div>
        <div class="calc-field"><label for="emiRate">Bank Rate (% p.a.)</label><input id="emiRate" type="number" min="0" max="42" step="0.25" inputmode="decimal" value="15"></div>
        <div class="calc-field"><label for="emiFee">Processing Fee (₹)</label><input id="emiFee" type="number" min="0" step="10" inputmode="decimal" value="199"></div>
        <div class="calc-field"><label for="emiGst">GST Rate (%)</label><input id="emiGst" type="number" min="0" max="28" step="1" inputmode="decimal" value="18"></div>
        <div class="calc-field">
          <label for="emiMode">EMI Plan Type</label>
          <select id="emiMode">
            <option value="nocost" selected>No-Cost EMI (Subvented)</option>
            <option value="standard">Standard Paid EMI</option>
          </select>
        </div>
        <div class="calc-field"><label for="emiLostDisc">Lost Full-Pay Discount (₹)</label><input id="emiLostDisc" type="number" min="0" step="100" inputmode="decimal" value="0"></div>
      </div>
      <div id="emiVerdict" class="calc-verdict v-warn">Calculating true EMI cost…</div>
      <div class="calc-results">
        <div class="calc-kpi"><div class="calc-kpi-lbl">Monthly Bank EMI</div><div id="emiMonthly" class="calc-kpi-val">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">GST on Interest</div><div id="emiIntGst" class="calc-kpi-val is-amber">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">Extra vs Full Payment</div><div id="emiExtra" class="calc-kpi-val is-red">₹0</div></div>
        <div class="calc-kpi"><div class="calc-kpi-lbl">True All-In Outflow</div><div id="emiTotal" class="calc-kpi-val is-green">₹0</div></div>
      </div>
      <div id="emiSubRow" class="calc-note"></div>
      <details class="calc-details">
        <summary>Show Month-by-Month Principal, Interest &amp; GST Schedule</summary>
        <div class="hub-table-wrap">
          <table class="hub-table">
            <thead>
              <tr><th>Month</th><th>Principal (₹)</th><th>Interest (₹)</th><th>GST (₹)</th><th>Bank Debit (₹)</th><th>Balance (₹)</th></tr>
            </thead>
            <tbody id="emiScheduleBody"></tbody>
          </table>
        </div>
      </details>
      <p class="calc-note">Uses standard Indian credit-card reducing-balance amortization. Does not include pre-closure charges (typically 2%–3% + GST). Confirm exact terms in your bank app before converting.</p>
    </section>

    {_amazon_direct_cta_box("bb-tools-calc")}

    <section id="faq" class="hub-section">
      <h2>Calculator FAQs</h2>
      {_render_faqs(faqs)}
    </section>

    <nav class="hub-cross-strip" aria-label="Related Hubs">
      <a href="/tools/index.html" class="hub-chip-link">All Tools</a>
      <a href="/guides/index.html" class="hub-chip-link">Buying Guides</a>
      <a href="/compare/index.html" class="hub-chip-link">Product Comparisons</a>
      <a href="/credit-cards.html" class="hub-chip-link">Credit Cards</a>
      <a href="/sales/index.html" class="hub-chip-link">2027 Sale Calendar</a>
    </nav>
  </main>"""

    extra_js = """
<script>
(function () {
  var summaries = { mrp: '', bldc: '', bank: '', emi: '' };
  function num(id) {
    var el = document.getElementById(id);
    var v = el ? parseFloat(el.value) : 0;
    return isFinite(v) ? v : 0;
  }
  function inr(n, dec) {
    return '₹' + Number(n || 0).toLocaleString('en-IN', {
      minimumFractionDigits: dec ? 2 : 0,
      maximumFractionDigits: dec ? 2 : 0
    });
  }
  function setText(id, txt) { var el = document.getElementById(id); if (el) el.textContent = txt; }
  function setVerdict(id, cls, txt) {
    var el = document.getElementById(id);
    if (!el) return;
    el.className = 'calc-verdict ' + cls;
    el.textContent = txt;
  }

  function calcMrp() {
    var mrp = Math.max(0, num('mrpListed'));
    var typ = Math.max(0, num('mrpTypical'));
    var sale = Math.max(0, num('mrpSale'));
    var coup = Math.max(0, num('mrpCoupon'));
    var eff = Math.max(0, sale - coup);
    var claimed = mrp > 0 ? ((mrp - eff) / mrp) * 100 : 0;
    var real = typ > 0 ? ((typ - eff) / typ) * 100 : 0;
    var ratio = typ > 0 ? (mrp / typ) : 1;
    var saveTyp = typ - eff;
    setText('mrpEffective', inr(eff));
    setText('mrpClaimedPct', claimed.toFixed(1) + '%');
    setText('mrpRealPct', (real >= 0 ? real.toFixed(1) + '%' : real.toFixed(1) + '%'));
    setText('mrpRatio', ratio.toFixed(2) + '×');
    var mx = Math.max(mrp, typ, eff, 1);
    document.getElementById('mrpBarEff').style.width = Math.min(100, (eff / mx) * 100) + '%';
    document.getElementById('mrpBarTyp').style.width = Math.min(100, (typ / mx) * 100) + '%';
    document.getElementById('mrpBarMax').style.width = Math.min(100, (mrp / mx) * 100) + '%';
    setText('mrpBarEffLbl', inr(eff));
    setText('mrpBarTypLbl', inr(typ));
    setText('mrpBarMaxLbl', inr(mrp));
    if (typ <= 0 || sale <= 0) {
      setVerdict('mrpVerdict', 'v-warn', 'Enter positive values for 90-day typical price and current sale price.');
    } else if (eff > typ * 1.03) {
      setVerdict('mrpVerdict', 'v-bad', 'Overpriced vs history: ' + inr(eff - typ) + ' ABOVE the 90-day typical price. Consider waiting.');
    } else if (real >= 20) {
      setVerdict('mrpVerdict', 'v-good', 'Genuine deep drop: ' + real.toFixed(1) + '% (' + inr(saveTyp) + ') below the 90-day typical price.');
    } else if (real >= 8) {
      setVerdict('mrpVerdict', 'v-good', 'Real modest discount: ' + real.toFixed(1) + '% (' + inr(saveTyp) + ') below typical — good if you need it now.');
    } else if (ratio >= 1.8) {
      setVerdict('mrpVerdict', 'v-warn', 'Inflated MRP warning: MRP is ' + ratio.toFixed(1) + '× the typical price, while real savings vs typical are only ' + real.toFixed(1) + '%.');
    } else {
      setVerdict('mrpVerdict', 'v-warn', 'Near typical price (' + real.toFixed(1) + '% difference vs 90-day median) — no rush to buy.');
    }
    summaries.mrp = 'Fake-MRP Check: Effective ' + inr(eff) + ' | Claimed ' + claimed.toFixed(1) + '% off MRP (' + inr(mrp) + ') | Real ' + real.toFixed(1) + '% vs 90-day typical (' + inr(typ) + ') | Ratio ' + ratio.toFixed(2) + 'x';
  }

  function calcBldc() {
    var cnt = Math.max(1, num('fanCount'));
    var hrs = Math.max(0, Math.min(24, num('fanHours')));
    var days = Math.max(0, Math.min(365, num('fanDays')));
    var tariff = Math.max(0, num('fanTariff'));
    var nw = Math.max(0, num('fanNormW'));
    var bw = Math.max(0, num('fanBldcW'));
    var np = Math.max(0, num('fanNormP'));
    var bp = Math.max(0, num('fanBldcP'));
    var totalHrs = cnt * hrs * days;
    var nUnits = (nw * totalHrs) / 1000;
    var bUnits = (bw * totalHrs) / 1000;
    var savedUnits = nUnits - bUnits;
    var nBill = nUnits * tariff;
    var bBill = bUnits * tariff;
    var annualSave = savedUnits * tariff;
    var upfrontDiff = (bp - np) * cnt;
    var net5Yr = (annualSave * 5) - upfrontDiff;
    var paybackTxt = annualSave > 0 ? (upfrontDiff > 0 ? Math.ceil((upfrontDiff / annualSave) * 12) + ' mo' : 'Immediate') : 'N/A';
    setText('bldcAnnualSave', inr(annualSave));
    setText('bldcUnitsSave', Math.round(savedUnits).toLocaleString('en-IN') + ' kWh');
    setText('bldcPayback', paybackTxt);
    setText('bldc5Yr', inr(net5Yr));
    setText('bldcCo2', Math.max(0, Math.round(savedUnits * 0.71)).toLocaleString('en-IN'));
    var mx = Math.max(nBill, bBill, 1);
    document.getElementById('bldcBarNorm').style.width = Math.min(100, (nBill / mx) * 100) + '%';
    document.getElementById('bldcBarNew').style.width = Math.min(100, (bBill / mx) * 100) + '%';
    setText('bldcBarNormLbl', inr(nBill));
    setText('bldcBarNewLbl', inr(bBill));
    if (annualSave > 0) {
      setVerdict('bldcVerdict', 'v-good', 'Switching ' + cnt + ' fan(s) saves ' + inr(annualSave) + '/yr (' + Math.round(savedUnits) + ' kWh/yr). Extra upfront cost of ' + inr(Math.max(0, upfrontDiff)) + ' pays back in ' + paybackTxt + '.');
    } else {
      setVerdict('bldcVerdict', 'v-warn', 'Check fan wattages: BLDC wattage should be lower than the normal induction fan wattage to generate bill savings.');
    }
    summaries.bldc = 'BLDC Fan Savings (' + cnt + ' fans, ' + hrs + 'h/d, ' + days + 'd/yr, ₹' + tariff + '/kWh): Save ' + inr(annualSave) + '/yr | Payback ' + paybackTxt + ' | 5-yr net ' + inr(net5Yr);
  }

  function calcBank() {
    var price = Math.max(0, num('bkPrice'));
    var coup = Math.max(0, num('bkCoupon'));
    var exch = Math.max(0, num('bkExchange'));
    var pct = Math.max(0, num('bkPct'));
    var cap = Math.max(0, num('bkCap'));
    var minC = Math.max(0, num('bkMinCart'));
    var apayRate = Math.max(0, num('bkPrime'));
    var base = Math.max(0, price - coup - exch);
    var eligible = base >= minC && minC >= 0;
    var instantOff = eligible ? Math.min(base * (pct / 100), cap) : 0;
    var partnerNet = Math.max(0, base - instantOff);
    var apayCb = base * apayRate;
    var apayNet = Math.max(0, base - apayCb);
    var breakEven = apayRate > 0 ? (cap / apayRate) : 0;
    setText('bkPartnerNet', inr(partnerNet));
    setText('bkApayNet', inr(apayNet));
    setText('bkBaseNet', inr(base));
    setText('bkBreakEven', inr(breakEven));
    if (!eligible && base < minC) {
      setVerdict('bkVerdict', 'v-warn', 'Amazon Pay ICICI wins (' + inr(apayCb) + ' cashback): net cart ' + inr(base) + ' is ' + inr(minC - base) + ' below the ' + inr(minC) + ' partner-bank minimum.');
    } else if (partnerNet < apayNet) {
      setVerdict('bkVerdict', 'v-good', 'Partner ' + pct + '% Instant Card wins by ' + inr(apayNet - partnerNet) + ' (' + inr(instantOff) + ' instant off vs ' + inr(apayCb) + ' cashback).');
    } else if (apayNet < partnerNet) {
      setVerdict('bkVerdict', 'v-good', 'Amazon Pay ICICI (' + Math.round(apayRate * 100) + '%) wins by ' + inr(partnerNet - apayNet) + ' (' + inr(apayCb) + ' cashback vs capped ' + inr(instantOff) + ' off).');
    } else {
      setVerdict('bkVerdict', 'v-good', 'Exact rupee tie (' + inr(instantOff) + ' each) — instant card discount is slightly better for immediate cash flow.');
    }
    summaries.bank = 'Bank Offer Check on ' + inr(base) + ' net cart: Partner ' + pct + '% net ' + inr(partnerNet) + ' (cap ' + inr(cap) + ') vs Amazon Pay ICICI net ' + inr(apayNet) + ' | Crossover ' + inr(breakEven);
  }

  function calcEmi() {
    var P = Math.max(0, num('emiPrincipal'));
    var n = Math.max(1, parseInt(document.getElementById('emiTenure').value, 10) || 6);
    var ratePct = Math.max(0, num('emiRate'));
    var fee = Math.max(0, num('emiFee'));
    var gstPct = Math.max(0, num('emiGst'));
    var mode = document.getElementById('emiMode').value;
    var lost = Math.max(0, num('emiLostDisc'));
    var r = (ratePct / 100) / 12;
    var factor = r === 0 ? 1 : (n * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1);
    var loan = mode === 'nocost' ? (P / factor) : P;
    var subvention = mode === 'nocost' ? (P - loan) : 0;
    var emi = r === 0 ? (loan / n) : (loan * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1);
    var bal = loan, totInt = 0, totGst = 0;
    var rows = [];
    for (var m = 1; m <= n; m++) {
      var intr = bal * r;
      var prin = (m === n) ? bal : (emi - intr);
      var gst = intr * (gstPct / 100);
      bal = Math.max(0, bal - prin);
      totInt += intr;
      totGst += gst;
      rows.push('<tr><td>' + m + '</td><td>' + inr(prin, true) + '</td><td>' + inr(intr, true) + '</td><td>' + inr(gst, true) + '</td><td>' + inr(prin + intr + gst, true) + '</td><td>' + inr(bal, true) + '</td></tr>');
    }
    var feeGst = fee * (gstPct / 100);
    var extra = (mode === 'nocost' ? totGst : (totInt + totGst)) + fee + feeGst + lost;
    var total = P + extra;
    setText('emiMonthly', inr(emi, true));
    setText('emiIntGst', inr(totGst, true));
    setText('emiExtra', inr(extra, true));
    setText('emiTotal', inr(total, true));
    var subEl = document.getElementById('emiSubRow');
    if (subEl) {
      subEl.textContent = mode === 'nocost'
        ? ('Upfront merchant interest discount: ' + inr(subvention, true) + ' | Loan principal billed by bank: ' + inr(loan, true) + ' | Processing fee + GST: ' + inr(fee + feeGst, true) + (lost > 0 ? ' | Lost upfront discount: ' + inr(lost, true) : ''))
        : ('Total bank interest: ' + inr(totInt, true) + ' | Processing fee + GST: ' + inr(fee + feeGst, true) + (lost > 0 ? ' | Lost upfront discount: ' + inr(lost, true) : ''));
    }
    var tbody = document.getElementById('emiScheduleBody');
    if (tbody) tbody.innerHTML = rows.join('');
    if (extra <= 0.01) {
      setVerdict('emiVerdict', 'v-good', 'Zero extra cost for these inputs.');
    } else if (mode === 'nocost') {
      setVerdict('emiVerdict', 'v-warn', '“No-Cost” EMI actually costs ' + inr(extra, true) + ' extra (' + ((extra / Math.max(P, 1)) * 100).toFixed(2) + '% of cart) via ' + gstPct + '% GST on interest, processing fee & any lost discount.');
    } else {
      setVerdict('emiVerdict', 'v-bad', 'Standard Paid EMI adds ' + inr(extra, true) + ' extra (' + ((extra / Math.max(P, 1)) * 100).toFixed(2) + '% above paying full today).');
    }
    summaries.emi = (mode === 'nocost' ? 'No-Cost EMI' : 'Standard EMI') + ' on ' + inr(P) + ' (' + n + 'm @ ' + ratePct + '%): Monthly EMI ' + inr(emi, true) + ' | Extra hidden cost ' + inr(extra, true) + ' | All-in ' + inr(total, true);
  }

  function bind(ids, fn) {
    ids.forEach(function (id) {
      var el = document.getElementById(id);
      if (el) { el.addEventListener('input', fn); el.addEventListener('change', fn); }
    });
    fn();
  }
  bind(['mrpListed', 'mrpTypical', 'mrpSale', 'mrpCoupon'], calcMrp);
  bind(['fanCount', 'fanHours', 'fanDays', 'fanTariff', 'fanNormW', 'fanBldcW', 'fanNormP', 'fanBldcP'], calcBldc);
  bind(['bkPrice', 'bkCoupon', 'bkExchange', 'bkPct', 'bkCap', 'bkMinCart', 'bkPrime'], calcBank);
  bind(['emiPrincipal', 'emiTenure', 'emiRate', 'emiFee', 'emiGst', 'emiMode', 'emiLostDisc'], calcEmi);

  Array.prototype.slice.call(document.querySelectorAll('.calc-copy-btn')).forEach(function (btn) {
    btn.addEventListener('click', function () {
      var key = btn.getAttribute('data-copy-target');
      var txt = summaries[key] || '';
      if (!txt) return;
      var ok = function () {
        var old = btn.textContent;
        btn.textContent = 'Copied!';
        setTimeout(function () { btn.textContent = old; }, 1800);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(txt).then(ok).catch(function () {});
      }
    });
  });
})();
</script>"""

    schema_nodes = [
        {
            "@type": "WebApplication",
            "@id": f"{canonical}#app",
            "name": h1,
            "url": canonical,
            "applicationCategory": "FinanceApplication",
            "operatingSystem": "All",
            "inLanguage": "en-IN",
            "description": description,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
            "publisher": {"@id": f"{SITE}/#organization"},
        },
        _faq_schema(faqs),
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="website",
        active_nav="tools",
        breadcrumbs=[("Home", f"{SITE}/"), ("Tools", f"{SITE}/tools/index.html"), ("Savings Calculators", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
        extra_css=extra_css,
        extra_js=extra_js,
    )


def _build_tools_index(root_dir: Path) -> str:
    rel_path = "tools/index.html"
    canonical = f"{SITE}/{rel_path}"
    title = "Free Indian Shopping Tools & Calculators | BharatBazaro"
    description = "Free browser-based Indian shopping tools: Fake-MRP checker, BLDC fan bill calculator, bank offer net-price picker & No-Cost EMI GST checker."
    keywords = "indian shopping tools, fake mrp checker, bldc fan savings calculator, emi gst checker, amazon coupon finder india"
    h1 = "Free Indian Shopping Tools & Calculators"

    tools = [
        ("Price Verification", "Fake-MRP & Real-Discount Checker", "Spot inflated strikethrough MRPs by comparing checkout price (after coupons) against the 90-day typical price.", "/tools/savings-calculators.html#fake-mrp"),
        ("Energy Savings", "BLDC vs Normal Ceiling Fan Bill Calculator", "Calculate annual kWh savings, ₹ bill drop, payback months, and 5-year net gain across multiple fans.", "/tools/savings-calculators.html#bldc-fan"),
        ("Card Stacking", "ICICI / SBI / HDFC Bank Offer Calculator", "Compare capped 10% instant bank discounts vs uncapped 5% Prime Amazon Pay ICICI cashback side by side.", "/tools/savings-calculators.html#bank-offer"),
        ("EMI Math", "EMI Total Cost vs No-Cost EMI GST Checker", "Uncover 18% GST on monthly reducing-balance interest, processing fees, and lost upfront discounts.", "/tools/savings-calculators.html#emi-checker"),
        ("Live Finder", "Hidden Coupons & Clip-Box Deals", "Browse today's verified Amazon India listings carrying active coupons or bank-offer tags.", "/coupons.html"),
        ("Sale Planning", "2027 India Festival Sale Calendar", "Plan purchases across Republic Day, Holi, Prime Day, Freedom Sale, Diwali, and Black Friday 2027.", "/sales/index.html"),
    ]
    cards_html = "\n".join(
        f"""      <article class="hub-card">
        <div>
          <span class="hub-card-tag">{html_lib.escape(tag)}</span>
          <h2><a href="{href}">{html_lib.escape(name)}</a></h2>
          <p>{html_lib.escape(desc)}</p>
        </div>
        <a href="{href}" class="hub-card-cta">Open Tool →</a>
      </article>"""
        for tag, name, desc, href in tools
    )

    body_html = f"""
  <main class="hub-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Tools</span>
    </nav>
    <section class="hub-hero">
      <span class="hub-eyebrow">Smart Shopping Utilities · Free &amp; Private</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Zero-login utilities built for everyday Indian shoppers to verify discounts, compare electricity running costs, pick the winning credit card offer, and compute real EMI costs before paying.</p>
      <div class="hub-meta-bar">
        <span>Updated {EDITORIAL_UPDATED_HUMAN} · 4 Interactive Calculators + Live Deal Directories</span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Hub</button>
      </div>
    </section>
    <section class="hub-grid" aria-label="Shopping Tools Directory">
{cards_html}
    </section>
    <nav class="hub-cross-strip" aria-label="Explore More Hubs">
      <a href="/compare/index.html" class="hub-chip-link">All Product Comparisons</a>
      <a href="/guides/index.html" class="hub-chip-link">All Buying Guides</a>
      <a href="/credit-cards.html" class="hub-chip-link">Credit Cards Directory</a>
      <a href="/deals.html" class="hub-chip-link">Live Verified Deals</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "CollectionPage",
            "@id": f"{canonical}#collection",
            "name": h1,
            "url": canonical,
            "description": description,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "isPartOf": {"@id": f"{SITE}/#website"},
        },
        {
            "@type": "ItemList",
            "name": h1,
            "numberOfItems": len(tools),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": name, "url": f"{SITE}{href.split('#')[0]}"}
                for i, (_, name, _, href) in enumerate(tools)
            ],
        },
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="website",
        active_nav="tools",
        breadcrumbs=[("Home", f"{SITE}/"), ("Tools", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
    )


def _build_compare_index(root_dir: Path) -> str:
    rel_path = "compare/index.html"
    canonical = f"{SITE}/{rel_path}"
    compare_dir = root_dir / "compare"
    entries = []
    if compare_dir.exists():
        for f in sorted(compare_dir.glob("*.html")):
            if f.name == "index.html":
                continue
            meta = _extract_meta(f)
            meta["cat"] = _classify_compare(f.stem)
            entries.append(meta)
    cats = ["ALL"] + sorted({e["cat"] for e in entries})
    title = "Product Comparison Guides India (2027) | BharatBazaro"
    description = f"Browse all {len(entries)} side-by-side Indian product comparison guides: geysers, BLDC fans, RO purifiers, earbuds, cookware, shoes & more."
    keywords = "product comparison india 2027, best geyser comparison, best bldc fan india, best ro purifier india, amazon india buying comparison"
    h1 = "India Product Comparison Guides Directory (2027)"

    pills_html = "\n        ".join(
        f'<button type="button" class="hub-pill{" is-active" if c == "ALL" else ""}" data-cat="{html_lib.escape(c)}">{"All Categories" if c == "ALL" else html_lib.escape(c)}</button>'
        for c in cats
    )
    cards_html = "\n".join(
        f"""      <article class="hub-card" data-cat="{html_lib.escape(e['cat'])}">
        <div>
          <span class="hub-card-tag">{html_lib.escape(e['cat'])}</span>
          <h2><a href="/compare/{html_lib.escape(e['filename'])}">{html_lib.escape(e['h1'])}</a></h2>
          <p>{html_lib.escape(e['desc'])}</p>
        </div>
        <a href="/compare/{html_lib.escape(e['filename'])}" class="hub-card-cta">Compare Picks →</a>
      </article>"""
        for e in entries
    )

    body_html = f"""
  <main class="hub-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Comparisons</span>
    </nav>
    <section class="hub-hero">
      <span class="hub-eyebrow">Side-by-Side Buyer Guides · India 2027</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Every BharatBazaro comparison hub ranks real Amazon.in products side by side with honest Indian-household checklists, pros and cons, warranty notes, and verified price-drop checks — zero paid placements.</p>
      <div class="hub-meta-bar">
        <span>Showing <strong id="cmpCount">{len(entries)}</strong> comparison guides · Updated {EDITORIAL_UPDATED_HUMAN}</span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Hub</button>
      </div>
    </section>
    <div class="hub-stat-strip">
      <div class="hub-stat"><div class="hub-stat-val">{len(entries)}</div><div class="hub-stat-lbl">Side-by-Side Guides</div></div>
      <div class="hub-stat"><div class="hub-stat-val">{len(cats) - 1}</div><div class="hub-stat-lbl">Product Categories</div></div>
      <div class="hub-stat"><div class="hub-stat-val">4</div><div class="hub-stat-lbl">Free Savings Calculators</div></div>
      <div class="hub-stat"><div class="hub-stat-val">0</div><div class="hub-stat-lbl">Paid Brand Placements</div></div>
    </div>
    <div class="hub-controls">
      <input id="cmpSearch" type="search" class="hub-search" placeholder="Search comparisons (e.g. geyser, BLDC fan, earbuds, kettle, shoes)…" aria-label="Search comparison guides">
      <div class="hub-pills" role="group" aria-label="Filter comparisons by category">
        {pills_html}
      </div>
    </div>
    <section id="cmpGrid" class="hub-grid" aria-label="Comparison Guides">
{cards_html}
    </section>
    <p id="hubEmptyMsg" class="hub-empty" hidden>No comparison guides match your filter. Try clearing the search box.</p>
    <nav class="hub-cross-strip" aria-label="Related Hubs">
      <a href="/guides/index.html" class="hub-chip-link">All Buying Guides</a>
      <a href="/tools/savings-calculators.html" class="hub-chip-link">Open Savings Calculators</a>
      <a href="/sales/index.html" class="hub-chip-link">2027 Sale Calendar</a>
      <a href="/editorial-policy.html" class="hub-chip-link">Editorial Methodology</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "CollectionPage",
            "@id": f"{canonical}#collection",
            "name": h1,
            "url": canonical,
            "description": description,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "isPartOf": {"@id": f"{SITE}/#website"},
        },
        {
            "@type": "ItemList",
            "name": h1,
            "numberOfItems": len(entries),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": e["h1"], "url": f"{SITE}/compare/{e['filename']}"}
                for i, e in enumerate(entries)
            ],
        },
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="website",
        active_nav="compare",
        breadcrumbs=[("Home", f"{SITE}/"), ("Comparisons", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
        extra_js=_filter_script("cmpGrid", "cmpSearch", "cmpCount"),
    )


def _build_guides_index(root_dir: Path) -> str:
    rel_path = "guides/index.html"
    canonical = f"{SITE}/{rel_path}"
    guides_dir = root_dir / "guides"
    entries = []
    if guides_dir.exists():
        for f in sorted(guides_dir.glob("*.html")):
            if f.name == "index.html":
                continue
            meta = _extract_meta(f)
            meta["cat"] = _classify_guide(f.stem)
            entries.append(meta)
    cats = ["ALL"] + sorted({e["cat"] for e in entries})
    title = "India Online Shopping & Buying Guides | BharatBazaro"
    description = f"Explore {len(entries)} evergreen Indian buying guides: fake MRP detection, No-Cost EMI GST math, bank offer stacking, earbuds, mobiles & deals."
    keywords = "india buying guides 2027, amazon india shopping guide, fake mrp guide, no cost emi gst india, bank offer stacking amazon"
    h1 = "India Smart Shopping & Buying Guides Library (2027)"

    pills_html = "\n        ".join(
        f'<button type="button" class="hub-pill{" is-active" if c == "ALL" else ""}" data-cat="{html_lib.escape(c)}">{"All Topics" if c == "ALL" else html_lib.escape(c)}</button>'
        for c in cats
    )
    cards_html = "\n".join(
        f"""      <article class="hub-card" data-cat="{html_lib.escape(e['cat'])}">
        <div>
          <span class="hub-card-tag">{html_lib.escape(e['cat'])}</span>
          <h2><a href="/guides/{html_lib.escape(e['filename'])}">{html_lib.escape(e['h1'])}</a></h2>
          <p>{html_lib.escape(e['desc'])}</p>
        </div>
        <a href="/guides/{html_lib.escape(e['filename'])}" class="hub-card-cta">Read Guide →</a>
      </article>"""
        for e in entries
    )

    body_html = f"""
  <main class="hub-wrap">
    <nav class="hub-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a>
      <span aria-hidden="true">›</span>
      <span aria-current="page">Buying Guides</span>
    </nav>
    <section class="hub-hero">
      <span class="hub-eyebrow">Evergreen Research · Zero Filler</span>
      <h1>{html_lib.escape(h1)}</h1>
      <p class="hub-lead">Deep, practical shopping playbooks written specifically for Indian buyers — covering fake-MRP verification, hidden GST on No-Cost EMIs, ICICI/SBI/HDFC card stacking, clip-box coupons, and category buying strategies.</p>
      <div class="hub-meta-bar">
        <span>Showing <strong id="guidesCount">{len(entries)}</strong> guides · Updated {EDITORIAL_UPDATED_HUMAN}</span>
        <button type="button" id="hubShareBtn" class="hub-share-btn" data-share-title="{html_lib.escape(h1)}">Share Library</button>
      </div>
    </section>
    <div class="hub-controls">
      <input id="guidesSearch" type="search" class="hub-search" placeholder="Search guides (e.g. EMI, MRP, ICICI, earbuds, coupons)…" aria-label="Search buying guides">
      <div class="hub-pills" role="group" aria-label="Filter guides by topic">
        {pills_html}
      </div>
    </div>
    <section id="guidesGrid" class="hub-grid" aria-label="Buying Guides">
{cards_html}
    </section>
    <p id="hubEmptyMsg" class="hub-empty" hidden>No guides match your filter. Clear the search box to see all guides.</p>
    <nav class="hub-cross-strip" aria-label="Related Hubs">
      <a href="/tools/savings-calculators.html" class="hub-chip-link">Open Savings Calculators</a>
      <a href="/compare/index.html" class="hub-chip-link">Side-by-Side Comparisons</a>
      <a href="/sales/index.html" class="hub-chip-link">2027 Sale Calendar</a>
      <a href="/credit-cards.html" class="hub-chip-link">Credit Cards</a>
    </nav>
  </main>"""

    schema_nodes = [
        {
            "@type": "CollectionPage",
            "@id": f"{canonical}#collection",
            "name": h1,
            "url": canonical,
            "description": description,
            "dateModified": EDITORIAL_UPDATED_ISO,
            "inLanguage": "en-IN",
            "isPartOf": {"@id": f"{SITE}/#website"},
        },
        {
            "@type": "ItemList",
            "name": h1,
            "numberOfItems": len(entries),
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": e["h1"], "url": f"{SITE}/guides/{e['filename']}"}
                for i, e in enumerate(entries)
            ],
        },
    ]
    return _render_page_shell(
        rel_path=rel_path,
        title=title,
        description=description,
        keywords=keywords,
        og_type="website",
        active_nav="guides",
        breadcrumbs=[("Home", f"{SITE}/"), ("Guides", canonical)],
        body_html=body_html,
        schema_nodes=schema_nodes,
        extra_js=_filter_script("guidesGrid", "guidesSearch", "guidesCount"),
    )


def _write_if_changed(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8", errors="replace") == content:
        return
    path.write_text(content, encoding="utf-8")


def generate_seo_hubs_2027(root_dir: Optional[Path] = None, deals: Optional[List[Dict[str, Any]]] = None) -> List[str]:
    """Generate the 3 new evergreen guides, /tools/* calculators, /compare/index.html & /guides/index.html."""
    del deals  # Reserved for future live-deal widgets; pages stay deterministic & fast.
    base = Path(root_dir) if root_dir else Path(__file__).resolve().parent.parent

    written_urls: List[str] = []

    # 1. Write the 3 new evergreen guides FIRST so /guides/index.html picks them all up automatically.
    guide_builders = [
        ("guides/how-to-spot-fake-mrp-inflated-discounts-india.html", _build_guide_fake_mrp),
        ("guides/no-cost-emi-vs-full-payment-gst-interest-guide-india.html", _build_guide_nocost_emi),
        ("guides/amazon-pay-icici-vs-sbi-vs-hdfc-sale-stacking-india-2027.html", _build_guide_bank_stacking),
    ]
    for rel, builder in guide_builders:
        _write_if_changed(base / rel, builder(base))
        written_urls.append(f"{SITE}/{rel}")

    # 2. Write interactive calculators & /tools/index.html
    tool_builders = [
        ("tools/savings-calculators.html", _build_savings_calculators),
        ("tools/index.html", _build_tools_index),
    ]
    for rel, builder in tool_builders:
        _write_if_changed(base / rel, builder(base))
        written_urls.append(f"{SITE}/{rel}")

    # 3. Write directory index hubs (auto-scanning all existing + new files)
    hub_builders = [
        ("compare/index.html", _build_compare_index),
        ("guides/index.html", _build_guides_index),
    ]
    for rel, builder in hub_builders:
        _write_if_changed(base / rel, builder(base))
        written_urls.append(f"{SITE}/{rel}")

    return written_urls


if __name__ == "__main__":
    urls = generate_seo_hubs_2027()
    for u in urls:
        print("GENERATED:", u)

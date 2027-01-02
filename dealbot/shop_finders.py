"""Finder pages: one product type, chosen by budget, kind or brand. Made for the ads.

Every button opens an Amazon search or product with our tag. The pages are noindex: the guides in
/compare/ are for Google search, and two pages about the same thing would compete with each other.

To add a page, add one entry to FINDERS. Plum, Pepperfry and BigRock forbid Google search ads,
so these pages never link to them.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from dealbot.shop_design import (
    CTA, DISCLOSURE, REL, SITE, _faq_html, _image, _page, amazon_search_url, buy_url, card, esc, footer, header, offers_html,
    price_html, showable,
)
from dealbot.price_freshness import scope_attr

FINDERS: List[Dict[str, Any]] = [
    {
        "file": "water-purifiers.html", "code": "wp", "label": "Water purifiers", "search": "water purifier",
        "title": "Water purifiers for home: by budget and brand | BharatBazaro",
        "description": "Choose a water purifier for your home by budget, brand or water type. Four RO models compared, with links to today's price on Amazon India.",
        "h1": "Water purifiers for your home", "lead": "Choose your budget. You see all matching purifiers on Amazon.",
        "budgets": (5000, 10000, 15000), "chips_title": "Or choose a brand on Amazon", "chip_tag": "brand",
        "chips": [(b, f"{b} water purifier") for b in ("Aquaguard", "Havells", "Pureit", "AO Smith", "Native", "Kent")],
        "guide": "water-purifiers", "models_title": "{n} models, and who they suit", "tips_title": "Which type does your water need?",
    },
    {
        "file": "sofas.html", "code": "sofa", "label": "Sofas", "search": "sofa set for living room",
        "title": "Sofas for home: by budget and type | BharatBazaro",
        "description": "Choose a sofa by budget or type: 3 seater, sofa cum bed, L shape or recliner. Links to today's prices on Amazon India, and how to measure first.",
        "h1": "Sofas for your home", "lead": "Choose your budget. You see all matching sofas on Amazon.",
        "budgets": (10000, 20000, 30000), "chips_title": "Or choose a type on Amazon", "chip_tag": "type",
        "chips": [("3 seater", "3 seater sofa"), ("2 seater", "2 seater sofa"), ("Sofa cum bed", "sofa cum bed"),
                  ("L shape", "l shape sofa"), ("Recliner", "recliner sofa"), ("Wooden", "wooden sofa set")],
        "guide": "sofas-home-furniture", "models_title": "{n} pieces for a new room", "tips_title": "Measure before you order",
    },
    {
        "file": "watches.html", "code": "watch", "offers": ("watches", "womenwatch", "smartwatch"), "label": "Watches", "search": "analog watch",
        "title": "Watches for men and women: by budget and brand | BharatBazaro",
        "description": "Choose an analog watch by budget or brand: Titan, Fastrack, Casio, Timex, Fossil or Seiko. Links to today's prices on Amazon India.",
        "h1": "Watches for men and women", "lead": "Choose your budget. You see all matching analog watches on Amazon.",
        "budgets": (3000, 5000, 10000), "chips_title": "Or choose a type or brand on Amazon", "chip_tag": "brand",
        "chips": [("Men's", "analog watch for men"), ("Women's", "analog watch for women")]
                 + [(b, f"{b} analog watch") for b in ("Titan", "Fastrack", "Casio", "Timex")],
        "match": r"analog|chronograph|quartz|\bwatch\b.*\bmm\b", "skip": r"smart|bluetooth|touch|boltt|boat|noise",
        "models_title": "Watches on our shelf", "tips_title": "Three things to check",
        "tips": [("Size", "Measure your wrist. A dial of 28 to 36 mm looks small and classic, 40 mm and more looks big."),
                 ("Water", "30 m on the dial means splashes only. For swimming, look for 100 m or more."),
                 ("Battery", "A quartz watch needs a new battery every few years. An automatic watch winds itself while you wear it.")],
        "faqs": [("Can I return a watch?", "Return rules differ by seller. Read them on the product page before you pay, and keep the box and tags."),
                 ("How do I know the warranty is valid?", "Check on the product page who sells the watch and who gives the warranty. Keep the invoice."),
                 ("Why does not every watch show a price?", "We show a price only if we checked it in the last 24 hours. The button takes you to today's real price.")],
    },
    {
        "file": "trolley-bags.html", "code": "trolley", "offers": ("trolley", "backpacks"), "label": "Trolley bags", "search": "trolley bag",
        "title": "Trolley bags for travel: by budget and size | BharatBazaro",
        "description": "Choose a trolley bag by budget or size: cabin, medium, large or a set of three. Links to today's prices on Amazon India.",
        "h1": "Trolley bags for your next trip", "lead": "Choose your budget. You see all matching trolley bags on Amazon.",
        "budgets": (2000, 3000, 5000), "chips_title": "Or choose a size or brand on Amazon", "chip_tag": "type",
        "chips": [("Cabin size", "cabin trolley bag 55 cm"), ("Medium", "medium trolley bag 65 cm"), ("Set of 3", "trolley bag set of 3"),
                  ("Safari", "Safari trolley bag"), ("Skybags", "Skybags trolley bag"), ("VIP", "VIP trolley bag")],
        "match": r"trolley|suitcase|kamiliant|check-in|luggage set", "skip": r"backpack",
        "models_title": "Trolley bags on our shelf", "tips_title": "Which size do you need?",
        "tips": [("Cabin, about 55 cm", "For two or three days. Airlines have different limits for size and weight, so check yours first."),
                 ("Medium, about 65 cm", "For about a week, for one person. It goes into the hold of the plane."),
                 ("Large, about 75 cm", "For a family or a long trip. Weigh it at home: a big bag is quickly too heavy.")],
        "faqs": [("Hard or soft bag?", "A hard bag protects fragile things and is easy to wipe clean. A soft bag is often lighter and has outside pockets."),
                 ("What does \u201c8 wheels\u201d mean?", "Four double wheels. The bag stands upright and rolls in every direction."),
                 ("Why does not every bag show a price?", "We show a price only if we checked it in the last 24 hours. The button takes you to today's real price.")],
    },
]


def finder_links(codes: Optional[List[str]] = None) -> str:
    """Links to the finder pages, for other pages of the shop."""
    links = "".join(f'<a href="/{f["file"]}">{f["label"]}</a>' for f in FINDERS if not codes or f["code"] in codes)
    return f'<section class="guides"><h2>Choose by budget</h2><nav class="chips" aria-label="Choose by budget">{links}</nav></section>'


def _model(product: Dict[str, Any], deal: Dict[str, Any], subtag: str) -> str:
    url = esc(buy_url(deal, subtag)[0])
    name, price = esc(product["short_name"]), price_html(deal)
    return (
        f'<article class="model"{scope_attr(deal) if price else ""}><a class="pic" href="{url}" {REL} tabindex="-1" aria-hidden="true">'
        f'<img src="{esc(_image(deal))}" alt="" width="220" height="220" decoding="async" referrerpolicy="no-referrer"></a>'
        f'<div><p class="need">{esc(product["need"])}</p><h3><a href="{url}" {REL}>{name}</a></h3>'
        f'<p class="spec">{esc(", ".join(product["facts"]))}</p><p>{esc(product["why"])}</p>{price}</div>'
        f'<a class="buy" href="{url}" {REL} aria-label="{CTA}: {name}">{CTA}</a></article>'
    )


def _table(guide: Dict[str, Any]) -> str:
    if not guide.get("compare_rows"):
        return ""
    yes = {"yes": "Yes", "": "No"}
    heads = "".join(f'<th scope="col">{esc(h)}</th>' for h in guide["compare_heads"])
    rows = "".join(f'<tr><th scope="row">{esc(r)}</th>' + "".join(f"<td>{esc(yes.get(v, v))}</td>" for v in values) + "</tr>"
                   for r, values in guide["compare_rows"])
    return ('<section><h2>Side by side</h2><div class="scroll" tabindex="0" role="region" aria-label="Comparison table">'
            f'<table><thead><tr><th scope="col">Model</th>{heads}</tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="note">From the product titles on Amazon. Check details there before you buy.</p></section>')


def render_finder(finder: Dict[str, Any], all_deals: List[Dict[str, Any]]) -> str:
    from dealbot.high_commission_guides import _build_guide_configs
    from dealbot.ssg_engine import build_head_html
    tag = f'bb-{finder["code"]}-'
    guide: Dict[str, Any] = {}
    if finder.get("guide"):
        guide = next(c for c in _build_guide_configs() if finder["guide"] in c["slug"])
        by_asin = {str(d.get("asin")): d for d in all_deals}
        pairs = [(p, by_asin[p["asin"]]) for p in guide["products"] if _image(by_asin.get(p["asin"], {}))]
        found = [d for _, d in pairs]
        products = f'<div class="models">{"".join(_model(p, d, tag + "model") for p, d in pairs)}</div>'
    else:
        found = [d for d in showable(all_deals) if re.search(finder["match"], str(d.get("title")), re.I)
                 and not re.search(finder["skip"], str(d.get("title")), re.I)][:8]
        products = f'<div class="grid">{"".join(card(d, tag + "model") for d in found)}</div>'

    head = build_head_html({
        "filename": finder["file"], "title": finder["title"], "canonical": f'{SITE}/{finder["file"]}',
        "meta_description": finder["description"], "meta_keywords": finder["search"], "breadcrumb_name": finder["label"],
    }, found)
    head = re.sub(r'<meta name="robots"[^>]*>', '<meta name="robots" content="noindex, follow">', head, count=1)

    def search(words: str, label: str, kind: str, cls: str, cap: Optional[int] = None) -> str:
        return f'<a class="{cls}" href="{esc(amazon_search_url(words, tag + kind, cap))}" {REL}>{label}</a>'

    budgets = "".join(search(finder["search"], f"<small>Under</small> \u20b9{n:,}", "budget", "big", n) for n in finder["budgets"])
    chips = "".join(search(words, esc(label), finder["chip_tag"], "chip") for label, words in finder["chips"])
    tips = "".join(f"<li><b>{esc(a)}</b> {esc(b)}</li>" for a, b in finder.get("tips") or guide["guide_rows"])
    faqs = finder.get("faqs") or [(q, a) for q, a in guide["faqs"] if "price" not in q]
    title = finder["models_title"].format(n=len(found))
    body = (
        f'{header(nav=False)}<div class="stall">{DISCLOSURE}<div class="wrap"><h1>{finder["h1"]}</h1>'
        f'<p>{finder["lead"]}</p><div class="budgets">{budgets}</div></div></div>'
        f'<div class="awning" aria-hidden="true"></div><main id="main" class="wrap">'
        f'<section class="brands"><h2>{finder["chips_title"]}</h2><div class="chipset">{chips}</div></section>'
        + (offers_html(finder["offers"], tag[:-1]) if finder.get("offers") else "")
        + (f"<section><h2>{title}</h2>{products}</section>" if found else "")
        + f'<section class="water"><h2>{finder["tips_title"]}</h2><p>{esc(guide.get("guide_lead", ""))}</p><ul>{tips}</ul></section>'
        f'{_table(guide)}{_faq_html(faqs)}</main>'
        f'<div class="bar">{search(finder["search"], "See all on Amazon", "bar", "buy")}</div>{footer()}'
    )
    return _page(head, body.replace("<p></p>", ""), "item ads")


def write_finder_pages(all_deals: List[Dict[str, Any]], root_dir: Path) -> List[str]:
    for finder in FINDERS:
        (root_dir / finder["file"]).write_text(render_finder(finder, all_deals), encoding="utf-8")
    return [f'{SITE}/{f["file"]}' for f in FINDERS]

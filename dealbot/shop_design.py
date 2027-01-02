"""The shop design (January 2027): home, category, budget and product pages. The ad pages are in shop_finders.py.

One idea: a visitor sees products at once and is one tap away from Amazon.
Styles are in /shop.css, the little script is /shop.js.

Titles, descriptions, canonical links, structured data, click tracking and the 24-hour
price rule still come from ssg_engine and price_freshness. This file decides only what is shown.
"""

from __future__ import annotations

import html as html_lib
import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import quote_plus

from dealbot.price_freshness import (
    PRICE_GUARD_SNIPPET, PRICE_NOTE, price_asof_label, price_epoch, price_is_fresh, scope_attr,
)
from dealbot.product_facts import title_facts

SITE = "https://bharatbazaro.com"
AMAZON_TAG = "dammaiprasad-21"
REL = 'target="_blank" rel="sponsored nofollow noopener"'
CTA = "See price on Amazon"
FONTS = "https://fonts.googleapis.com/css2?family=Baloo+2:wght@700&family=Mukta:wght@400;700&display=swap"

# The feed files shirts, watches and pen drives under "Home & Kitchen", so the shelf comes from the title.
# The first match wins.
_SHELF_RULES: List[Tuple[str, str]] = [
    ("other", r"feeding bottle|litter box|baby spoon|gel perfume|pichkari|rfid"),
    ("bags", r"backpack|trolley|laptop bag|sling|luggage|wallet|toiletry bag|kamiliant|handbag"),
    ("watches", r"\bwatch\b|smartwatch|g-shock|boltt"),
    ("shoes", r"\bshoes?(?:\b|_)|sneaker|\bsandals\b|slipper"),
    ("water", r"water purifier|water heater|geyser"),
    ("appliances", r"washing machine|refrigerator|front load|fully-automatic|\d+ ?kg,? 5 star"),
    ("fitness", r"\bcycle\b|\bbike\b|treadmill|yoga mat|massage gun|massager|trampoline|kick scooter|shaker"),
    ("tech", r"laptop|monitor|keyboard|hdmi|headphone|earbud|soundbar|speaker|\btv\b|dash cam|power bank|20000mah|\busb\b"
             r"|chromebook|idea tab|graphics|pcie|e mount|mouse|pad pro|boat stone"),
    ("kitchen", r"dinner set|cookware|kadhai|kettle|mixer|blend|lunch ?box|bento|knife|gas stove|cooktop|chimney|casserole"
                r"|spoon|fry pan|air fryer|yogurt|curd|chopping|cutting board|steel drinking|oil dispenser|weighing|container"
                r"|cooking pot|water jelly|cooking modes"),
    ("beauty", r"perfume|deodorant|body spray|serum|lotion|moisturi|shampoo|conditioner|face ?wash|lipstick|sunscreen"
               r"|sun defence|\bsoap\b|cleansing bar|peel off|beauty|hair fall|trimmer"),
    ("clothes", r"shirt|trouser|kurta|jeans|boxers|briefs|nighty|saree|jacket|sunglasses"),
    ("home", r"sofa|\bbed\b|underblanket|desk|chair|pillow|planter|\bpots?\b|storage|organi[sz]er|drying stand|lamp|bulb|batten"
             r"|\bfan\b|safe|humidifier|dustbin|dry iron|torch|writing board"),
]
_SHELF_RES = [(key, re.compile(rx, re.I)) for key, rx in _SHELF_RULES]

SHELF_NAMES = {
    "beauty": "Beauty and perfume", "watches": "Watches", "shoes": "Shoes", "clothes": "Clothes", "bags": "Bags and luggage",
    "kitchen": "Kitchen", "water": "Water purifiers and geysers", "home": "Home and furniture", "fitness": "Fitness",
    "tech": "Computers and audio", "appliances": "Large appliances", "other": "More finds",
}
# Words for "more of this on Amazon" when we have only a few products ourselves.
SHELF_SEARCH = {
    "beauty": "skincare", "watches": "analog watch", "shoes": "running shoes", "clothes": "cotton shirt", "bags": "backpack",
    "kitchen": "kitchen appliances", "water": "water purifier", "home": "home decor", "fitness": "home gym equipment",
    "tech": "computer accessories", "appliances": "washing machine", "other": "gifts",
}
# Page -> shelves on it, in order.
PAGE_SHELVES = {
    "fashion.html": ("watches", "shoes", "bags", "clothes"),
    "home.html": ("kitchen", "home", "water", "fitness", "appliances"),
    "beauty.html": ("beauty",),
    "electronics.html": ("tech",),
}
HOME_SHELVES = ("beauty", "watches", "shoes", "bags", "kitchen", "home")
SHELF_LINK = {
    "beauty": "/beauty.html", "watches": "/fashion.html#watches", "shoes": "/fashion.html#shoes", "clothes": "/fashion.html#clothes",
    "bags": "/fashion.html#bags", "kitchen": "/home.html#kitchen", "home": "/home.html#home", "water": "/water-purifiers.html",
    "fitness": "/home.html#fitness", "tech": "/electronics.html", "appliances": "/home.html#appliances", "other": "/deals.html",
}
# Products that stand for a shelf on the home page, when we have one.
TILE_PHOTO = {"home": r"sofa|chair|lamp", "clothes": r"shirt|kurta", "kitchen": r"mixer|cookware|kettle", "bags": r"trolley|kamiliant|backpack"}
TILES = (("beauty", "Beauty"), ("watches", "Watches"), ("shoes", "Shoes"), ("clothes", "Clothes"),
         ("bags", "Bags"), ("kitchen", "Kitchen"), ("water", "Water purifiers"), ("home", "Home"))
NAV = (("Offers", "/deals.html"), ("Beauty", "/beauty.html"), ("Fashion", "/fashion.html"), ("Home and kitchen", "/home.html"),
       ("Water purifiers", "/water-purifiers.html"), ("Electronics", "/electronics.html"), ("Guides", "/compare/index.html"))
# Discount lists on Amazon: key -> (name, search words, discounts). 70 only where Amazon had a good number of
# products at 70% or more when we looked (2 January 2027); the others get 50.
OFFERS: Dict[str, Tuple[str, str, Tuple[int, ...]]] = {
    "makeup": ("Makeup", "makeup", (70, 50)),
    "skincare": ("Skincare", "skin care", (70, 50)),
    "perfume": ("Perfume", "perfume", (70, 50)),
    "facewash": ("Face wash", "face wash", (50,)),
    "hairoil": ("Hair oil", "hair oil", (50,)),
    "handbags": ("Handbags", "handbags for women", (70, 50)),
    "backpacks": ("Backpacks", "backpack", (70, 50)),
    "trolley": ("Trolley bags", "trolley bag", (50,)),
    "watches": ("Watches", "analog watches", (70, 50)),
    "womenwatch": ("Women's watches", "watches for women", (70, 50)),
    "smartwatch": ("Smart watches", "smart watch", (50,)),
    "kurtis": ("Kurtis", "kurti for women", (70, 50)),
    "shirts": ("Men's shirts", "shirts for men", (70, 50)),
    "jeans": ("Men's jeans", "jeans for men", (50,)),
    "menshoes": ("Men's shoes", "shoes for men", (50,)),
    "sandals": ("Women's sandals", "sandals for women", (50,)),
    "curtains": ("Curtains", "curtains", (70, 50)),
    "clocks": ("Wall clocks", "wall clock", (70, 50)),
    "bedsheets": ("Bedsheets", "bedsheet double bed", (50,)),
    "storage": ("Kitchen storage", "kitchen storage containers", (50,)),
    "toys": ("Toys", "toys for kids", (70, 50)),
}
PAGE_OFFERS: Dict[str, Tuple[str, ...]] = {
    "index.html": ("makeup", "handbags", "watches", "kurtis", "backpacks", "toys"),
    "deals.html": tuple(OFFERS),
    "beauty.html": ("makeup", "skincare", "perfume", "facewash", "hairoil"),
    "fashion.html": ("watches", "womenwatch", "handbags", "backpacks", "kurtis", "shirts", "jeans", "menshoes", "sandals"),
    "home.html": ("curtains", "clocks", "bedsheets", "storage", "toys"),
    "electronics.html": ("smartwatch", "backpacks"),
    "grocery.html": ("skincare", "facewash", "hairoil"),
    "coupons.html": ("makeup", "skincare", "handbags", "watches", "kurtis", "shirts"),
}
# Product page: lists that fit the shelf of the product.
SHELF_OFFERS: Dict[str, Tuple[str, ...]] = {
    "beauty": ("makeup", "skincare", "perfume"), "watches": ("watches", "womenwatch", "smartwatch"), "shoes": ("menshoes", "sandals", "backpacks"),
    "clothes": ("shirts", "kurtis", "jeans"), "bags": ("backpacks", "handbags", "trolley"), "home": ("curtains", "clocks", "bedsheets"),
    "kitchen": ("storage", "bedsheets", "curtains"),
}
# Sale, brand, guide, comparison, tool and daily pages: the first rule that fits the address wins. () means no board,
# because we have no list that fits, or because the page warns about discounts counted from a wrong MRP.
_HOME_OFFERS = PAGE_OFFERS["index.html"]
_OFFER_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    (r"/guides/how-to-spot-fake-mrp|/compare/best-(?:bldc|earbuds|massage|ro-water|smart-home|water-heaters|winter|dry-irons)", ()),
    (r"/guides/best-(?:earbuds|mobile)", ()),
    (r"/brand/(?:timex|fire-boltt|boat)", ("watches", "womenwatch", "smartwatch")),
    (r"/brand/(?:bata|puma)|running-shoes", ("menshoes", "sandals", "backpacks")),
    (r"/brand/van-heusen", ("shirts", "jeans", "kurtis")),
    (r"/brand/(?:beardo|cetaphil)|skincare", ("makeup", "skincare", "perfume", "facewash", "hairoil")),
    (r"/brand/(?:acer|hp)\.", ("backpacks", "smartwatch")),
    (r"/brand/(?:cello|milton|pigeon|prestige|wonderchef)|kettles|lunch-boxes|mixer|home-kitchen", ("storage", "bedsheets", "curtains")),
    (r"/brand/", ()),
    (r"backpacks-luggage", ("backpacks", "trolley", "handbags")),
    (r"smartwatches-analog", ("watches", "womenwatch", "smartwatch")),
    (r"sofas-home", ("curtains", "clocks", "bedsheets")),
    (r"valentine", ("perfume", "watches", "womenwatch", "handbags", "makeup")),
    (r"rakhi|secret-santa", ("perfume", "watches", "handbags", "toys", "makeup")),
    (r"wedding|navratri|ugadi|onam|diwali", ("kurtis", "handbags", "makeup", "perfume", "watches", "curtains")),
    (r"winter-appliances", ("curtains", "bedsheets", "clocks")),
    (r"/tools/|/(?:guides|compare)/index", _HOME_OFFERS[:3]),  # people came for something else here: a short board
    (r"/(?:sales|guides|compare|deals)/", _HOME_OFFERS),
]
FINDERS_ON_PAGE = {"home.html": ["wp", "sofa"], "fashion.html": ["watch", "trolley"]}
PAGE_HEADINGS = {
    "index.html": ("Find your product on Amazon India", "Pick a discount or search. You go straight to Amazon."),
    "deals.html": ("Today's offers on Amazon India", "Pick a discount and see the list on Amazon. The newest products on our shelves are below."),
    "electronics.html": ("Computers, audio and gadgets", "Monitors, keyboards, speakers and useful small things."),
    "home.html": ("Home and kitchen", "Cookware, appliances, furniture and things for every room."),
    "fashion.html": ("Watches, shoes, bags and clothes", "Known brands, sorted by shelf."),
    "grocery.html": ("Daily essentials", "Things you buy again and again: soap, shampoo, coffee and more."),
    "beauty.html": ("Beauty, skincare and perfume", "Face, hair, body and gift sets."),
    "coupons.html": ("Coupons on Amazon India", "Some products have a coupon box next to the price. Tick it before you add to cart."),
}

_EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u2460-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
_SHOUT_RE = re.compile(r"^(?:\[[^\]]{2,24}\]\s*|[A-Z][A-Z'\u2019&\- ]{6,40}[:!]\s*)+")


def esc(text: Any) -> str:
    return html_lib.escape(str(text or ""), quote=True)


def clean_name(raw: Any) -> str:
    """Product name without feed shouting such as 'EPIC DEAL:' or '[HDFC CC]'."""
    from dealbot.ssg_engine import _ssg_clean_title
    full = _ssg_clean_title(raw)
    name = _SHOUT_RE.sub("", full).strip(" !|-")
    return name if len(name) >= 8 else full


def short_name(raw: Any, limit: int = 62) -> str:
    """The first meaningful part of an Amazon title."""
    name = clean_name(raw)
    out = ""
    for part in re.split(r"(\s*\|\s*|\s+[-\u2013]\s+|,\s+|\s*\()", name):
        if len(out.strip()) >= 24 and re.fullmatch(r"\s*\|\s*|\s+[-\u2013]\s+|,\s+|\s*\(", part or ""):
            break
        out += part
    out = out.strip(" |-,(")
    if len(out) > limit:
        out = out[:limit].rsplit(" ", 1)[0].rstrip(" ,-|/(&")
    return out


def shelf_of(deal: Dict[str, Any]) -> str:
    title = str(deal.get("title") or "")
    return next((key for key, rx in _SHELF_RES if rx.search(title)), "other")


def _price(deal: Dict[str, Any]) -> int:
    try:
        return int(round(float(deal.get("effective_price") or deal.get("list_price") or 0)))
    except (TypeError, ValueError):
        return 0


def _image(deal: Dict[str, Any]) -> str:
    url = str(deal.get("image_url") or "")
    return url if url.startswith("https://") and "/images/P/" not in url else ""


def showable(deals: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Products with a real name and photo, each one once."""
    from dealbot.ssg_engine import _ssg_is_placeholder_title
    seen, out = set(), []
    for d in deals:
        asin = str(d.get("asin") or "")
        if asin in seen or not _image(d) or _ssg_is_placeholder_title(str(d.get("title") or "")):
            continue
        seen.add(asin)
        out.append(d)
    return out


def shelves(deals: Iterable[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """All showable products by shelf, the best ones first."""
    from dealbot.ssg_engine import visitor_rank
    out: Dict[str, List[Dict[str, Any]]] = {}
    for d in sorted(showable(deals), key=visitor_rank, reverse=True):
        out.setdefault(shelf_of(d), []).append(d)
    return out


def buy_url(deal: Dict[str, Any], subtag: str) -> Tuple[str, str]:
    """(link, extra attribute). Amazon links are always direct with our tag; partner shops keep their own link."""
    from dealbot.amazon_link_guard import resolve_deal_affiliate_url
    raw = str(deal.get("affiliate_url") or deal.get("url") or "")
    shop = str(deal.get("retailer") or deal.get("merchant") or "amazon").strip().lower()
    partner = re.match(r"https://(?:[\w-]+\.)*(?:linksredirect\.com|clnk\.in)/", raw)
    if partner or (shop not in ("", "amazon", "amazon india") and raw.startswith("https://")):
        return raw, ' data-bb-cuelinks="1"'
    return resolve_deal_affiliate_url(deal, subtag=subtag, tag=AMAZON_TAG), ""


def amazon_search_url(words: str, subtag: str, max_price: Optional[int] = None, min_off: Optional[int] = None) -> str:
    """min_off=70 uses Amazon's own filter for products with 70% off or more."""
    cap = f"&high-price={int(max_price)}" if max_price else ""
    cap += f"&pct-off={int(min_off)}-" if min_off else ""
    return f"https://www.amazon.in/s?k={quote_plus(words)}{cap}&tag={AMAZON_TAG}&linkCode=ll2&ascsubtag={subtag}"


# ---------- small parts ----------

def price_html(deal: Dict[str, Any]) -> str:
    """Price with its time, or nothing. The caller puts scope_attr() on the surrounding element."""
    price = _price(deal)
    if price <= 0 or not price_is_fresh(deal):
        return ""
    return (f'<p class="price bb-fresh-only"><b>\u20b9{price:,}</b> '
            f'<small>Price as of {esc(price_asof_label(price_epoch(deal)))}</small></p>')


def card(deal: Dict[str, Any], subtag: str, eager: bool = False, fresh_only: bool = False) -> str:
    """fresh_only: the whole card disappears in the browser when its price gets older than 24 hours."""
    url, extra = buy_url(deal, subtag)
    url, name = esc(url), esc(short_name(deal.get("title")))
    price = price_html(deal)
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (
        f'<article class="card{" bb-fresh-only" if fresh_only else ""}"{scope_attr(deal) if price else ""}>'
        f'<a class="pic" href="{url}" {REL}{extra} tabindex="-1" aria-hidden="true">'
        f'<img src="{esc(_image(deal))}" alt="" width="220" height="220" {load} decoding="async" referrerpolicy="no-referrer"></a>'
        f'<h3><a href="{url}" {REL}{extra}>{name}</a></h3>{price}'
        f'<a class="buy" href="{url}" {REL}{extra} aria-label="{CTA}: {name}">{CTA}</a>'
        f'<a class="more" href="/deal/{esc(deal.get("asin"))}.html" aria-label="Details: {name}">Details</a></article>'
    )


def search_form(subtag: str, label: str = "Search Amazon.in") -> str:
    """Plain form, works without JavaScript. shop.js only adds the click count."""
    return (
        f'<form class="find" action="https://www.amazon.in/s" method="get" target="_blank" rel="noopener" role="search" data-amazon>'
        f'<label class="vh" for="q">{label}</label>'
        f'<input id="q" name="k" type="search" placeholder="{label}" required maxlength="120" autocomplete="off">'
        f'<input type="hidden" name="tag" value="{AMAZON_TAG}"><input type="hidden" name="linkCode" value="ll2">'
        f'<input type="hidden" name="ascsubtag" value="{subtag}"><button type="submit">Search</button></form>'
    )


def offers_html(keys: Iterable[str], subtag: str, all_link: bool = True) -> str:
    """Board with Amazon's own discount lists. We name no product and no price here, so nothing can be out of date."""
    rows = ""
    for key in keys:
        name, words, steps = OFFERS[key]
        links = "".join(
            f'<a class="off{" hot" if off >= 70 else ""}" href="{esc(amazon_search_url(words, f"{subtag}-{key}-off{off}", min_off=off))}" {REL} '
            f'aria-label="{esc(name)}, {off}%+ off on Amazon">{off}%+ off</a>' for off in steps)
        rows += f"<li><span>{esc(name)}</span>{links}</li>"
    more = '<a href="/deals.html#offers">All offers</a>' if all_link else ""
    return (f'<section class="offers" id="offers"><div class="shelf-top"><h2>Big discounts on Amazon</h2>{more}</div><ul>{rows}</ul>'
            '<p class="note">Each button opens Amazon\'s own list. Amazon counts the discount from the MRP, and offers change during the day.</p></section>')


def add_offers(body: str, path: str) -> str:
    """Put the board that fits this address after the page title and its first sentences. Safe to run twice."""
    keys = next((k for rx, k in _OFFER_RULES if re.search(rx, path)), ())
    title_end = body.find("</h1>")
    if not keys or title_end < 0 or 'id="offers"' in body:
        return body
    spot = re.search(r"</section>|<section\b", body[title_end:])
    if not spot:
        return body
    at = title_end + (spot.end() if spot.group(0) == "</section>" else spot.start())
    folder, _, slug = path.strip("/").partition("/")
    words = [w for w in re.split(r"[^a-z0-9]+", slug.replace(".html", "")) if w not in ("best", "amazon", "india", "sale", "the", "how", "to")]
    return body[:at] + offers_html(keys, f'bb-{folder}-{"-".join(words[:2])}'[:30].rstrip("-")) + body[at:]


def header(nav: bool = True) -> str:
    links = "".join(f'<a href="{href}">{name}</a>' for name, href in NAV)
    return (
        '<a class="skip" href="#main">Go to content</a><header class="top"><div class="wrap">'
        '<a class="logo" href="/">Bharat<b>Bazaro</b></a>'
        + (f'<nav class="nav" aria-label="Shelves">{links}</nav>' if nav else "")
        + "</div></header>"
    )


DISCLOSURE = '<p class="bb-ssr-disclosure">As an Amazon Associate I earn from qualifying purchases.</p>'

CTA_ROW = '<p class="center"><a class="buy wide" href="/deals.html#offers">See today\'s offers on Amazon</a></p>'


def footer(extra: str = "") -> str:
    from dealbot.ssg_engine import JOIN_ALERTS_TELEGRAM_URL, cuelinks_tags
    cols = (
        ("Shop", [("Beauty", "/beauty.html"), ("Fashion", "/fashion.html"), ("Home and kitchen", "/home.html"),
                  ("Daily essentials", "/grocery.html"), ("Electronics", "/electronics.html"), ("Today's offers", "/deals.html"),
                  ("Coupons", "/coupons.html"), ("Credit cards", "/credit-cards.html")]),
        ("By budget", [(f"Under \u20b9{n}", f"/under-{n}.html") for n in (99, 199, 299, 499, 999)]),
        ("Help to choose", [("All comparisons", "/compare/index.html"), ("Buying guides", "/guides/index.html"),
                            ("Festival sales", "/sales/index.html"), ("Calculators", "/tools/savings-calculators.html")]),
        ("About us", [("About", "/about.html"), ("Contact", "/contact.html"), ("How we choose", "/editorial-policy.html"),
                      ("Disclosure", "/affiliate-disclosure.html"), ("Privacy policy", "/privacy-policy.html"),
                      ("Terms of service", "/terms-of-service.html")]),
    )
    cols_html = "".join(
        f'<div><h2>{title}</h2><ul>{"".join(f"<li><a href={chr(34)}{href}{chr(34)}>{name}</a></li>" for name, href in links)}</ul></div>'
        for title, links in cols
    )
    return (
        f'<footer class="foot"><div class="wrap">{extra}<div class="cols">{cols_html}</div>'
        f'<p><a href="{esc(JOIN_ALERTS_TELEGRAM_URL)}" target="_blank" rel="noopener">Join us on Telegram</a></p>'
        f'<p class="legal">As an Amazon Associate I earn from qualifying purchases. We also take part in other partner programs '
        f'(including Cuelinks) and may earn a commission at no extra cost to you. {esc(PRICE_NOTE)} '
        f'Site run by <a href="/about.html">Prasad</a>.</p></div></footer>{cuelinks_tags()}'
    )


def _modern_head(head: str) -> str:
    """Keep titles, tags, structured data and click tracking; swap the old styles for the new ones."""
    head = re.sub(r"\s*<link[^>]+(?:hero_deals_showcase|Fraunces)[^>]*>", "", head)
    head = re.sub(r"\s*<noscript>\s*</noscript>", "", head)
    head = re.sub(r'\s*<script src="/bb-fix\.js"></script>', "", head)
    head = re.sub(r'(<meta name="theme-color" content=")[^"]*', r"\g<1>#064e5b", head)
    head = head.replace('<link rel="stylesheet" href="/style.css">',
                        f'<link rel="preload" as="style" href="{FONTS}" onload="this.onload=null;this.rel=\'stylesheet\'">\n'
                        f'  <noscript><link rel="stylesheet" href="{FONTS}"></noscript>\n'
                        '  <link rel="stylesheet" href="/shop.css">\n  <script defer src="/shop.js"></script>')
    if "bbApplyPriceGuard" not in head:
        head = head.replace("</head>", PRICE_GUARD_SNIPPET + "</head>")
    return head


def _page(head: str, body: str, body_class: str) -> str:
    address = re.search(r'<link rel="canonical" href="https://bharatbazaro\.com(/(?:sales|brand|guides|compare|tools|deals)/[^"]+)"', head)
    if address:
        body = add_offers(body, address.group(1))
    return (f'<!DOCTYPE html>\n<html lang="en-IN" data-theme="light">\n{_modern_head(head)}\n'
            f'<body class="{body_class}">\n{body}\n</body>\n</html>\n')


def _plain(fragment: str) -> str:
    """An old HTML block without its inline styles, classes and emoji."""
    fragment = re.sub(r'\s(?:style|class)="[^"]*"', "", fragment)
    return _EMOJI_RE.sub("", fragment)


def _faq_html(pairs: Iterable[Tuple[str, str]], title: str = "Questions") -> str:
    items = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in pairs)
    return f'<section class="faq"><h2>{title}</h2>{items}</section>' if items else ""


def _shelf_html(key: str, items: List[Dict[str, Any]], subtag: str, row: bool, eager: int = 0, level: str = "h2") -> str:
    """One shelf. row=True scrolls sideways on a phone (home page), otherwise a full grid."""
    name = SHELF_NAMES[key]
    more = (f'<a href="{SHELF_LINK[key]}">See all</a>' if row else
            f'<a href="{esc(amazon_search_url(SHELF_SEARCH[key], subtag + "-more"))}" {REL}>More on Amazon</a>')
    cards = "".join(card(d, subtag, eager=i < eager) for i, d in enumerate(items))
    return (f'<section class="shelf" id="{key}"><div class="shelf-top"><{level}>{name}</{level}>{more}</div>'
            f'<div class="{"row" if row else "grid"}">{cards}</div></section>')


PLUM_STRIP = (
    '<aside class="partner"><div><h2>Skincare from Plum</h2><p>Face wash, serums and sunscreen in the brand\'s own shop.</p></div>'
    '<a class="buy" href="https://linksredirect.com/?cid=343988&amp;source=linkkit&amp;subid=bb_shop_plum_7771'
    f'&amp;url=https%3A%2F%2Fplumgoodness.com%2F" {REL}>Visit Plum</a></aside>'
)
BIGROCK_STRIP = (
    '<aside class="partner"><div><h2>A website for your own shop</h2><p>Domain names and hosting from BigRock, an Indian company.</p></div>'
    '<a class="buy" href="https://linksredirect.com/?cid=343988&amp;source=linkkit&amp;subid=bb_shop_bigrock_4404'
    f'&amp;url=https%3A%2F%2Fwww.bigrock.in%2F" {REL}>Visit BigRock</a></aside>'
)
PEPPERFRY_STRIP = (
    '<aside class="partner"><div><h2>Furniture at Pepperfry</h2><p>Sofas, beds and tables in their own shop.</p></div>'
    '<a class="buy" href="https://linksredirect.com/?cid=343988&amp;source=linkkit&amp;subid=bb_shop_pepperfry_4406'
    f'&amp;url=https%3A%2F%2Fwww.pepperfry.com%2F" {REL}>Visit Pepperfry</a></aside>'
)


# ---------- home, category and budget pages ----------

def fresh_shelf(deals: Iterable[Dict[str, Any]], subtag: str) -> str:
    """Products with a price checked in the last 24 hours. Nothing if there are fewer than four."""
    def drop(d: Dict[str, Any]) -> float:
        # Our own average counts only after a week of checks.
        average = float(d.get("historical_avg") or 0) if int(d.get("tracked_days") or 0) >= 7 else 0
        return max(0.0, 1 - _price(d) / average) if average else 0.0
    fresh = [d for d in showable(deals) if price_html(d)]
    fresh.sort(key=lambda d: (drop(d), price_epoch(d)), reverse=True)
    if len(fresh) < 4:
        return ""
    cards = "".join(card(d, subtag, eager=i < 2, fresh_only=True) for i, d in enumerate(fresh[:12]))
    newest = max(fresh[:12], key=price_epoch)
    return (f'<section class="shelf bb-fresh-only" id="checked"{scope_attr(newest)}><div class="shelf-top"><h2>Price checked today</h2></div>'
            f'<div class="row">{cards}</div></section>')


def page_products(page_cfg: dict, page_deals: List[Dict[str, Any]], all_deals: List[Dict[str, Any]]) -> List[Tuple[str, List[Dict[str, Any]]]]:
    """What a page shows: (shelf, products) pairs. One pair with an empty shelf name means a plain list."""
    fn = page_cfg.get("filename", "")
    by_shelf = shelves(all_deals)
    if fn == "index.html":
        return [(k, by_shelf[k][:12]) for k in HOME_SHELVES if by_shelf.get(k)]
    groups = [(k, by_shelf[k]) for k in PAGE_SHELVES.get(fn, ()) if by_shelf.get(k)]
    return groups or [("", showable(page_deals))]


def render_list_page(
    page_cfg: dict,
    page_deals: List[Dict[str, Any]],
    all_deals: List[Dict[str, Any]],
    active_brands: Optional[List[Dict[str, Any]]] = None,
    today_slug: str = "",
) -> str:
    """Home, category, budget and collection pages."""
    from dealbot.shop_finders import finder_links
    from dealbot.ssg_engine import build_head_html, render_page_editorial_section
    fn = page_cfg.get("filename", "")
    groups = page_products(page_cfg, page_deals, all_deals)
    shown = [d for _, items in groups for d in items]
    head = build_head_html(page_cfg, shown or page_deals)
    subtag = str(page_cfg.get("subtag") or "bb-" + re.sub(r"[^a-z0-9]", "", fn.replace(".html", "")))
    if fn == "index.html":
        return _page(head, _home_body(groups, all_deals, active_brands or [], today_slug), "home")

    cap = page_cfg.get("initial_max_price")
    title, lead = PAGE_HEADINGS.get(fn) or (
        (f"Under \u20b9{cap} on Amazon India", "Small things at a small price. The price can change, so check it on Amazon.")
        if cap else ("Today's finds on Amazon India", "The newest products on our shelves.")
    )
    chips = ""
    if len(groups) > 1:
        chips = "".join(f'<a href="#{k}">{SHELF_NAMES[k]}</a>' for k, _ in groups)
    elif cap:
        chips = "".join(f'<a href="/under-{n}.html"{" aria-current=page" if n == cap else ""}>Under \u20b9{n}</a>' for n in (99, 199, 299, 499, 999))
    parts = []
    for n, (key, items) in enumerate(groups):
        if key and len(groups) > 1:
            parts.append(_shelf_html(key, items, f"{subtag}-{key}"[:50], row=False, eager=4 if n == 0 else 0))
        else:
            parts.append(f'<h2 class="vh">Products</h2><div class="grid">{"".join(card(d, subtag, eager=i < 4) for i, d in enumerate(items))}</div>')
        if key == "home":
            parts.append(PEPPERFRY_STRIP)
        if n == 0 and fn in FINDERS_ON_PAGE:
            parts.append(finder_links(FINDERS_ON_PAGE[fn]))
    if fn in ("beauty.html", "grocery.html"):
        parts.insert(0, PLUM_STRIP)
    if fn == "coupons.html":
        parts.append(BIGROCK_STRIP)
    if fn in PAGE_OFFERS:
        parts.insert(0, offers_html(PAGE_OFFERS[fn], subtag, all_link=fn != "deals.html"))
    words = SHELF_SEARCH.get(groups[0][0], "") if groups else ""
    more = amazon_search_url(words or "daily essentials", subtag + "-all", cap)
    parts.append(f'<p class="center"><a class="buy wide" href="{esc(more)}" {REL}>'
                 f'{"Everything under " + chr(8377) + str(cap) if cap else "More like this"} on Amazon</a></p>')
    body = (
        f'{header()}{DISCLOSURE}<main id="main" class="wrap"><div class="intro"><h1>{title}</h1><p>{lead}</p></div>'
        + (f'<nav class="chips" aria-label="On this page">{chips}</nav>' if chips else "")
        + "".join(parts)
        + f'<div class="prose">{_plain(render_page_editorial_section(page_cfg))}</div></main>{footer()}'
    )
    return _page(head, body, "list")


def _home_body(groups: List[Tuple[str, List[Dict[str, Any]]]], all_deals: List[Dict[str, Any]],
               active_brands: List[Dict[str, Any]], today_slug: str) -> str:
    from dealbot.shop_finders import finder_links
    by_shelf = shelves(all_deals)

    def photo(key: str) -> str:
        items = by_shelf[key]
        return _image(next((d for d in items if re.search(TILE_PHOTO.get(key, "^"), str(d.get("title")), re.I)), items[0]))

    tiles = "".join(
        f'<a href="{SHELF_LINK[k]}"><img src="{esc(photo(k))}" alt="" width="120" height="120" decoding="async" '
        f'referrerpolicy="no-referrer"><span>{label}</span></a>'
        for k, label in TILES if by_shelf.get(k)
    )
    budgets = "".join(f'<a href="/under-{n}.html">Under \u20b9{n}</a>' for n in (199, 299, 499, 999))
    rows = [fresh_shelf(all_deals, "bb-home-checked"), finder_links()]
    for key, items in groups:
        rows.append(_shelf_html(key, items, f"bb-home-{key}", row=True))
        if key == "beauty":
            rows.append(PLUM_STRIP)
    guides = (("Water purifiers", "/compare/best-ro-water-purifiers-india-2026.html"), ("Geysers", "/compare/best-water-heaters-geysers-india-2026.html"),
              ("Mixer grinders", "/compare/best-mixer-grinders-kitchen-appliances-india.html"),
              ("Sofas", "/compare/best-sofas-home-furniture-india-2026.html"),
              ("Skincare", "/compare/best-plum-skincare-beauty-india-2026.html"),
              ("Running shoes", "/compare/best-running-shoes-sneakers-under-2000-india.html"))
    guide_html = "".join(f'<a href="{href}">{name}</a>' for name, href in guides)
    title, lead = PAGE_HEADINGS["index.html"]
    return (
        f'{header()}<div class="stall">{DISCLOSURE}<div class="wrap"><h1>{title}</h1><p>{lead}</p>{search_form("bb-home-search")}</div></div>'
        f'<div class="awning" aria-hidden="true"></div><main id="main" class="wrap">'
        f'{offers_html(PAGE_OFFERS["index.html"], "bb-home")}'
        f'<nav class="tiles" aria-label="Shelves">{tiles}</nav>'
        f'<nav class="chips" aria-label="By budget">{budgets}</nav>{"".join(rows)}'
        f'<section class="guides"><h2>Not sure which one to buy?</h2><p>Short guides that compare a few good models.</p>'
        f'<nav class="chips" aria-label="Guides">{guide_html}</nav></section></main>'
        f'{footer(_directory_html(all_deals, active_brands, today_slug))}'
    )


def _directory_html(all_deals: List[Dict[str, Any]], active_brands: List[Dict[str, Any]], today_slug: str) -> str:
    """Every brand, sale and top product page, folded away. Google finds these pages through it."""
    from dealbot.ssg_engine import render_seo_crawl_hub_section
    old = render_seo_crawl_hub_section(all_deals, active_brands=active_brands, today_slug=today_slug)
    groups: Dict[str, Dict[str, str]] = {"Brands": {}, "Sales and lists": {}, "Products": {}}
    titles = {f"/deal/{d.get('asin')}.html": short_name(d.get("title"), 48) for d in all_deals}
    for href, inner in re.findall(r'<a\s[^>]*?href="(/[^"#]+)"[^>]*>(.*?)</a>', old, re.S):
        spans = re.findall(r"<span[^>]*>(.*?)</span>", inner, re.S)
        inner = spans[1] if len(spans) == 3 else inner  # sale cards: badge, name, dates
        text = titles.get(href) or html_lib.unescape(_EMOJI_RE.sub("", re.sub(r"<[^>]+>", " ", inner)))
        text = re.sub(r"\s+", " ", text).strip(" \u00b7-")
        group = "Brands" if href.startswith("/brand/") else "Products" if href.startswith("/deal/") else "Sales and lists"
        if text and not any(href in g for g in groups.values()):
            groups[group][href] = text[:60]
    html = "".join(
        f'<h3>{name}</h3><p>{" ".join(f"<a href={chr(34)}{esc(h)}{chr(34)}>{esc(t)}</a>" for h, t in links.items())}</p>'
        for name, links in groups.items() if links
    )
    return f'<details class="directory"><summary>All brands, sales and products</summary>{html}</details>'


# ---------- product page ----------

def _ld_nodes(head: str) -> List[dict]:
    out: List[dict] = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', head, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data
        out += [n for n in nodes if isinstance(n, dict)]
    return out


def render_product_page(deal: Dict[str, Any], related_deals: List[Dict[str, Any]], stats: Dict[str, Any],
                        is_indexable: bool = True) -> str:
    """One product: photo, name and the Amazon button on the first screen; everything else below."""
    from dealbot.ssg_engine import (
        _category_to_hub_url, _ssg_is_placeholder_title, _ssg_is_synthetic_mrp, render_product_page_html,
    )
    deal = {**deal, "title": clean_name(deal.get("title"))}
    # Title, tags and structured data come from the page renderer that Google already knows.
    head = re.search(r"<head>.*?</head>", render_product_page_html(deal, related_deals[:12], stats, is_indexable=is_indexable), re.S).group(0)

    asin = esc(deal.get("asin"))
    full = deal["title"]
    if _ssg_is_placeholder_title(full):
        full = f"Amazon India product ({deal.get('asin')})"
    name = short_name(full, 78)
    url, extra = buy_url(deal, "bb-seo")
    url = esc(url)
    price = _price(deal)
    fresh = price > 0 and price_is_fresh(deal)
    expired = bool(deal.get("is_expired") or deal.get("status") == "expired")
    mrp, pct = int(float(deal.get("mrp") or 0)), int(float(deal.get("effective_discount_pct") or deal.get("discount_pct") or 0))
    if not fresh or mrp <= price or _ssg_is_synthetic_mrp(price, mrp, pct, deal.get("mrp_verified")):
        mrp = 0

    img = _image(deal)
    photo = (f'<a class="pic" href="{url}" {REL}{extra} tabindex="-1" aria-hidden="true"><img src="{esc(img)}" alt="" width="420" height="420" '
             f'fetchpriority="high" decoding="async" referrerpolicy="no-referrer"></a>') if img else ""
    price_box = ""
    if fresh and not expired:
        was = f' <s>\u20b9{mrp:,}</s>' if mrp else ""
        price_box = (f'<div class="bb-fresh-only"><p class="price"><b>\u20b9{price:,}</b>{was} '
                     f'<small>Price as of {esc(price_asof_label(price_epoch(deal)))}</small></p></div>')
    coupon = ""
    if fresh and not expired:
        if deal.get("promo_code"):
            coupon = f'<p class="tip">Code to enter at checkout: <b>{esc(deal["promo_code"])}</b></p>'
        elif deal.get("coupon_text") or deal.get("coupon_discount"):
            label = deal.get("coupon_text") or f"\u20b9{int(float(deal['coupon_discount'])):,} coupon"
            coupon = f'<p class="tip">Tick the coupon box on Amazon: <b>{esc(label)}</b></p>'
    facts = "".join(f'<li><span>{esc(f["name"])}</span> <b>{esc(f["value"])}</b></li>' for f in title_facts(full))
    gone = '<p class="gone">This product is no longer available on Amazon. Similar products are below.</p>' if expired else ""
    words = " ".join(re.sub(r"[^\w\s'&.-]", " ", name).split()[:5])
    similar = f'<a class="quiet" href="{esc(amazon_search_url(words, "bb-seo-similar"))}" {REL}>Similar products on Amazon</a>'
    shelf = shelf_of(deal)
    hub = _category_to_hub_url(str(deal.get("category") or "")).replace(SITE, "") if shelf == "other" else SHELF_LINK[shelf]

    faqs = [(q.get("name", ""), (q.get("acceptedAnswer") or {}).get("text", ""))
            for n in _ld_nodes(head) if n.get("@type") == "FAQPage" for q in n.get("mainEntity", [])]
    days = int(deal.get("tracked_days") or 0)
    low, avg, high = (int(float(deal.get(k) or 0)) if days >= 2 else 0 for k in ("historical_min", "historical_avg", "historical_max"))
    history = (
        '<details class="history" data-history><summary>Price history and price alert</summary>'
        f'<div data-bb-price-chart data-asin="{asin}" data-days="90" data-price="{price if fresh else 0}" data-mrp="{mrp}" '
        f'data-historical-min="{low}" data-historical-avg="{avg}" data-historical-max="{high}" '
        f'data-coupon-discount="{int(float(deal.get("coupon_discount") or 0))}" data-title="{esc(full)}"></div></details>'
    )
    same = [d for d in showable(related_deals) if str(d.get("asin")) != str(deal.get("asin"))]
    same.sort(key=lambda d: shelf_of(d) != shelf)
    others = "".join(card(d, "bb-seo-related") for d in same[:8])
    related = f'<section class="shelf"><div class="shelf-top"><h2>More from our shelves</h2></div><div class="grid">{others}</div></section>' if others else ""
    main_cta = f'<a class="buy" href="{url}" {REL}{extra}>{CTA}</a>'
    bar = "" if expired else f'<div class="bar"><a class="buy" href="{url}" {REL}{extra}>{CTA}</a></div>'
    body = (
        f'{header()}{DISCLOSURE}<main id="main" class="wrap">'
        f'<nav class="crumbs" aria-label="You are here"><a href="/">Home</a> / <a href="{esc(hub)}">{SHELF_NAMES[shelf]}</a></nav>'
        f'<article class="product"{scope_attr(deal) if fresh else ""}>{photo}<div class="info"><h1>{esc(name)}</h1>{gone}{price_box}{coupon}'
        f'{"" if expired else main_cta}{similar}'
        + (f'<ul class="facts">{facts}</ul>' if facts else "")
        + (f'<p class="full">{esc(full)}</p>' if len(full) > len(name) + 4 else "")
        + f'</div></article>{related if expired else ""}'
        + (offers_html(SHELF_OFFERS[shelf], f"bb-seo-{shelf}") if shelf in SHELF_OFFERS else "")
        + f'{history}{_faq_html(faqs)}{"" if expired else related}'
        f'<section class="again"><h2>Looking for something else?</h2>{search_form("bb-seo-search")}</section></main>{bar}{footer()}'
    )
    return _page(head, body, "item")

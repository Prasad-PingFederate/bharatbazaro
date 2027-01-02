"""The shop design: products first, honest texts, and links that carry our tag."""
import re
import time
from html import unescape
from urllib.parse import parse_qs, urlparse

import pytest

from dealbot import shop_design as shop
from dealbot import shop_finders as finders
from dealbot.ssg_engine import PAGE_CONFIGS

REL = {"sponsored", "nofollow", "noopener"}


def deal(asin, title, **more):
    return {"asin": asin, "title": title, "brand": "X", "category": "Home & Kitchen", "effective_price": 499,
            "image_url": f"https://m.media-amazon.com/images/I/{asin}.jpg",
            "affiliate_url": f"https://www.amazon.in/dp/{asin}?tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-grid", **more}


DEALS = [
    deal("B0WATCH001", "Timex Fria Round 33mm Black Dial Analog Women Watch - TWEL14010"),
    deal("B0SHOES001", "Campus Women's Alexa Running Shoes - 7UK"),
    deal("B0BEAUTY01", "Garnier Bright Complete Vitamin C Face Wash, 150g (Pack of 2)"),
    deal("B0SANDAL01", "TheGlam Ubtan Face Wash Combo with Turmeric & Sandal for Tan Removal"),
    deal("B0KITCHEN1", "EPIC DEAL: Prestige 1.8 Litres Electric Kettle!", price_verified_at_epoch=int(time.time()) - 3600),
    deal("B0BAGS0001", "HP Travel Plus 22L 16-inch Laptop Bag", price_verified_at_epoch=int(time.time()) - 90000),
]


def amazon_links(html):
    return [(unescape(h), rel) for h, rel in re.findall(r'<a[^>]*href="(https://[^"]*amazon\.in[^"]*)"[^>]*?rel="([^"]*)"', html)]


def body_of(html):
    return html[html.index("<body"):]


@pytest.fixture(scope="module")
def html_pages():
    out = {c["filename"]: shop.render_list_page(c, DEALS, DEALS) for c in PAGE_CONFIGS}
    out.update({d["asin"]: shop.render_product_page(d, DEALS, {}) for d in DEALS})
    return out


@pytest.mark.parametrize("title, shelf", [
    ("HP Travel Plus 22L 16-inch Laptop Bag", "bags"), ("Casio G-Shock GM-110D Analog-Digital", "watches"),
    ("TheGlam Ubtan Face Wash with Sandal", "beauty"), ("Bata F.Lite Men's Maroon Sandals - 7 UK", "shoes"),
    ("Havells Instanio 10L Storage Water Heater(Geyser)", "water"), ("Van Heusen Men's Skinny Fit Formal Trousers", "clothes"),
    ("HP v236w USB 2.0 64GB Pen Drive, Metal", "tech"), ("Crompton Glideo 1000 W Dry Iron", "home"),
])
def test_products_stand_on_the_right_shelf(title, shelf):
    assert shop.shelf_of({"title": title}) == shelf


def test_names_are_short_and_do_not_shout():
    assert shop.short_name("EPIC DEAL: JHABAK'S Premium Shirt & Trouser Fabric (Pack of 2)!") == "JHABAK'S Premium Shirt & Trouser Fabric"
    assert shop.short_name("[HDFC CC] Study Desk with 8 Shelves (L 122 cm X B 61 cm)") == "Study Desk with 8 Shelves"
    assert len(shop.short_name("word " * 60)) <= 62


def test_every_amazon_link_is_direct_and_has_our_tag(html_pages):
    for name, html in html_pages.items():
        links = amazon_links(html)
        assert links, name
        assert len(links) == len(re.findall(r'<a[^>]*href="https://www\.amazon\.in/', html)), name
        for href, rel in links:
            q = parse_qs(urlparse(href).query)
            assert q["tag"] == ["dammaiprasad-21"] and q["ascsubtag"][0], (name, href)
            assert REL <= set(rel.split()), (name, rel)
        assert not re.search(r'linksredirect\.com[^"]*amazon', html), name


def test_disclosure_comes_before_the_first_shop_link(html_pages):
    for name, html in html_pages.items():
        body = body_of(html)
        first = re.search(r"amazon\.in/|linksredirect\.com/\?", body).start()
        assert 0 < body.index("As an Amazon Associate I earn from qualifying purchases.") < first, name


def test_price_only_when_checked_in_the_last_24_hours(html_pages):
    fresh, old, never = (body_of(html_pages[a]).split("</article>")[0] for a in ("B0KITCHEN1", "B0BAGS0001", "B0WATCH001"))
    assert "\u20b9499" in fresh and "Price as of" in fresh and "data-price-ts" in fresh
    for part in (old, never):
        assert "\u20b9499" not in part
    for html in html_pages.values():
        assert "bbApplyPriceGuard" in html


def test_no_pressure_and_no_invented_claims(html_pages):
    for name, html in html_pages.items():
        text = re.sub(r"<script.*?</script>", "", body_of(html), flags=re.S).lower()
        for claim in ("hurry", "verified drop", "lowest price", "people also", "radar", "% off", "grab now"):
            assert claim not in text, (name, claim)


def test_old_design_is_gone_and_google_data_stays(html_pages):
    for name, html in html_pages.items():
        assert '<link rel="stylesheet" href="/shop.css">' in html and "/style.css" not in html and "/app.js" not in html, name
        assert html.count("<h1") == 1 and html.count("<main") == 1 and 'rel="canonical"' in html, name
        assert "application/ld+json" in html and html.count("cuelinks_loader.js") == 1, name
        assert not re.search(r"<[^>]+\son(?:click|error|mouse\w+)=", body_of(html)), name
        ids = re.findall(r'\sid="([^"]+)"', body_of(html))
        assert len(ids) == len(set(ids)), (name, sorted(i for i in ids if ids.count(i) > 1))


def test_hostile_title_stays_text():
    bad = deal("B0HOSTILE1", 'Kettle <script>alert(1)</script> "onmouseover="x" 1.8 L steel')
    html = shop.render_product_page(bad, DEALS, {}) + shop.card(bad, "bb-x")
    assert "<script>alert(1)" not in html and '"onmouseover="' not in html


def test_expired_product_has_no_buy_button():
    html = shop.render_product_page(deal("B0EXPIRED1", "Prestige Electric Kettle 1.5 L", is_expired=True), DEALS, {})
    assert "no longer available" in html and 'class="bar"' not in html


# ---------- finder pages for the ads ----------

def guide_deals():
    from dealbot.high_commission_guides import _build_guide_configs
    return [deal(p["asin"], p["short_name"]) for c in _build_guide_configs() for p in c["products"]]


@pytest.mark.parametrize("finder", finders.FINDERS, ids=lambda f: f["code"])
def test_finder_page(finder):
    html = finders.render_finder(finder, DEALS + guide_deals())
    links = [parse_qs(urlparse(h).query) for h, _ in amazon_links(html)]
    assert [q["high-price"][0] for q in links[:3]] == [str(n) for n in finder["budgets"]]
    assert [q["k"][0] for q in links[3:9]] == [words for _, words in finder["chips"]] and len(finder["chips"]) == 6
    assert {q["tag"][0] for q in links} == {"dammaiprasad-21"}
    assert all(q["ascsubtag"][0].startswith(f"bb-{finder['code']}-") for q in links)
    assert html.index("As an Amazon Associate") < html.index("high-price")
    assert html.count('name="robots"') == 1 and 'content="noindex, follow"' in html
    assert "linksredirect.com/?" not in html  # these partners forbid search ads
    assert html.count("<h1") == 1 and html.count("cuelinks_loader.js") == 1 and "/style.css" not in html
    assert len(finder["title"]) <= 65 and len(finder["description"]) <= 160


def test_finder_shows_the_right_products():
    pages = {f["code"]: finders.render_finder(f, DEALS + [deal("B0SMART001", "Fire-Boltt Ninja Smart Watch"), deal("B0TROLLEY1", "Safari Trolley Bag 65 cm")])
             for f in finders.FINDERS if "match" in f}
    assert "B0WATCH001" in pages["watch"] and "B0SMART001" not in pages["watch"]
    assert "B0TROLLEY1" in pages["trolley"] and "B0BAGS0001" not in pages["trolley"]


def test_checked_today_shelf():
    now = int(time.time())
    fresh = [deal(f"B0FRESH00{i}", f"Prestige Kettle {i}", price_verified_at_epoch=now - 600 * i) for i in range(4)]
    html = shop.fresh_shelf(DEALS[:3] + fresh, "bb-home-checked")
    assert html.count('class="card bb-fresh-only"') == 4 == html.count("Price as of") and "B0WATCH001" not in html
    assert shop.fresh_shelf(DEALS[:3] + fresh[:3], "bb-home-checked") == ""
    week = deal("B0DROP0001", "Prestige Pan", price_verified_at_epoch=now - 9000, historical_avg=900, tracked_days=9)
    html = shop.fresh_shelf(fresh + [week], "x")
    assert html.index("B0DROP0001") < html.index("B0FRESH000")
